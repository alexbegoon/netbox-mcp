import pytest


def test_header_absent_when_unset(nb):
    nb.call("list_sites", {})
    nb.call("create_site", {"data": {"name": "x"}, "dry_run": True})
    assert nb.branch_headers and set(nb.branch_headers) == {None}


def test_header_absent_when_blank(nb, monkeypatch):
    monkeypatch.setenv("NETBOX_BRANCH", "   ")
    nb.call("list_sites", {})
    assert set(nb.branch_headers) == {None}


def test_header_sent_on_all_methods(nb, monkeypatch):
    monkeypatch.setenv("NETBOX_DRY_RUN", "0")
    monkeypatch.setenv("NETBOX_BRANCH", " 4n6j4zvf ")
    nb.call("list_sites", {})
    nb.call("create_site", {"data": {"name": "x"}})
    nb.call("update_site", {"id": 7, "data": {"name": "y"}})
    nb.call("delete_site", {"id": 7})
    assert nb.log == ["GET", "POST", "PATCH", "DELETE"]
    assert nb.branch_headers == ["4n6j4zvf"] * 4


def test_toggled_per_call(nb, monkeypatch):
    monkeypatch.setenv("NETBOX_BRANCH", "abc123")
    nb.call("list_sites", {})
    monkeypatch.delenv("NETBOX_BRANCH")
    nb.call("list_sites", {})
    assert nb.branch_headers == ["abc123", None]


@pytest.mark.parametrize("bad", ["a b", "x\r\nEvil: 1", "a;b", "ä", "a/b"])
def test_invalid_branch_rejected(nb, monkeypatch, bad):
    monkeypatch.setenv("NETBOX_BRANCH", bad)
    with pytest.raises(Exception) as ei:
        nb.call("list_sites", {})
    assert "NETBOX_BRANCH" in str(ei.value)
    assert nb.log == []


def test_preview_shows_branch(nb, monkeypatch):
    r = nb.res(nb.call("create_site", {"data": {"name": "x"}}))
    assert r["branch"] is None
    monkeypatch.setenv("NETBOX_BRANCH", "4n6j4zvf")
    r = nb.res(nb.call("update_site", {"id": 7, "data": {"name": "y"}}))
    assert r["branch"] == "4n6j4zvf" and r["dry_run"] is True


def test_confirm_not_valid_across_branches(nb, monkeypatch):
    args = {"data": {"name": "x"}}
    r = nb.res(nb.call("create_site", args))
    monkeypatch.setenv("NETBOX_BRANCH", "4n6j4zvf")
    nb.refused("create_site", {**args, "confirm": r["preview_id"]})


def test_status_reports_branch(nb, monkeypatch):
    assert nb.res(nb.call("netbox_status", {}))["branch"] is None
    monkeypatch.setenv("NETBOX_BRANCH", "4n6j4zvf")
    assert nb.res(nb.call("netbox_status", {}))["branch"] == "4n6j4zvf"
