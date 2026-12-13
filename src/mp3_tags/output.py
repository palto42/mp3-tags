import json
from dataclasses import asdict

from .models import TagInfo


def format_tag_info_text(info: TagInfo) -> str:
    lines = [f"{info.path}", f"ID3v{info.id3_version}"]
    for frame in info.frames:
        if frame.artwork:
            for artwork in frame.artwork:
                lines.append(
                    f"{frame.frame_id}: artwork mime={artwork.mime} "
                    f"description={artwork.description!r} bytes={artwork.byte_length}"
                )
        elif frame.values:
            lines.append(f"{frame.frame_id}: {' | '.join(frame.values)}")
        else:
            lines.append(frame.frame_id)
    return "\n".join(lines)


def format_tag_info_json(info: TagInfo) -> str:
    return json.dumps(asdict(info), ensure_ascii=False, indent=2)
