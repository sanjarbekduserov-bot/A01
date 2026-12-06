import os
import time

import pytest

from personal_agent import disk_cleanup

OLD = time.time() - 3 * 86400


def old_file(path, size=10):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    os.utime(path, (OLD, OLD))
    return path


@pytest.fixture
def junk(tmp_path, monkeypatch):
    temp = tmp_path / "Temp"
    old_file(temp / "a.tmp", 100)
    old_file(temp / "deep" / "b.tmp", 50)
    (temp / "fresh.tmp").write_bytes(b"x" * 7)  # may still be in use
    monkeypatch.setattr(disk_cleanup, "locations", lambda: {"user-temp": [temp], "crash-dumps": [tmp_path / "none"]})
    monkeypatch.setattr(disk_cleanup, "recycle_bin_bytes", lambda: 0)
    monkeypatch.setattr(disk_cleanup, "large_downloads", lambda: [])
    return temp


def test_scan_counts_only_old_files_and_deletes_nothing(junk):
    report = disk_cleanup.scan()
    assert report["categories"]["user-temp"] == {"files": 2, "bytes": 150}
    assert report["categories"]["crash-dumps"] == {"files": 0, "bytes": 0}
    assert (junk / "a.tmp").exists()


def test_clean_removes_old_files_and_keeps_fresh_ones_and_the_root(junk):
    result = disk_cleanup.clean(["user-temp"])
    assert result["freed"]["user-temp"] == {"files": 2, "bytes": 150}
    assert sorted(p.name for p in junk.rglob("*")) == ["fresh.tmp"]


def test_clean_does_not_follow_a_junction_out_of_the_folder(junk, tmp_path):
    winapi = pytest.importorskip("_winapi")
    outside = old_file(tmp_path / "owner" / "keep.docx")
    winapi.CreateJunction(str(outside.parent), str(junk / "link"))
    disk_cleanup.clean(["user-temp"])
    assert outside.exists()


def test_unknown_category_is_refused():
    with pytest.raises(SystemExit):
        disk_cleanup.command(["clean", "--category", "documents"])


def test_recycle_bin_is_emptied_with_windows_own_command(monkeypatch):
    calls = []
    monkeypatch.setattr(disk_cleanup, "recycle_bin_bytes", lambda: 4096)
    monkeypatch.setattr(disk_cleanup.subprocess, "run", lambda args, **_: calls.append(args))
    result = disk_cleanup.clean(["recycle-bin"])
    assert "Clear-RecycleBin" in " ".join(calls[0])
    assert result["freed"]["recycle-bin"] == {"bytes": 4096}


def test_package_caches_are_cleanup_folders(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    found = disk_cleanup.locations()
    assert found["uv-cache"] == [tmp_path / "uv" / "cache"]
    assert found["npm-cache"] == [tmp_path / "npm-cache"]
    disk_cleanup.command(["clean", "--category", "uv-cache", "--category", "npm-cache"])


def test_a_cleanup_folder_that_is_itself_a_junction_is_skipped(tmp_path, monkeypatch):
    winapi = pytest.importorskip("_winapi")
    outside = old_file(tmp_path / "owner" / "keep.docx")
    winapi.CreateJunction(str(outside.parent), str(tmp_path / "Temp"))
    monkeypatch.setattr(disk_cleanup, "locations", lambda: {"user-temp": [tmp_path / "Temp"]})
    disk_cleanup.clean(["user-temp"])
    assert outside.exists()
