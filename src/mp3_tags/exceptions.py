from pathlib import Path


class Mp3TagsError(Exception):
    """Base exception for application failures."""


class UsageError(Mp3TagsError):
    """Invalid arguments or operation usage."""

    def __init__(self, reason: str = "Invalid usage") -> None:
        super().__init__(reason)


class UnsupportedOperationError(Mp3TagsError):
    """Unsupported field or operation."""

    def __init__(self, name: str | None = None) -> None:
        super().__init__(f"Unsupported field: {name}" if name else "Unsupported operation")


class FileAccessError(Mp3TagsError):
    """File access or filesystem failure."""


class InvalidMediaError(Mp3TagsError):
    """Invalid MP3 or ID3 data."""

    def __init__(self, message: str = "Invalid MP3 or ID3 data") -> None:
        super().__init__(message)


class SafeWriteError(Mp3TagsError):
    """Backup or atomic-write failure."""

    def __init__(self, message: str = "Safe write failed") -> None:
        super().__init__(message)


class PathValidationError(FileAccessError):
    """A path does not meet input requirements."""


def describe_path_error(path: Path, reason: str) -> str:
    return f"{path}: {reason}"
