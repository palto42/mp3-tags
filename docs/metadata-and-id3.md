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

## Nextcloud Music genre compatibility

For `TCON`, semicolon is the preferred delimiter when adding genres:
`Rock;Electronic`. Existing slash-separated values such as `Rock/Jazz` are
treated as legacy values and remain slash-separated when modified. The
application does not automatically convert slash-separated values to
semicolons.

Use `convert-genres --from-separator <source>` for an explicit conversion.
The target is `--genre-separator` and defaults to `;`. Only the TCON genre
frame is modified, and unrelated metadata is preserved.

Duplicate detection is case-insensitive and delimiters are not inferred from
commas or spaces. Setting a genre remains an exact frame value operation.

## Preservation

Mutations identify one requested frame and preserve unrelated frames. Artwork,
comments, lyrics, custom text, unknown frames supported by Mutagen, and MP3
audio payload are not deliberately rewritten.
