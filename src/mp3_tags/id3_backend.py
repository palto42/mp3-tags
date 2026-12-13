import os
from pathlib import Path

from mutagen import File
from mutagen.id3 import APIC, COMM, ID3, USLT, Frames, ID3NoHeaderError

from .exceptions import InvalidMediaError, PathValidationError, UsageError
from .fields import FieldDefinition
from .models import ArtworkInfo, FrameInfo, TagInfo


def validate_mp3(path: Path, for_write: bool = False) -> None:
    if path.is_symlink():
        raise PathValidationError()
    if not path.exists():
        raise PathValidationError()
    if not path.is_file():
        raise PathValidationError()
    if not os.access(path, os.R_OK):
        raise PathValidationError()
    if for_write and not os.access(path, os.W_OK):
        raise PathValidationError()
    try:
        media = File(path, easy=False)
    except Exception as exc:
        raise InvalidMediaError() from exc
    if media is None or media.mime is None or "audio/mpeg" not in media.mime:
        raise InvalidMediaError()


def load_tag(path: Path) -> ID3:
    try:
        return ID3(path)
    except ID3NoHeaderError:
        return ID3()
    except Exception as exc:
        raise InvalidMediaError() from exc


def id3_version(tag: ID3) -> int:
    major = tag.version[0] if tag.version else 4
    return 3 if major == 3 else 4


def _text_values(frame: object) -> tuple[str, ...]:
    text = getattr(frame, "text", None)
    if isinstance(text, list):
        result: list[str] = []
        for item in text:
            if isinstance(item, str):
                result.append(item)
        return tuple(result)
    if isinstance(text, str):
        return (text,)
    return ()


def _genre_style(values: list[str]) -> tuple[str, list[str]]:
    joined = ";".join(values)
    if ";" in joined:
        return ";", [item.strip() for value in values for item in value.split(";") if item.strip()]
    if "/" in joined:
        return "/", [item.strip() for value in values for item in value.split("/") if item.strip()]
    if len(values) > 1:
        return ";", [item.strip() for item in values if item.strip()]
    return ";", [item.strip() for item in values if item.strip()]


def _store_genres(tag: ID3, definition: FieldDefinition, style: str, genres: list[str]) -> None:
    frame_class = Frames[definition.frame_id]
    if style == "native":
        tag[definition.frame_id] = frame_class(encoding=3, text=genres)
    else:
        tag[definition.frame_id] = frame_class(encoding=3, text=[style.join(genres)])


def convert_genre_separator(tag: ID3, from_separator: str, to_separator: str) -> bool:
    if from_separator == to_separator:
        return False
    frame = tag.get("TCON")
    if frame is None:
        return False
    existing = list(_text_values(frame))
    converted: list[str] = []
    changed = False
    for text_value in existing:
        if from_separator not in text_value:
            converted.append(text_value)
            continue
        parts = [part.strip() for part in text_value.split(from_separator)]
        converted.append(to_separator.join(part for part in parts if part))
        changed = True
    if not changed:
        return False
    frame_class = Frames["TCON"]
    tag["TCON"] = frame_class(encoding=3, text=converted)
    return True


def inspect_tag(path: Path) -> TagInfo:
    validate_mp3(path)
    tag = load_tag(path)
    frames: list[FrameInfo] = []
    for frame_id in sorted(tag.keys()):
        frame = tag[frame_id]
        artwork: tuple[ArtworkInfo, ...] = ()
        values: tuple[str, ...] = ()
        if isinstance(frame, APIC):
            artwork = (
                ArtworkInfo(
                    mime=frame.mime,
                    description=frame.desc,
                    byte_length=len(frame.data),
                ),
            )
        elif isinstance(frame, COMM):
            if isinstance(frame.text, list):
                values = tuple(item for item in frame.text if isinstance(item, str))
            elif isinstance(frame.text, str):
                values = (frame.text,)
        elif isinstance(frame, USLT):
            values = (frame.text,) if isinstance(frame.text, str) else ()
        else:
            values = _text_values(frame)
        frames.append(FrameInfo(frame_id=frame_id, values=values, artwork=artwork))
    return TagInfo(
        path=str(path),
        id3_version=f"2.{id3_version(tag)}",
        frames=tuple(frames),
    )


def set_frame(tag: ID3, definition: FieldDefinition, value: str) -> bool:
    if definition.kind == "comment":
        tag.setall(definition.frame_id, [COMM(encoding=3, lang="eng", desc="", text=value)])
        return True
    if definition.kind == "lyrics":
        tag.setall(definition.frame_id, [USLT(encoding=3, lang="eng", desc="", text=value)])
        return True
    frame = tag.get(definition.frame_id)
    old = _text_values(frame) if frame is not None else ()
    if old == (value,):
        return False
    frame_class = Frames[definition.frame_id]
    if definition.cardinality == "multi":
        tag[definition.frame_id] = frame_class(encoding=3, text=[value])
    else:
        tag[definition.frame_id] = frame_class(encoding=3, text=value)
    return True


def _add_genre(tag: ID3, definition: FieldDefinition, value: str, allow_duplicate: bool) -> bool:
    frame = tag.get(definition.frame_id)
    existing = list(_text_values(frame)) if frame is not None else []
    style, genres = _genre_style(existing)
    if not allow_duplicate and any(item.casefold() == value.strip().casefold() for item in genres):
        return False
    genres.append(value.strip())
    _store_genres(tag, definition, style, genres)
    return True


def add_frame(tag: ID3, definition: FieldDefinition, value: str, allow_duplicate: bool = False) -> bool:
    if definition.cardinality == "single":
        raise UsageError()
    if definition.kind == "comment":
        existing = list(tag.getall(definition.frame_id))
        if not allow_duplicate:
            for comment in existing:
                comment_values = comment.text if isinstance(comment.text, list) else [comment.text]
                if any(str(item).casefold() == value.casefold() for item in comment_values):
                    return False
        existing.append(COMM(encoding=3, lang="eng", desc="", text=value))
        tag.setall(definition.frame_id, existing)
        return True
    if definition.kind == "lyrics":
        existing = list(tag.getall(definition.frame_id))
        if any(lyric.text == value for lyric in existing) and not allow_duplicate:
            return False
        existing.append(USLT(encoding=3, lang="eng", desc="", text=value))
        tag.setall(definition.frame_id, existing)
        return True
    if definition.frame_id == "TCON":
        return _add_genre(tag, definition, value, allow_duplicate)
    frame = tag.get(definition.frame_id)
    existing = list(_text_values(frame)) if frame is not None else []
    if not allow_duplicate and any(item.casefold() == value.casefold() for item in existing):
        return False
    existing.append(value)
    frame_class = Frames[definition.frame_id]
    tag[definition.frame_id] = frame_class(encoding=3, text=existing)
    return True


def _remove_special(tag: ID3, definition: FieldDefinition, value: str | None) -> bool:
    frames = tag.getall(definition.frame_id)
    if value is None:
        if not frames:
            return False
        tag.delall(definition.frame_id)
        return True
    if definition.kind == "comment":
        remaining = [
            comment
            for comment in frames
            if value not in (comment.text if isinstance(comment.text, list) else [comment.text])
        ]
    else:
        remaining = [lyric for lyric in frames if lyric.text != value]
    if len(remaining) == len(tag.getall(definition.frame_id)):
        return False
    if remaining:
        tag.setall(definition.frame_id, remaining)
    else:
        del tag[definition.frame_id]
    return True


def _remove_text(tag: ID3, definition: FieldDefinition, value: str) -> bool:
    frame = tag.get(definition.frame_id)
    if frame is None:
        return False
    existing = _text_values(frame)
    remaining_text = [item for item in existing if item.casefold() != value.casefold()]
    if len(remaining_text) == len(existing):
        return False
    if not remaining_text:
        del tag[definition.frame_id]
        return True
    frame_class = Frames[definition.frame_id]
    tag[definition.frame_id] = frame_class(encoding=3, text=remaining_text)
    return True


def _remove_genre(tag: ID3, definition: FieldDefinition, value: str) -> bool:
    frame = tag.get(definition.frame_id)
    if frame is None:
        return False
    existing = list(_text_values(frame))
    joined = ";".join(existing)
    if ";" in joined:
        style = ";"
        genres = [item.strip() for item in existing for item in item.split(";") if item.strip()]
    elif "/" in joined:
        style = "/"
        genres = [item.strip() for item in existing for item in item.split("/") if item.strip()]
    else:
        style = "native"
        genres = [item.strip() for item in existing if item.strip()]
    remaining = [item for item in genres if item.casefold() != value.strip().casefold()]
    if len(remaining) == len(genres):
        return False
    if not remaining:
        del tag[definition.frame_id]
        return True
    _store_genres(tag, definition, style, remaining)
    return True


def remove_frame(tag: ID3, definition: FieldDefinition, value: str | None) -> bool:
    if definition.kind in ("comment", "lyrics"):
        return _remove_special(tag, definition, value)
    if value is None:
        if definition.frame_id not in tag:
            return False
        del tag[definition.frame_id]
        return True
    if definition.frame_id == "TCON":
        return _remove_genre(tag, definition, value)
    return _remove_text(tag, definition, value)
