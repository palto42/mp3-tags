from pathlib import Path

import pytest
from mutagen.id3 import ID3

from mp3_tags.exceptions import InvalidMediaError, PathValidationError, SafeWriteError
from mp3_tags.id3_backend import inspect_tag, validate_mp3
from mp3_tags.safety import create_backup


def test_missing_file_validation() -> None:
    with pytest.raises(PathValidationError):
        validate_mp3(Path("/does/not/exist.mp3"))


def test_directory_validation(tmp_path: Path) -> None:
    with pytest.raises(PathValidationError):
        validate_mp3(tmp_path, for_write=True)


def test_invalid_mp3(tmp_path: Path) -> None:
    path = tmp_path / "bad.mp3"
    path.write_bytes(b"not an mp3")
    with pytest.raises(InvalidMediaError):
        validate_mp3(path)
    with pytest.raises(InvalidMediaError):
        inspect_tag(path)


def test_missing_tag_is_loaded_safely(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    for frame_id in list(tag.keys()):
        del tag[frame_id]
    tag.save(mp3_v4)
    assert inspect_tag(mp3_v4).frames == ()


def test_backup_missing_and_force(tmp_path: Path) -> None:
    path = tmp_path / "song.mp3"
    path.write_bytes(b"test")
    backup = create_backup(path)
    assert backup.read_bytes() == b"test"
    with pytest.raises(SafeWriteError):
        create_backup(path)
    assert create_backup(path, force=True).is_file()


def test_symlink_validation(mp3_v4: Path, tmp_path: Path) -> None:
    link = tmp_path / "link.mp3"
    link.symlink_to(mp3_v4)
    with pytest.raises(PathValidationError):
        validate_mp3(link)


def test_directory_is_invalid_for_write(tmp_path: Path) -> None:
    with pytest.raises(PathValidationError):
        validate_mp3(tmp_path, for_write=True)


def test_corrupt_id3_header(tmp_path: Path) -> None:
    path = tmp_path / "corrupt.mp3"
    path.write_bytes(b"ID3\x04\x00\x00\xff\xff\xff\xff" + b"corrupt")
    with pytest.raises(InvalidMediaError):
        inspect_tag(path)
