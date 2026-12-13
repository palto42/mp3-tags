from pathlib import Path

from .exceptions import UsageError
from .fields import resolve_field
from .id3_backend import (
    add_frame,
    convert_genre_separator,
    id3_version,
    inspect_tag,
    load_tag,
    remove_frame,
    set_frame,
    validate_mp3,
)
from .models import MutationResult, TagInfo
from .safety import atomic_replace, create_backup


def show_tags(path: Path) -> TagInfo:
    return inspect_tag(path)


def set_tag(
    path: Path,
    field_name: str,
    value: str,
    *,
    dry_run: bool = False,
    backup: bool = False,
    force: bool = False,
) -> MutationResult:
    validate_mp3(path, for_write=not dry_run)
    if not value.strip():
        raise UsageError()
    definition = resolve_field(field_name)
    tag = load_tag(path)
    changed = set_frame(tag, definition, value)
    if not changed:
        return MutationResult(str(path), False, "No change")
    if dry_run:
        return MutationResult(str(path), True, f"Would set {definition.alias} to {value!r}")
    if backup:
        create_backup(path, force=force)
    atomic_replace(path, tag, id3_version(tag))
    return MutationResult(str(path), True, f"Set {definition.alias}")


def add_tag(
    path: Path,
    field_name: str,
    value: str,
    *,
    allow_duplicate: bool = False,
    dry_run: bool = False,
    backup: bool = False,
    force: bool = False,
) -> MutationResult:
    validate_mp3(path, for_write=not dry_run)
    if not value.strip():
        raise UsageError()
    definition = resolve_field(field_name)
    if definition.cardinality == "single":
        raise UsageError()
    tag = load_tag(path)
    changed = add_frame(tag, definition, value, allow_duplicate=allow_duplicate)
    if not changed:
        return MutationResult(str(path), False, "Value already exists")
    if dry_run:
        return MutationResult(str(path), True, f"Would add {definition.alias} value {value!r}")
    if backup:
        create_backup(path, force=force)
    atomic_replace(path, tag, id3_version(tag))
    return MutationResult(str(path), True, f"Added {definition.alias} value")


def remove_tag(
    path: Path,
    field_name: str,
    *,
    value: str | None = None,
    dry_run: bool = False,
    backup: bool = False,
    force: bool = False,
) -> MutationResult:
    validate_mp3(path, for_write=not dry_run)
    definition = resolve_field(field_name)
    tag = load_tag(path)
    changed = remove_frame(tag, definition, value)
    if not changed:
        return MutationResult(str(path), False, "No matching frame or value")
    if dry_run:
        message = f"Would remove {definition.alias}"
        if value is not None:
            message += f" value {value!r}"
        return MutationResult(str(path), True, message)
    if backup:
        create_backup(path, force=force)
    atomic_replace(path, tag, id3_version(tag))
    return MutationResult(str(path), True, f"Removed {definition.alias}")


def convert_genres(
    path: Path,
    from_separator: str,
    to_separator: str = ";",
    *,
    dry_run: bool = False,
    backup: bool = False,
    force: bool = False,
) -> MutationResult:
    validate_mp3(path, for_write=not dry_run)
    if not from_separator or not from_separator.strip():
        raise UsageError()
    if not to_separator or not to_separator.strip():
        raise UsageError()
    tag = load_tag(path)
    changed = convert_genre_separator(tag, from_separator, to_separator)
    if not changed:
        return MutationResult(str(path), False, "Genre separator unchanged")
    if dry_run:
        return MutationResult(
            str(path),
            True,
            f"Would convert genre separator {from_separator!r} to {to_separator!r}",
        )
    if backup:
        create_backup(path, force=force)
    atomic_replace(path, tag, id3_version(tag))
    return MutationResult(
        str(path),
        True,
        f"Converted genre separator {from_separator!r} to {to_separator!r}",
    )
