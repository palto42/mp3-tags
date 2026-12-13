from dataclasses import dataclass
from typing import Literal

from .exceptions import UnsupportedOperationError

Cardinality = Literal["single", "multi"]


@dataclass(frozen=True)
class FieldDefinition:
    alias: str
    frame_id: str
    cardinality: Cardinality
    kind: Literal["text", "comment", "lyrics"] = "text"


SUPPORTED_FIELDS: dict[str, FieldDefinition] = {
    "title": FieldDefinition("title", "TIT2", "single"),
    "artist": FieldDefinition("artist", "TPE1", "multi"),
    "album": FieldDefinition("album", "TALB", "single"),
    "album_artist": FieldDefinition("album_artist", "TPE2", "multi"),
    "track": FieldDefinition("track", "TRCK", "single"),
    "disc": FieldDefinition("disc", "TPOS", "single"),
    "date": FieldDefinition("date", "TDRC", "single"),
    "year": FieldDefinition("year", "TDRC", "single"),
    "genre": FieldDefinition("genre", "TCON", "multi"),
    "composer": FieldDefinition("composer", "TCOM", "multi"),
    "comment": FieldDefinition("comment", "COMM", "multi", "comment"),
    "lyrics": FieldDefinition("lyrics", "USLT", "multi", "lyrics"),
}

ALIASES = {
    "albumartist": "album_artist",
    "album-artist": "album_artist",
}


def resolve_field(name: str) -> FieldDefinition:
    normalized = name.strip().lower().replace("-", "_").replace(" ", "_")
    normalized = ALIASES.get(normalized, normalized)
    try:
        return SUPPORTED_FIELDS[normalized]
    except KeyError as exc:
        raise UnsupportedOperationError(name) from exc
