from pathlib import Path

import pytest

from mp3_tags.discovery import discover_files
from mp3_tags.exceptions import FileAccessError


def test_directory_discovery_and_deduplication(tmp_path: Path) -> None:
    (tmp_path / "a.mp3").write_bytes(b"a")
    (tmp_path / "b.mp3").write_bytes(b"b")
    (tmp_path / ".hidden.mp3").write_bytes(b"h")
    found = discover_files((str(tmp_path), str(tmp_path / "*.mp3")))
    assert len(found) == 2
    assert all(not path.name.startswith(".") for path in found)


def test_recursive_discovery(tmp_path: Path) -> None:
    subdir = tmp_path / "sub"
    subdir.mkdir()
    (subdir / "song.mp3").write_bytes(b"x")
    found = discover_files((str(tmp_path),), recursive=True)
    assert found == [subdir / "song.mp3"]


def test_hidden_directory_not_discovered(tmp_path: Path) -> None:
    hidden = tmp_path / ".hidden"
    hidden.mkdir()
    (hidden / "song.mp3").write_bytes(b"x")
    assert discover_files((str(hidden),), recursive=True) == []


def test_symlink_rejected(tmp_path: Path) -> None:
    target = tmp_path / "song.mp3"
    target.write_bytes(b"x")
    link = tmp_path / "link.mp3"
    link.symlink_to(target)
    with pytest.raises(FileAccessError):
        discover_files((str(link),))


def test_missing_literal_rejected(tmp_path: Path) -> None:
    with pytest.raises(FileAccessError):
        discover_files((str(tmp_path / "missing.mp3"),))


def test_glob_with_no_matches_is_empty(tmp_path: Path) -> None:
    assert discover_files((str(tmp_path / "*.mp3"),)) == []
