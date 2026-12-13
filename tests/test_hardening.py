from pathlib import Path
from types import SimpleNamespace

import pytest
from mutagen.id3 import ID3, TCON
from typer.testing import CliRunner

from mp3_tags.cli import app
from mp3_tags.exceptions import PathValidationError, SafeWriteError, UnsupportedOperationError, UsageError
from mp3_tags.fields import resolve_field
from mp3_tags.id3_backend import (
    _genre_style,
    _remove_genre,
    _store_genres,
    _text_values,
    add_frame,
    convert_genre_separator,
    id3_version,
    load_tag,
    remove_frame,
    set_frame,
)
from mp3_tags.models import FrameInfo, TagInfo
from mp3_tags.operations import add_tag, remove_tag, set_tag, show_tags
from mp3_tags.output import format_tag_info_json, format_tag_info_text
from mp3_tags.safety import atomic_replace, create_backup

runner = CliRunner()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("artist", "Artist"),
        ("album", "Album"),
        ("album_artist", "Album Artist"),
        ("track", "1"),
        ("disc", "1"),
        ("date", "2025"),
        ("composer", "Composer"),
        ("comment", "Comment"),
        ("lyrics", "Lyrics"),
    ],
)
def test_set_supported_fields(mp3_v4: Path, field: str, value: str) -> None:
    result = set_tag(mp3_v4, field, value)
    assert result.changed


def test_comment_and_lyrics_add_remove(mp3_v4: Path) -> None:
    assert add_tag(mp3_v4, "comment", "Second").changed
    assert add_tag(mp3_v4, "lyrics", "Second").changed
    assert not add_tag(mp3_v4, "comment", "Second").changed
    assert not add_tag(mp3_v4, "lyrics", "Second").changed
    assert remove_tag(mp3_v4, "comment", value="Second").changed
    assert remove_tag(mp3_v4, "lyrics", value="Second").changed


def test_whitespace_value_and_missing_remove(mp3_v4: Path) -> None:
    with pytest.raises(UsageError):
        set_tag(mp3_v4, "title", "   ")
    with pytest.raises(UsageError):
        add_tag(mp3_v4, "title", "   ")
    assert not remove_tag(mp3_v4, "genre", value="Missing").changed


def test_missing_frame_set_and_id3_version(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    del tag["TALB"]
    tag.save(mp3_v4)
    assert set_tag(mp3_v4, "album", "Created").changed
    assert id3_version(load_tag(mp3_v4)) == 4


def test_create_all_mutation_frame_types_from_empty_tags(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    for frame_id in list(tag.keys()):
        del tag[frame_id]
    tag.save(mp3_v4)
    assert set_tag(mp3_v4, "title", "Created title").changed
    assert add_tag(mp3_v4, "artist", "Created artist").changed
    assert add_tag(mp3_v4, "genre", "Created genre").changed
    assert set_tag(mp3_v4, "comment", "Created comment").changed
    assert set_tag(mp3_v4, "lyrics", "Created lyrics").changed


def test_direct_backend_text_and_frame_branches(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    assert _text_values(None) == ()
    assert _text_values(SimpleNamespace(text="text")) == ("text",)
    assert _text_values(type("x", (), {"text": ["a", "b"]})()) == ("a", "b")

    title = resolve_field("title")
    artist = resolve_field("artist")
    comment = resolve_field("comment")
    lyrics = resolve_field("lyrics")
    assert set_frame(tag, title, "Direct title")
    assert not set_frame(tag, title, "Direct title")
    assert add_frame(tag, artist, "Direct artist")
    assert not add_frame(tag, artist, "direct artist")
    assert set_frame(tag, comment, "Direct comment")
    assert set_frame(tag, lyrics, "Direct lyrics")
    assert not remove_frame(tag, artist, "Missing")
    assert remove_frame(tag, title, None)


def test_artwork_and_output_formatting(mp3_v4: Path) -> None:
    info = show_tags(mp3_v4)
    assert any(frame.artwork for frame in info.frames)
    text = format_tag_info_text(info)
    assert "artwork" in text
    json_text = format_tag_info_json(info)
    assert '"artwork"' in json_text


def test_output_empty_frame_and_empty_artwork() -> None:
    info = TagInfo(path="empty.mp3", id3_version="2.4", frames=(FrameInfo(frame_id="PRIV"),))
    text = format_tag_info_text(info)
    assert "PRIV" in text
    assert '"frames"' in format_tag_info_json(info)


def test_unsupported_field_error() -> None:
    with pytest.raises(UnsupportedOperationError):
        resolve_field("does-not-exist")


def test_atomic_replace_success_and_backup_restore(tmp_path: Path, mp3_v4: Path) -> None:
    target = tmp_path / "song.mp3"
    target.write_bytes(mp3_v4.read_bytes())
    tag = ID3(target)
    tag["TIT2"] = type(tag["TIT2"])(encoding=3, text="Atomic")
    atomic_replace(target, tag, 4)
    assert ID3(target)["TIT2"].text == ["Atomic"]


def test_cli_unsupported_and_missing(mp3_v4: Path) -> None:
    unsupported = runner.invoke(app, ["set", str(mp3_v4), "unknown", "value"])
    assert unsupported.exit_code == 1
    missing = runner.invoke(app, ["show", "missing.mp3"])
    assert missing.exit_code in (4, 5)


def test_cli_empty_list_fields_and_remove_whole(mp3_v4: Path) -> None:
    result = runner.invoke(app, ["remove", str(mp3_v4), "genre"])
    assert result.exit_code == 0


def test_no_change_remove_missing_and_add_comment_duplicate(mp3_v4: Path) -> None:
    assert not set_tag(mp3_v4, "title", "Project Tone").changed
    assert remove_tag(mp3_v4, "artist").changed
    assert not add_tag(mp3_v4, "comment", "Fixture comment").changed


def test_comment_and_lyrics_remove_no_match(mp3_v4: Path) -> None:
    assert not remove_tag(mp3_v4, "comment", value="missing").changed
    assert not remove_tag(mp3_v4, "lyrics", value="missing").changed


def test_remove_last_comment_and_lyrics(mp3_v4: Path) -> None:
    assert remove_tag(mp3_v4, "comment").changed
    assert "COMM" not in ID3(mp3_v4)
    assert remove_tag(mp3_v4, "lyrics").changed
    assert "USLT" not in ID3(mp3_v4)


def test_symlink_validation(tmp_path: Path, mp3_v4: Path) -> None:
    link = tmp_path / "song-link.mp3"
    link.symlink_to(mp3_v4)
    with pytest.raises(PathValidationError):
        show_tags(link)


def test_backup_force_and_atomic_failure(tmp_path: Path, mp3_v4: Path) -> None:
    backup = create_backup(mp3_v4)
    assert backup.is_file()
    create_backup(mp3_v4, force=True)

    class BadTag:
        def save(self, filename: object, v2_version: int | None = None) -> object:
            raise OSError

    target = tmp_path / "failed.mp3"
    target.write_bytes(mp3_v4.read_bytes())
    with pytest.raises(SafeWriteError):
        atomic_replace(target, BadTag(), 4)
    assert target.read_bytes() == mp3_v4.read_bytes()
    result = runner.invoke(app, ["remove", str(mp3_v4), "genre"])
    assert result.exit_code == 0


def test_genre_storage_helper_branches(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    genre = resolve_field("genre")

    assert _genre_style(["Rock;Jazz"]) == (";", ["Rock", "Jazz"])
    assert _genre_style(["Rock/Jazz"]) == ("/", ["Rock", "Jazz"])
    assert _genre_style(["Rock", "Jazz"]) == (";", ["Rock", "Jazz"])

    _store_genres(tag, genre, "native", ["Rock", "Jazz"])
    assert tag["TCON"].text == ["Rock", "Jazz"]
    _store_genres(tag, genre, ";", ["Rock", "Jazz"])
    assert tag["TCON"].text == ["Rock;Jazz"]

    assert not _remove_genre(tag, genre, "Missing")
    assert _remove_genre(tag, genre, "Rock")
    assert tag["TCON"].text == ["Jazz"]


def test_genre_remove_empty_native_and_missing_frame(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    genre = resolve_field("genre")

    tag["TCON"] = TCON(encoding=3, text=["Native"])
    tag.save(mp3_v4)
    assert _remove_genre(tag, genre, "Native")
    assert "TCON" not in tag

    assert not _remove_genre(tag, genre, "Rock")

    tag["TCON"] = TCON(encoding=3, text=["Rock;Jazz"])
    assert not _remove_genre(tag, genre, "Missing")
    assert _remove_genre(tag, genre, "Jazz")
    assert tag["TCON"].text == ["Rock"]


def test_convert_genre_separator_direct_branches(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)

    assert convert_genre_separator(tag, ";", ";") is False
    tag["TCON"] = TCON(encoding=3, text=["Rock/Jazz"])
    assert convert_genre_separator(tag, "/", ";") is True
    assert tag["TCON"].text == ["Rock;Jazz"]

    del tag["TCON"]
    assert convert_genre_separator(tag, "/", ";") is False

    tag["TCON"] = TCON(encoding=3, text=["Rock", "Jazz"])
    assert convert_genre_separator(tag, "-", ";") is False
