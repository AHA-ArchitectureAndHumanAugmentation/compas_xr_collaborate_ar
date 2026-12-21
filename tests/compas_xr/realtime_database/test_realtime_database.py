import copy
import json
import tempfile
import uuid
from collections import OrderedDict
from types import SimpleNamespace

import pytest

from compas_xr.realtime_database import RealtimeDatabase


@pytest.fixture
def database():
    config_path = tempfile.mktemp(suffix=".json", prefix="config_compas_xr")
    with open(config_path, "w+") as config_file:
        data = {
            "apiKey": "x123x123",
            "authDomain": "x123.firebaseapp.com",
            "databaseURL": "https://x123-default-rtdb.europe-west1.firebasedatabase.app",
            "storageBucket": "x123.appspot.com",
        }
        json.dump(data, config_file)
    # The Firebase app is shared between instances, so start each test from this config.
    RealtimeDatabase._shared_app = None
    yield RealtimeDatabase(config_path)
    RealtimeDatabase._shared_app = None


def test_references_keep_their_own_paths(database):
    # pyrebase's child() changes the object it is called on. With one shared object, building a second
    # reference before using the first one turned the first path into "projects/a/projects/b".
    first = database.construct_reference("projects/a")
    second = database.construct_reference("projects/b")

    assert first is not second
    assert first.path == "projects/a"
    assert second.path == "projects/b"


def test_instances_share_the_app_and_its_session(database):
    other = RealtimeDatabase(database.config_path)

    assert database.construct_reference("a").requests is other.construct_reference("b").requests


class FakeReference:
    """Stands in for a pyrebase reference: one value with an ETag, answering like pyrebase does."""

    def __init__(self, store):
        self.store = store

    def get(self):
        value = copy.deepcopy(self.store["value"])
        # pyrebase returns stored objects as OrderedDicts.
        return SimpleNamespace(val=lambda: OrderedDict(value) if isinstance(value, dict) else value)

    def set(self, data):
        self.store["value"] = data
        self.store["etag"] = uuid.uuid4().hex
        return data

    def get_etag(self):
        return {"ETag": self.store["etag"], "value": copy.deepcopy(self.store["value"])}

    def conditional_set(self, data, etag):
        if etag != self.store["etag"]:
            return {"ETag": self.store["etag"], "value": copy.deepcopy(self.store["value"])}
        self.store["value"] = data
        self.store["etag"] = uuid.uuid4().hex
        return data


@pytest.fixture
def store(database, monkeypatch):
    store = {"value": {"cut_a": "open", "cut_b": "open"}, "etag": "first"}
    monkeypatch.setattr(database, "construct_reference", lambda path: FakeReference(store))
    return store


def someone_else_writes(store, value):
    store["value"] = value
    store["etag"] = "changed by someone else"


@pytest.mark.parametrize("stored", [{"cut_a": "open"}, ["closed", "open"], 1764681234000, None])
def test_get_data_returns_what_is_stored(database, store, stored):
    # An object comes back as a dict, as before. Anything else used to fail in dict().
    store["value"] = stored

    data = database.get_data("task")

    assert data == stored
    assert type(data) is type(stored)


def test_upload_data_returns_what_was_stored(database, store):
    # Firebase replies with the stored data, with server values such as SERVER_TIMESTAMP filled in.
    assert database.upload_data({"cut_a": "claimed"}, "task") == {"cut_a": "claimed"}
    assert store["value"] == {"cut_a": "claimed"}


def test_conditional_upload_writes_when_nothing_changed(database, store):
    value, etag = database.get_data_with_etag("task")
    value["cut_a"] = "claimed"

    assert database.conditional_upload_data(value, "task", etag) == (True, {"cut_a": "claimed", "cut_b": "open"}, None)
    assert store["value"]["cut_a"] == "claimed"


def test_conditional_upload_reports_a_conflict(database, store):
    value, etag = database.get_data_with_etag("task")
    someone_else_writes(store, {"cut_a": "open", "cut_b": "claimed"})

    uploaded, current, current_etag = database.conditional_upload_data({"cut_a": "claimed"}, "task", etag)

    assert not uploaded
    assert current == {"cut_a": "open", "cut_b": "claimed"}
    assert current_etag == "changed by someone else"
    assert store["value"]["cut_a"] == "open"


def test_a_stream_reads_a_big_message_quickly():
    import time

    from pyrebase.pyre_sseclient import SSEClient

    import compas_xr.realtime_database  # noqa: F401  speeds up pyrebase's stream client

    data = {"path": "/", "data": {"name": "x" * 300_000}}
    sent = f"event: put\ndata: {json.dumps(data)}\n\nevent: keep-alive\ndata: null\n\n"
    client = SSEClient.__new__(SSEClient)  # without connecting
    client.buf, client.resp_iterator, client.retry, client.last_id = "", iter(sent), 3000, None

    start = time.perf_counter()
    message = next(client)
    assert time.perf_counter() - start < 2  # minutes before
    assert (message.event, json.loads(message.data)) == ("put", data)
    assert next(client) is None  # a keep-alive, without data
