from dataclasses import dataclass
from typing import Literal

Operation = Literal["set", "add", "remove"]
OutputFormat = Literal["text", "json"]


@dataclass(frozen=True)
class ArtworkInfo:
    mime: str
    description: str
    byte_length: int


@dataclass(frozen=True)
class FrameInfo:
    frame_id: str
    values: tuple[str, ...] = ()
    artwork: tuple[ArtworkInfo, ...] = ()


@dataclass(frozen=True)
class TagInfo:
    path: str
    id3_version: str
    frames: tuple[FrameInfo, ...]


@dataclass(frozen=True)
class MutationResult:
    path: str
    changed: bool
    message: str
