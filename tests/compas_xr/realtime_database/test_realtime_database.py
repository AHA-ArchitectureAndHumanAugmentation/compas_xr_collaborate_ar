import json
import tempfile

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
