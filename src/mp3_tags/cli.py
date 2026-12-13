from pathlib import Path
from typing import Annotated, Literal

import typer

from .discovery import discover_files
from .exceptions import (
    FileAccessError,
    InvalidMediaError,
    Mp3TagsError,
    SafeWriteError,
    UnsupportedOperationError,
    UsageError,
)
from .fields import SUPPORTED_FIELDS
from .operations import add_tag, convert_genres, remove_tag, set_tag, show_tags
from .output import format_tag_info_json, format_tag_info_text

app = typer.Typer(
    help="Safely inspect and modify MP3 ID3 metadata.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


def _version_callback(value: bool) -> bool:
    if value:
        from importlib.metadata import version

        typer.echo(version("mp3-tags"))
        raise typer.Exit()
    return value


def _exit_code(exc: Mp3TagsError) -> int:
    if isinstance(exc, UsageError):
        return 2
    if isinstance(exc, UnsupportedOperationError):
        return 3
    if isinstance(exc, FileAccessError):
        return 4
    if isinstance(exc, InvalidMediaError):
        return 5
    if isinstance(exc, SafeWriteError):
        return 6
    return 1


def _show_error(exc: Mp3TagsError) -> None:
    typer.echo(f"Error: {exc}", err=True)


@app.command("show")
def show_command(
    path: Annotated[Path, typer.Argument(help="MP3 file to inspect")],
    output_format: Annotated[
        Literal["text", "json"],
        typer.Option("--output-format", "-f", help="Output format"),
    ] = "text",
    json_output: Annotated[
        bool,
        typer.Option("--json", "-j", help="Print machine-readable JSON"),
    ] = False,
) -> None:
    try:
        info = show_tags(path)
    except Mp3TagsError as exc:
        _show_error(exc)
        raise typer.Exit(_exit_code(exc)) from exc
    use_json = json_output or output_format == "json"
    typer.echo(format_tag_info_json(info) if use_json else format_tag_info_text(info))


@app.command("set")
def set_command(
    arguments: Annotated[
        list[str],
        typer.Argument(help="MP3 paths, then field and value"),
    ],
    dry_run: Annotated[bool, typer.Option("--dry-run", "-d")] = False,
    backup: Annotated[bool, typer.Option("--backup", "-b")] = False,
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
    recursive: Annotated[bool, typer.Option("--recursive", "-r")] = False,
    fail_fast: Annotated[bool, typer.Option("--fail-fast", "-F")] = False,
) -> None:
    if len(arguments) < 3:
        raise typer.Exit(2)
    paths = arguments[:-2]
    field = arguments[-2]
    value = arguments[-1]
    _run_mutation(
        "set",
        paths,
        field,
        value,
        dry_run=dry_run,
        backup=backup,
        force=force,
        recursive=recursive,
        fail_fast=fail_fast,
    )


@app.command("add")
def add_command(
    arguments: Annotated[
        list[str],
        typer.Argument(help="MP3 paths, then field and value"),
    ],
    allow_duplicate: Annotated[
        bool,
        typer.Option("--allow-duplicate", "-a", help="Allow duplicate values"),
    ] = False,
    dry_run: Annotated[bool, typer.Option("--dry-run", "-d")] = False,
    backup: Annotated[bool, typer.Option("--backup", "-b")] = False,
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
    recursive: Annotated[bool, typer.Option("--recursive", "-r")] = False,
    fail_fast: Annotated[bool, typer.Option("--fail-fast", "-F")] = False,
) -> None:
    if len(arguments) < 3:
        raise typer.Exit(2)
    paths = arguments[:-2]
    field = arguments[-2]
    value = arguments[-1]
    _run_mutation(
        "add",
        paths,
        field,
        value,
        allow_duplicate=allow_duplicate,
        dry_run=dry_run,
        backup=backup,
        force=force,
        recursive=recursive,
        fail_fast=fail_fast,
    )


@app.command("remove")
def remove_command(
    arguments: Annotated[
        list[str],
        typer.Argument(help="MP3 paths and field"),
    ],
    value: Annotated[str | None, typer.Option("--value", "-v", help="Remove only this value")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run", "-d")] = False,
    backup: Annotated[bool, typer.Option("--backup", "-b")] = False,
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
    recursive: Annotated[bool, typer.Option("--recursive", "-r")] = False,
    fail_fast: Annotated[bool, typer.Option("--fail-fast", "-F")] = False,
) -> None:
    if len(arguments) < 2:
        raise typer.Exit(2)
    paths = arguments[:-1]
    field = arguments[-1]
    _run_mutation(
        "remove",
        paths,
        field,
        value,
        dry_run=dry_run,
        backup=backup,
        force=force,
        recursive=recursive,
        fail_fast=fail_fast,
    )


@app.command("convert-genres")
def convert_genres_command(
    paths: Annotated[
        list[str],
        typer.Argument(help="MP3 file, glob, or directory"),
    ],
    from_separator: Annotated[
        str,
        typer.Option("--from-separator", "-s", help="Source genre separator"),
    ],
    genre_separator: Annotated[
        str,
        typer.Option("--genre-separator", "-g", help="Target genre separator"),
    ] = ";",
    dry_run: Annotated[bool, typer.Option("--dry-run", "-d")] = False,
    backup: Annotated[bool, typer.Option("--backup", "-b")] = False,
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
    recursive: Annotated[bool, typer.Option("--recursive", "-r")] = False,
    fail_fast: Annotated[bool, typer.Option("--fail-fast", "-F")] = False,
) -> None:
    if not from_separator or not from_separator.strip():
        raise typer.Exit(2)
    if not genre_separator or not genre_separator.strip():
        raise typer.Exit(2)
    failed = False
    try:
        files = discover_files(paths, recursive=recursive)
    except Mp3TagsError as exc:
        _show_error(exc)
        raise typer.Exit(_exit_code(exc)) from exc
    for path in files:
        try:
            result = convert_genres(
                path,
                from_separator,
                genre_separator,
                dry_run=dry_run,
                backup=backup,
                force=force,
            )
            status = "OK" if result.changed else "UNCHANGED"
            typer.echo(f"{status}: {path}: {result.message}")
        except Mp3TagsError as exc:
            failed = True
            typer.echo(f"Error: {path}: {exc}", err=True)
            if fail_fast:
                raise typer.Exit(_exit_code(exc)) from exc
    if failed:
        raise typer.Exit(1)


def _run_mutation(
    operation: str,
    paths: tuple[str, ...] | list[str],
    field: str,
    value: str | None,
    *,
    allow_duplicate: bool = False,
    dry_run: bool = False,
    backup: bool = False,
    force: bool = False,
    recursive: bool = False,
    fail_fast: bool = False,
) -> None:
    failed = False
    try:
        files = discover_files(paths, recursive=recursive)
    except Mp3TagsError as exc:
        _show_error(exc)
        raise typer.Exit(_exit_code(exc)) from exc
    for path in files:
        try:
            if operation == "set":
                if value is None:
                    raise UsageError()
                result = set_tag(path, field, value, dry_run=dry_run, backup=backup, force=force)
            elif operation == "add":
                if value is None:
                    raise UsageError()
                result = add_tag(
                    path,
                    field,
                    value,
                    allow_duplicate=allow_duplicate,
                    dry_run=dry_run,
                    backup=backup,
                    force=force,
                )
            else:
                result = remove_tag(
                    path,
                    field,
                    value=value,
                    dry_run=dry_run,
                    backup=backup,
                    force=force,
                )
            status = "OK" if result.changed else "UNCHANGED"
            typer.echo(f"{status}: {path}: {result.message}")
        except Mp3TagsError as exc:
            failed = True
            typer.echo(f"Error: {path}: {exc}", err=True)
            if fail_fast:
                raise typer.Exit(_exit_code(exc)) from exc
    if failed:
        raise typer.Exit(1)


@app.command("list-fields")
def list_fields_command() -> None:
    for name, definition in sorted(SUPPORTED_FIELDS.items()):
        typer.echo(f"{name}\t{definition.frame_id}\t{definition.cardinality}")


@app.command("version")
def version_command() -> None:
    from importlib.metadata import version

    typer.echo(version("mp3-tags"))


@app.callback()
def callback(
    show_version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show the application version and exit.",
        ),
    ] = False,
) -> None:
    pass
