import shutil
from pathlib import Path

import pytest
from mutagen.id3 import ID3

FIXTURE = Path(__file__).parent / "fixtures" / "project-tone.mp3"


@pytest.fixture
def mp3_v4(tmp_path: Path) -> Path:
    path = tmp_path / "song.mp3"
    shutil.copy2(FIXTURE, path)
    tag = ID3(path)
    tag.save(path, v2_version=4)
    return path


@pytest.fixture
def mp3_v3(tmp_path: Path) -> Path:
    path = tmp_path / "song.mp3"
    shutil.copy2(FIXTURE, path)
    tag = ID3(path)
    tag.save(path, v2_version=3)
    return path


def audio_payload(path: Path) -> bytes:
    data = path.read_bytes()
    sync = data.find(b"\xff\xfb")
    if sync >= 0:
        return data[sync:]
    sync = data.find(b"\xff\xf3")
    return data[sync:] if sync >= 0 else b""
