import pytest

from mp3_tags.fields import SUPPORTED_FIELDS, resolve_field


@pytest.mark.parametrize(
    ("name", "frame_id"),
    [
        ("title", "TIT2"),
        ("artist", "TPE1"),
        ("album_artist", "TPE2"),
        ("album-artist", "TPE2"),
        ("genre", "TCON"),
        ("comment", "COMM"),
        ("lyrics", "USLT"),
    ],
)
def test_field_aliases(name: str, frame_id: str) -> None:
    assert resolve_field(name).frame_id == frame_id


def test_supported_field_count() -> None:
    assert "title" in SUPPORTED_FIELDS
    assert SUPPORTED_FIELDS["title"].cardinality == "single"
    assert SUPPORTED_FIELDS["genre"].cardinality == "multi"
