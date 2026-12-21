import json
import tempfile
from types import SimpleNamespace

import pytest

from compas_xr.storage import Storage


class FakeRequests:
    """Answers like Firebase's list request: two files per page, and only the files directly in the folder."""

    def __init__(self, names):
        self.names, self.asked = names, []

    def get(self, url, params):
        self.asked.append((url, dict(params)))
        found = [name for name in self.names if name.startswith(params["prefix"]) and "/" not in name[len(params["prefix"]) :]]
        start = int(params.get("pageToken", 0))
        result = {"items": [{"name": name} for name in found[start : start + 2]]}
        if start + 2 < len(found):
            result["nextPageToken"] = str(start + 2)
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: result)


@pytest.fixture
def requests():
    names = ["global/users/c.json", "global/users/a.json", "global/users/b.json", "global/users/old/d.json", "global/tools/t.json"]
    fake = FakeRequests(names)
    bucket = SimpleNamespace(storage_bucket="https://firebasestorage.googleapis.com/v0/b/x123", requests=fake)
    Storage._shared_app = SimpleNamespace(storage=lambda: bucket)
    yield fake
    Storage._shared_app = None


@pytest.fixture
def storage():
    config_path = tempfile.mktemp(suffix=".json", prefix="config_compas_xr")
    with open(config_path, "w+") as config_file:
        json.dump({"apiKey": "x123x123", "authDomain": "x123.firebaseapp.com", "databaseURL": "https://x123.firebaseio.com", "storageBucket": "x123.appspot.com"}, config_file)
    # The Firebase app is shared between instances, so start each test from this config.
    Storage._shared_app = None
    yield Storage(config_path)
    Storage._shared_app = None


def test_references_keep_their_own_paths(storage):
    # pyrebase's child() changes the object it is called on. With one shared object, building a second
    # reference before using the first one turned the first path into "users/a.json/tools/b.json".
    first = storage.construct_reference("users/a.json")
    second = storage.construct_reference("tools/b.json")

    assert first is not second
    assert (first.path, second.path) == ("users/a.json", "tools/b.json")
    assert first.requests is second.requests


def test_list_files_gives_every_page_but_not_the_subfolders(requests):
    assert Storage("unused").list_files("/global/users/") == ["global/users/a.json", "global/users/b.json", "global/users/c.json"]
    assert [params.get("pageToken") for _, params in requests.asked] == [None, "2"]
    assert requests.asked[0] == ("https://firebasestorage.googleapis.com/v0/b/x123/o", {"prefix": "global/users/", "delimiter": "/"})


def test_list_files_of_an_empty_folder(requests):
    assert Storage("unused").list_files("global/actions") == []
