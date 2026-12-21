import json
import os
import uuid
from typing import Any
from typing import Callable

import pyrebase
import pyrebase.pyre_sseclient
from compas.data import json_dumps

from compas_xr._path import validate_reference_path


# pyrebase reads a stream one character at a time, and after each one searches the whole message so far for its end.
# A message of a few hundred KB, like the whole data a stream sends first, then takes many seconds. A message can only
# end at its newest character, so we only look at the end.
def _event_complete(self):
    return pyrebase.pyre_sseclient.end_of_field.search(self.buf[-4:]) is not None


pyrebase.pyre_sseclient.SSEClient._event_complete = _event_complete

#: Upload this value and Firebase stores the server's current time instead, in milliseconds since 1970.
SERVER_TIMESTAMP = {".sv": "timestamp"}


class RealtimeDatabase:
    """
    A RealtimeDatabase is defined by a Firebase configuration path and a shared Firebase app.

    The RealtimeDatabase class is responsible for initializing and managing the connection to a Firebase Realtime Database.
    It ensures that the Firebase app, and its HTTP session, is created only once and shared across all instances of the class.
    Each constructed reference is an independent object, so references can be kept and used from several threads.

    Parameters
    ----------
    config_path
        The path to the Firebase configuration JSON file.

    Attributes
    ----------
    config_path : str
        The path to the Firebase configuration JSON file.
    _shared_app : Firebase, class attribute
        The shared pyrebase app. Each reference is a new ``Database`` object created from it.
    """

    _shared_app = None
    _INVALID_KEY_CHARS = set(".#$[]/")

    def __init__(self, config_path: str):
        self.config_path = config_path
        self._active_streams = {}
        self._ensure_database()

    def _ensure_database(self) -> None:
        """
        Ensures that the Firebase app is initialized.
        If it is not yet initialized, it initializes it.
        If it is already initialized, it keeps the existing app.
        """
        if not RealtimeDatabase._shared_app:
            path = self.config_path

            if not os.path.exists(path):
                raise Exception("Could not find config file at path {}!".format(path))
            with open(path) as config_file:
                config = json.load(config_file)
            # TODO: Database Authorization (Works only with public databases)
            RealtimeDatabase._shared_app = pyrebase.initialize_app(config)

        if not RealtimeDatabase._shared_app:
            raise Exception("Could not initialize database!")

    def construct_reference(self, path: str) -> pyrebase.pyrebase.Database:
        """
        Constructs a database reference from a slash-delimited path.

        Parameters
        ----------
        path
            A database path like "parent/child/grandchild".

        Returns
        -------
        pyrebase.pyrebase.Database
            The constructed database reference.

        Raises
        ------
        ValueError
            If the path is empty or contains invalid Firebase key characters.

        """
        self._ensure_database()
        parts = validate_reference_path(path, invalid_chars=RealtimeDatabase._INVALID_KEY_CHARS)
        # pyrebase's child() appends to a path stored on the Database object itself and returns that same object,
        # so a shared object would mix the paths of references built one after another, or from different threads.
        # A new Database per reference keeps each path separate; it shares the app's HTTP session.
        reference = RealtimeDatabase._shared_app.database()
        for part in parts:
            reference = reference.child(part)
        return reference

    def delete_data_from_reference(self, database_reference: pyrebase.pyrebase.Database) -> None:
        """
        Method for deleting data from a constructed database reference.

        Parameters
        ----------
        database_reference
            Reference to the database location where the data will be deleted from.

        """
        self._ensure_database()
        database_reference.remove()

    def get_data_from_reference(self, database_reference: pyrebase.pyrebase.Database) -> Any:
        """
        Method for retrieving data from a constructed database reference.

        Parameters
        ----------
        database_reference
            Reference to the database location where the data will be retreived from.

        Returns
        -------
        Any
            The retrieved data: a dict if an object is stored, otherwise the value as stored (a list, a single
            value, or None if nothing is stored).

        """
        self._ensure_database()
        data = database_reference.get().val()
        # pyrebase returns objects as OrderedDicts. Only those become dicts: dict() fails on anything else.
        if isinstance(data, dict):
            return dict(data)
        return data

    @staticmethod
    def normalize_stream_message(message: Any) -> dict:
        """Normalize a Firebase stream message to a predictable payload.

        Parameters
        ----------
        message : Any
            Raw stream message from pyrebase.

        Returns
        -------
        dict
            Dictionary with keys: ``event``, ``path``, ``data``, ``message``.

        """
        if isinstance(message, dict):
            return {
                "event": message.get("event"),
                "path": message.get("path"),
                "data": message.get("data"),
                "message": message,
            }

        return {
            "event": getattr(message, "event", None),
            "path": getattr(message, "path", None),
            "data": getattr(message, "data", None),
            "message": message,
        }

    @staticmethod
    def default_stream_callback(message: dict) -> None:
        """Default callback for quickly inspecting stream events."""
        print("Event: {}".format(message.get("event")))
        print("Path: {}".format(message.get("path")))
        print("Data: {}".format(message.get("data")))
        print("Message: {}".format(message.get("message")))
        print("-" * 40)

    def stream_data_from_reference(self, callback: Callable, database_reference: pyrebase.pyrebase.Database) -> Any:
        """Stream data from a previously constructed database reference.

        Parameters
        ----------
        callback : callable
            Callable that accepts one normalized message dictionary.
        database_reference : pyrebase.pyrebase.Database
            Database reference to stream from.

        Returns
        -------
        Any
            Stream object returned by pyrebase.

        """
        self._ensure_database()

        def wrapped_callback(raw_message):
            callback(self.normalize_stream_message(raw_message))

        stream = database_reference.stream(wrapped_callback)
        stream_id = str(uuid.uuid4())
        self._active_streams[stream_id] = stream
        setattr(stream, "_stream_id", stream_id)
        return stream

    def stream_data(self, path: str, callback: Callable) -> Any:
        """
        Streams data from the Firebase Realtime Database at the specified path.

        Parameters
        ----------
        path
            The path from which data should be streamed.
        callback
            Callback used by the stream client.

        Returns
        -------
        Any
            Stream handle/object returned by the underlying implementation.

        """
        database_reference = self.construct_reference(path)
        return self.stream_data_from_reference(callback, database_reference)

    def close_stream(self, stream_id: str) -> bool:
        """Close one active stream by its stream id."""
        stream = self._active_streams.get(stream_id)
        if not stream:
            return False

        stream.close()
        del self._active_streams[stream_id]
        return True

    def close_all_streams(self) -> int:
        """Close all active streams and return the number closed."""
        count = len(self._active_streams)
        for stream in list(self._active_streams.values()):
            stream.close()
        self._active_streams.clear()
        return count

    def upload_data_to_reference(self, data: Any, database_reference: pyrebase.pyrebase.Database) -> Any:
        """
        Method for uploading data to a constructed database reference.

        Parameters
        ----------
        data
            The data to be uploaded. Data should be JSON serializable.
        database_reference
            Reference to the database location where the data will be uploaded.

        Returns
        -------
        Any
            The data as stored, with server values such as :data:`SERVER_TIMESTAMP` filled in.
        """
        self._ensure_database()
        # Convert COMPAS/complex objects into plain JSON-compatible Python structures.
        # Firebase set() expects dict/list/str/int/float/bool/None payloads.
        json_string = json_dumps(data)
        return database_reference.set(json.loads(json_string))

    def upload_data(self, data: Any, path: str) -> Any:
        """
        Uploads data to the Firebase Realtime Database at the specified path.

        Parameters
        ----------
        data
            The data to be uploaded, needs to be JSON serializable.
        path
            The path under which the data will be stored.

        Returns
        -------
        Any
            The data as stored, with server values such as :data:`SERVER_TIMESTAMP` filled in.

        """
        database_reference = self.construct_reference(path)
        return self.upload_data_to_reference(data, database_reference)

    def upload_data_from_file(self, path_local: str, path: str) -> None:
        """
        Uploads data to the Firebase Realtime Database at the specified path from a file.

        Parameters
        ----------
        path_local
            The local path in which the data is stored as a json file.
        path
            The path under which the data will be stored.

        Returns
        -------
        None

        """
        if not os.path.exists(path_local):
            raise Exception("path does not exist {}".format(path_local))
        with open(path_local) as config_file:
            data = json.load(config_file)
        database_reference = self.construct_reference(path)
        self.upload_data_to_reference(data, database_reference)

    def get_data(self, path: str) -> Any:
        """
        Retrieves data from the Firebase Realtime Database at the specified path.

        Parameters
        ----------
        path
            The path under which the data is stored.

        Returns
        -------
        Any
            The retrieved data: a dict if an object is stored, otherwise the value as stored (a list, a single
            value, or None if nothing is stored).

        """
        database_reference = self.construct_reference(path)
        return self.get_data_from_reference(database_reference)

    def delete_data(self, path: str) -> None:
        """
        Deletes data from the Firebase Realtime Database at the specified path.

        Parameters
        ----------
        path
            The path that should be deleted.

        Returns
        -------
        None

        """
        database_reference = self.construct_reference(path)
        self.delete_data_from_reference(database_reference)

    def get_data_with_etag(self, path: str) -> tuple[Any, str]:
        """
        Retrieves data and its ETag, a fingerprint of the data's current content.

        Parameters
        ----------
        path
            The path under which the data is stored.

        Returns
        -------
        tuple[Any, str]
            The data and its ETag.

        """
        result = self.construct_reference(path).get_etag()
        return result["value"], result["ETag"]

    def conditional_upload_data(self, data: Any, path: str, etag: str) -> tuple[bool, Any, str]:
        """
        Uploads data only if the data at the path still has the given ETag, that is, if no one changed it
        since it was read with :meth:`get_data_with_etag`.

        Parameters
        ----------
        data
            The data to be uploaded, needs to be JSON serializable. COMPAS objects are converted like in :meth:`upload_data`.
        path
            The path under which the data will be stored.
        etag
            The ETag returned when the data was read.

        Returns
        -------
        tuple[bool, Any, str]
            ``(True, stored data, None)`` if the data was uploaded. The stored data has server values such as
            :data:`SERVER_TIMESTAMP` filled in. ``(False, current data, current ETag)`` if someone changed the data
            first: nothing was uploaded, and the current data and ETag can be used to try again.

        """
        payload = json.loads(json_dumps(data))
        result = self.construct_reference(path).conditional_set(payload, etag)
        # pyrebase returns the stored data on success, and {"ETag": ..., "value": ...} when the ETag did not match.
        if isinstance(result, dict) and set(result) == {"ETag", "value"}:
            return False, result["value"], result["ETag"]
        return True, result, None
