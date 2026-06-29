import json

from paperfetch.store import LocalStore


def test_save_and_has(tmp_path):
    s = LocalStore(tmp_path)
    assert not s.has("10.x/y")
    data = b"%PDF-1.7 hello"
    path = s.save("10.x/y", data, {"title": "T", "url": "u", "authors": None})
    assert s.has("10.x/y")
    m = json.loads((tmp_path / "manifest.json").read_text())
    e = m["10.x/y"]
    assert e["status"] == "stored" and e["bytes"] == len(data) and len(e["sha256"]) == 64
    assert e["title"] == "T" and "authors" not in e  # None metadata dropped
    assert (tmp_path / e["path"]).read_bytes() == data


def test_record_failure_then_not_has(tmp_path):
    s = LocalStore(tmp_path)
    s.record_failure("k", "not_found")
    assert not s.has("k")
    m = json.loads((tmp_path / "manifest.json").read_text())
    assert m["k"]["status"] == "failed" and m["k"]["reason"] == "not_found"


def test_failure_does_not_overwrite_stored(tmp_path):
    s = LocalStore(tmp_path)
    s.save("k", b"%PDF-1.7 x", {"title": "T"})
    s.record_failure("k", "not_found")  # must NOT clobber a successful store
    assert s.has("k")
