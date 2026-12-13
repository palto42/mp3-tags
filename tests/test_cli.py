from pathlib import Path

import pytest
from typer.exceptions import Exit
from typer.testing import CliRunner

from mp3_tags.cli import app

runner = CliRunner()


def test_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "show" in result.stdout
    assert "set" in result.stdout


def test_show_text_and_json(mp3_v4: Path) -> None:
    text = runner.invoke(app, ["show", str(mp3_v4)])
    assert text.exit_code == 0
    assert "TIT2" in text.stdout

    json_result = runner.invoke(app, ["show", str(mp3_v4), "--json"])
    assert json_result.exit_code == 0
    assert '"id3_version"' in json_result.stdout


def test_set_add_remove_and_dry_run(mp3_v4: Path) -> None:
    set_result = runner.invoke(app, ["set", str(mp3_v4), "title", "CLI title"])
    assert set_result.exit_code == 0
    assert "OK" in set_result.stdout

    add_result = runner.invoke(app, ["add", str(mp3_v4), "genre", "Ambient"])
    assert add_result.exit_code == 0

    remove_result = runner.invoke(app, ["remove", str(mp3_v4), "genre", "--value", "Ambient"])
    assert remove_result.exit_code == 0

    dry_result = runner.invoke(app, ["set", str(mp3_v4), "title", "Dry", "--dry-run"])
    assert dry_result.exit_code == 0


def test_list_fields_and_version() -> None:
    fields = runner.invoke(app, ["list-fields"])
    assert fields.exit_code == 0
    assert "title" in fields.stdout

    version = runner.invoke(app, ["version"])
    assert version.exit_code == 0
    assert version.stdout.strip()


@pytest.mark.parametrize("option", ["--version", "-V"])
def test_global_version_option(option: str) -> None:
    from importlib.metadata import version

    result = runner.invoke(app, [option])
    assert result.exit_code == 0
    assert result.stdout.strip() == version("mp3-tags")


def test_batch_directory_continues_after_bad_file(tmp_path: Path) -> None:
    good = tmp_path / "good.mp3"
    bad = tmp_path / "bad.mp3"
    good.write_bytes((Path(__file__).parent / "fixtures" / "project-tone.mp3").read_bytes())
    bad.write_bytes(b"not mp3")
    result = runner.invoke(app, ["set", str(tmp_path), "title", "Batch"])
    assert result.exit_code == 1
    assert "good.mp3" in result.stdout
    assert "bad.mp3" in result.stderr


def test_fail_fast_returns_file_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"not mp3")
    result = runner.invoke(app, ["set", str(bad), "title", "No", "--fail-fast"])
    assert result.exit_code == 5


def test_show_missing_and_set_unsupported(tmp_path: Path) -> None:
    missing = runner.invoke(app, ["show", str(tmp_path / "missing.mp3")])
    assert missing.exit_code == 4

    good = tmp_path / "good.mp3"
    good.write_bytes((Path(__file__).parent / "fixtures" / "project-tone.mp3").read_bytes())
    unsupported = runner.invoke(app, ["set", str(good), "not-a-field", "value"])
    assert unsupported.exit_code == 1


def test_failfast_exit_codes_for_usage_media_and_backup(mp3_v4: Path) -> None:
    usage = runner.invoke(app, ["add", str(mp3_v4), "title", "Second", "--fail-fast"])
    assert usage.exit_code == 2

    unsupported = runner.invoke(app, ["set", str(mp3_v4), "unknown", "value", "--fail-fast"])
    assert unsupported.exit_code == 3

    set_result = runner.invoke(app, ["set", str(mp3_v4), "title", "Backed", "--backup", "--fail-fast"])
    assert set_result.exit_code == 0
    backup_again = runner.invoke(
        app,
        ["set", str(mp3_v4), "title", "Again", "--backup", "--fail-fast"],
    )
    assert backup_again.exit_code == 6


def test_bad_argument_counts() -> None:
    assert runner.invoke(app, ["set"]).exit_code == 2
    assert runner.invoke(app, ["add"]).exit_code == 2
    assert runner.invoke(app, ["remove"]).exit_code == 2


def test_direct_mutation_missing_values(mp3_v4: Path) -> None:
    from mp3_tags.cli import _run_mutation

    for operation in ("set", "add"):
        with pytest.raises(Exit):
            _run_mutation(operation, (str(mp3_v4),), "title", None, fail_fast=True)


def test_package_main_entry() -> None:
    import mp3_tags

    with pytest.raises(SystemExit):
        mp3_tags.main()


def test_convert_genres_cli_defaults_and_custom_target(mp3_v4: Path) -> None:
    from mutagen.id3 import ID3

    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock/Jazz"])
    tag.save(mp3_v4)

    default_result = runner.invoke(
        app,
        ["convert-genres", str(mp3_v4), "--from-separator", "/"],
    )
    assert default_result.exit_code == 0
    assert ID3(mp3_v4)["TCON"].text == ["Rock;Jazz"]

    custom_result = runner.invoke(
        app,
        [
            "convert-genres",
            str(mp3_v4),
            "--from-separator",
            ";",
            "--genre-separator",
            "|",
        ],
    )
    assert custom_result.exit_code == 0
    assert ID3(mp3_v4)["TCON"].text == ["Rock|Jazz"]


def test_convert_genres_cli_requires_source_separator(mp3_v4: Path) -> None:
    result = runner.invoke(app, ["convert-genres", str(mp3_v4)])
    assert result.exit_code != 0


def test_convert_genres_cli_dry_run_and_fail_fast(tmp_path: Path) -> None:
    good = tmp_path / "good.mp3"
    bad = tmp_path / "bad.mp3"
    good.write_bytes((Path(__file__).parent / "fixtures" / "project-tone.mp3").read_bytes())
    bad.write_bytes(b"not mp3")

    dry = runner.invoke(
        app,
        ["convert-genres", str(good), "--from-separator", "/", "--dry-run"],
    )
    assert dry.exit_code == 0

    batch = runner.invoke(
        app,
        ["convert-genres", str(tmp_path), "--from-separator", "/", "--fail-fast"],
    )
    assert batch.exit_code in (1, 4, 5)


def test_short_option_aliases(mp3_v4: Path) -> None:
    from mutagen.id3 import ID3

    json_format = runner.invoke(app, ["show", str(mp3_v4), "-f", "json"])
    assert json_format.exit_code == 0
    assert '"id3_version"' in json_format.stdout

    json_compat = runner.invoke(app, ["show", str(mp3_v4), "-j"])
    assert json_compat.exit_code == 0
    assert '"id3_version"' in json_compat.stdout

    dry_run = runner.invoke(app, ["set", str(mp3_v4), "title", "Dry", "-d"])
    assert dry_run.exit_code == 0

    backup = runner.invoke(app, ["set", str(mp3_v4), "title", "Backup", "-b"])
    assert backup.exit_code == 0
    forced_backup = runner.invoke(app, ["set", str(mp3_v4), "title", "Force", "-b", "-f"])
    assert forced_backup.exit_code == 0

    add_duplicate = runner.invoke(
        app,
        ["add", str(mp3_v4), "genre", "Electronic", "-a"],
    )
    assert add_duplicate.exit_code == 0
    remove_value = runner.invoke(
        app,
        ["remove", str(mp3_v4), "genre", "-v", "Electronic"],
    )
    assert remove_value.exit_code == 0
    assert "TCON" in ID3(mp3_v4)

    tag = ID3(mp3_v4)
    tag["TCON"] = type(tag["TCON"])(encoding=3, text=["Rock/Jazz"])
    tag.save(mp3_v4)
    converted = runner.invoke(
        app,
        ["convert-genres", str(mp3_v4), "-s", "/", "-g", "|"],
    )
    assert converted.exit_code == 0
    assert ID3(mp3_v4)["TCON"].text == ["Rock|Jazz"]


def test_fail_fast_shortcut(tmp_path: Path) -> None:
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"not mp3")
    result = runner.invoke(app, ["set", str(bad), "title", "Bad", "-F"])
    assert result.exit_code == 5
