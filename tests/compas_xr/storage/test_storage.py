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
    Storage._shared_storage = SimpleNamespace(storage_bucket="https://firebasestorage.googleapis.com/v0/b/x123", requests=fake)
    yield fake
    Storage._shared_storage = None


def test_list_files_gives_every_page_but_not_the_subfolders(requests):
    assert Storage("unused").list_files("/global/users/") == ["global/users/a.json", "global/users/b.json", "global/users/c.json"]
    assert [params.get("pageToken") for _, params in requests.asked] == [None, "2"]
    assert requests.asked[0] == ("https://firebasestorage.googleapis.com/v0/b/x123/o", {"prefix": "global/users/", "delimiter": "/"})


def test_list_files_of_an_empty_folder(requests):
    assert Storage("unused").list_files("global/actions") == []
