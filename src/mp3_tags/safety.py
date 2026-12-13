import os
import shutil
import tempfile
from pathlib import Path
from typing import Protocol

from mutagen.id3 import ID3

from .exceptions import SafeWriteError


class SaveableTag(Protocol):
    def save(self, filename: str | Path, v2_version: int | None = None) -> object: ...


def create_backup(path: Path, force: bool = False) -> Path:
    backup = path.with_name(path.name + ".bak")
    if backup.exists() and not force:
        raise SafeWriteError()
    try:
        shutil.copy2(path, backup)
    except OSError as exc:
        raise SafeWriteError() from exc
    return backup


def atomic_replace(path: Path, mutate: SaveableTag, v2_version: int) -> None:
    temp_path: Path | None = None
    try:
        fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
        os.close(fd)
        temp_path = Path(temp_name)
        shutil.copy2(path, temp_path)
        temp_path.chmod(path.stat().st_mode)
        mutate.save(temp_path, v2_version=v2_version)
        ID3(temp_path)
        os.replace(temp_path, path)
        temp_path = None
    except Exception as exc:
        if isinstance(exc, SafeWriteError):
            raise
        raise SafeWriteError() from exc
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
