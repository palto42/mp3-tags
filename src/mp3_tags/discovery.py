import glob
from pathlib import Path

from .exceptions import FileAccessError


def _is_hidden(path: Path) -> bool:
    return any(part.startswith(".") for part in path.parts)


def _resolve_matches(raw: str) -> list[str]:
    matches = glob.glob(raw, recursive=True)
    if matches:
        return matches
    candidate = Path(raw)
    if "*" in raw or "?" in raw or "[" in raw:
        return []
    if candidate.is_symlink() or candidate.exists():
        return [str(candidate)]
    raise FileAccessError()


def _expand_directory(path: Path, recursive: bool) -> list[Path]:
    if path.is_symlink():
        return []
    pattern = "**/*.mp3" if recursive else "*.mp3"
    return [
        candidate
        for candidate in path.glob(pattern)
        if candidate.is_file() and not candidate.is_symlink() and not _is_hidden(candidate)
    ]


def discover_files(inputs: tuple[str, ...] | list[str], recursive: bool = False) -> list[Path]:
    found: set[Path] = set()
    for raw in inputs:
        matches = _resolve_matches(raw)
        for match in matches:
            path = Path(match)
            if path.is_dir() and not path.is_symlink():
                found.update(candidate.resolve() for candidate in _expand_directory(path, recursive))
            elif path.is_symlink():
                raise FileAccessError()
            elif path.is_file() and not _is_hidden(path):
                found.add(path.resolve())
    return sorted(found, key=str)
