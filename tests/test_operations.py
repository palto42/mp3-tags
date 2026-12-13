from pathlib import Path

import pytest
from mutagen.id3 import ID3

from mp3_tags.exceptions import SafeWriteError, UsageError
from mp3_tags.operations import add_tag, convert_genres, remove_tag, set_tag, show_tags


def audio_payload(path: Path) -> bytes:
    data = path.read_bytes()
    sync = data.find(b"\xff\xfb")
    if sync >= 0:
        return data[sync:]
    sync = data.find(b"\xff\xf3")
    return data[sync:] if sync >= 0 else b""


def test_show_tags_and_real_fixture(mp3_v4: Path) -> None:
    info = show_tags(mp3_v4)
    assert info.id3_version == "2.4"
    frame_ids = {frame.frame_id for frame in info.frames}
    assert {"TIT2", "TPE1", "TALB", "TCON", "COMM:fixture:eng", "USLT:fixture:eng"} <= frame_ids
    assert any(frame_id.startswith("TXXX") for frame_id in frame_ids)


def test_set_preserves_unrelated_frames_and_audio(mp3_v4: Path) -> None:
    before = ID3(mp3_v4)
    artwork_before = before.getall("APIC")[0].data if before.getall("APIC") else b""
    custom_before = before.getall("TXXX")[0].text
    audio_before = audio_payload(mp3_v4)

    result = set_tag(mp3_v4, "title", "New title")

    assert result.changed
    after = ID3(mp3_v4)
    assert after["TIT2"].text == ["New title"]
    assert after.getall("TXXX")[0].text == custom_before
    assert after.getall("COMM")[0].text == ["Fixture comment"]
    assert after.getall("USLT")[0].text == "Fixture lyrics"
    if artwork_before:
        assert after.getall("APIC")[0].data == artwork_before
    assert audio_payload(mp3_v4) == audio_before


def test_add_duplicate_case_insensitive_and_allow_duplicate(mp3_v4: Path) -> None:
    unchanged = add_tag(mp3_v4, "genre", "electronic")
    assert not unchanged.changed

    changed = add_tag(mp3_v4, "genre", "Electronic", allow_duplicate=True)
    assert changed.changed
    assert ID3(mp3_v4)["TCON"].text == ["Electronic;Test;Electronic"]


def test_add_rejects_single_value(mp3_v4: Path) -> None:
    try:
        add_tag(mp3_v4, "title", "Another")
    except UsageError as exc:
        assert str(exc)
    else:
        raise AssertionError


def test_remove_selected_value_and_whole_frame(mp3_v4: Path) -> None:
    changed = remove_tag(mp3_v4, "genre", value="Electronic")
    assert changed.changed
    tag = ID3(mp3_v4)
    assert tag["TCON"].text == ["Test"]

    changed = remove_tag(mp3_v4, "genre")
    assert changed.changed
    assert "TCON" not in ID3(mp3_v4)


def test_dry_run_no_bytes_or_timestamp_change(mp3_v4: Path) -> None:
    before_bytes = mp3_v4.read_bytes()
    before_mtime = mp3_v4.stat().st_mtime_ns
    result = set_tag(mp3_v4, "title", "Dry run", dry_run=True)
    assert result.changed
    assert mp3_v4.read_bytes() == before_bytes
    assert mp3_v4.stat().st_mtime_ns == before_mtime
    assert not mp3_v4.with_name(mp3_v4.name + ".bak").exists()


def test_backup_and_force(mp3_v4: Path) -> None:
    set_tag(mp3_v4, "title", "Backed up", backup=True)
    backup = mp3_v4.with_name(mp3_v4.name + ".bak")
    assert backup.is_file()
    with pytest.raises(SafeWriteError):
        set_tag(mp3_v4, "title", "Again", backup=True)
    set_tag(mp3_v4, "title", "Again", backup=True, force=True)
    assert backup.is_file()


def test_v23_set_add_remove(mp3_v3: Path) -> None:
    set_tag(mp3_v3, "genre", "Rock")
    tag = ID3(mp3_v3)
    assert tag["TCON"].text
    add_tag(mp3_v3, "genre", "Electronic")
    tag = ID3(mp3_v3)
    assert any("Electronic" in str(value) for value in tag["TCON"].text)
    remove_tag(mp3_v3, "genre", value="Rock")
    tag = ID3(mp3_v3)
    assert "Rock" not in " ".join(tag["TCON"].text)


def test_remove_dry_run_backup_and_missing_frame(mp3_v4: Path) -> None:
    before = mp3_v4.read_bytes()
    assert remove_tag(mp3_v4, "genre", dry_run=True).changed
    assert mp3_v4.read_bytes() == before
    assert remove_tag(mp3_v4, "genre", backup=True).changed
    assert mp3_v4.with_name(mp3_v4.name + ".bak").is_file()
    assert not remove_tag(mp3_v4, "genre").changed


def test_nextcloud_semicolon_genres(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock;Electronic"])
    tag.save(mp3_v4)

    assert not add_tag(mp3_v4, "genre", "electronic").changed
    assert add_tag(mp3_v4, "genre", "Jazz").changed

    genres = ID3(mp3_v4)["TCON"].text
    assert genres == ["Rock;Electronic;Jazz"]

    assert remove_tag(mp3_v4, "genre", value="Electronic").changed
    assert ID3(mp3_v4)["TCON"].text == ["Rock;Jazz"]


def test_legacy_slash_genres_are_preserved(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock/Jazz"])
    tag.save(mp3_v4)

    assert add_tag(mp3_v4, "genre", "Electronic").changed
    assert ID3(mp3_v4)["TCON"].text == ["Rock/Jazz/Electronic"]

    assert remove_tag(mp3_v4, "genre", value="Jazz").changed
    assert ID3(mp3_v4)["TCON"].text == ["Rock/Electronic"]


def test_plain_genres_use_semicolon_when_added(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock"])
    tag.save(mp3_v4)

    assert add_tag(mp3_v4, "genre", "Electronic").changed
    assert ID3(mp3_v4)["TCON"].text == ["Rock;Electronic"]


def test_convert_genre_separator_defaults_to_semicolon(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock/Jazz"])
    tag.save(mp3_v4)

    result = convert_genres(mp3_v4, "/", ";")
    assert result.changed
    assert ID3(mp3_v4)["TCON"].text == ["Rock;Jazz"]


def test_convert_genre_separator_custom_target(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock;Jazz"])
    tag.save(mp3_v4)

    result = convert_genres(mp3_v4, ";", "|")
    assert result.changed
    assert ID3(mp3_v4)["TCON"].text == ["Rock|Jazz"]


def test_convert_genre_separator_dry_run_and_no_match(mp3_v4: Path) -> None:
    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock/Jazz"])
    tag.save(mp3_v4)
    before = mp3_v4.read_bytes()
    assert convert_genres(mp3_v4, "/", dry_run=True).changed
    assert mp3_v4.read_bytes() == before

    unchanged = convert_genres(mp3_v4, "-", ";")
    assert not unchanged.changed


def test_convert_genre_separator_validation_and_backup(mp3_v4: Path) -> None:
    from mp3_tags.exceptions import UsageError

    with pytest.raises(UsageError):
        convert_genres(mp3_v4, " ")
    with pytest.raises(UsageError):
        convert_genres(mp3_v4, "/", " ")

    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock/Jazz"])
    tag.save(mp3_v4)
    assert convert_genres(mp3_v4, "/", ";", backup=True).changed
