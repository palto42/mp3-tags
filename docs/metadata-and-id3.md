# Metadata and ID3

## Field mappings

| Field | Frame | Cardinality |
| --- | --- | --- |
| title | TIT2 | single |
| artist | TPE1 | multiple |
| album | TALB | single |
| album_artist | TPE2 | multiple |
| track | TRCK | single |
| disc | TPOS | single |
| date/year | TDRC | single |
| genre | TCON | multiple |
| composer | TCOM | multiple |
| comment | COMM | multiple |
| lyrics | USLT | multiple |

Other frames are displayed in `show` but are not assigned a stable CLI alias.

## ID3v2.3 and ID3v2.4

Normal edits preserve the existing ID3 major version. Mutagen serializes text
frames according to that version. ID3v2.4 has native text-value list support;
ID3v2.3 has less consistent multi-value interoperability. As a compatibility
policy, the tool stores the list representation supplied by Mutagen and does
not invent semicolon-based encoding. Duplicate detection is case-insensitive.

Third-party player behavior remains outside the application's control.

## Preservation

Mutations identify one requested frame and preserve unrelated frames. Artwork,
comments, lyrics, custom text, unknown frames supported by Mutagen, and MP3
audio payload are not deliberately rewritten.
