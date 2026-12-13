# User Guide

## Inspect tags

```bash
mp3-tags show song.mp3
mp3-tags show song.mp3 --json
```

## Set a field

```bash
mp3-tags set song.mp3 title "New title"
mp3-tags set song.mp3 artist "New artist"
```

Set replaces the selected field. It does not rewrite unrelated frames.

## Add a value

```bash
mp3-tags add song.mp3 genre "Electronic"
```

Duplicates are detected case-insensitively. Use `--allow-duplicate` to permit
an intentional duplicate. Adding to a single-value field such as `title`
returns an error.

For Nextcloud-compatible genre tags, multiple genres are stored with
semicolons, for example `Rock;Electronic`. Existing legacy slash-separated
genres remain slash-separated during add/remove operations.

## Convert genre separators

```bash
mp3-tags convert-genres song.mp3 --from-separator "/"
mp3-tags convert-genres "./music/*.mp3" --from-separator "/" --genre-separator ";"
mp3-tags convert-genres ./music --recursive --from-separator "/" --genre-separator "|"
```

The target separator defaults to `;` when `--genre-separator` is omitted.

## Remove a field or value

```bash
mp3-tags remove song.mp3 genre
mp3-tags remove song.mp3 genre --value "Electronic"
```

## Preview and backup

```bash
mp3-tags set song.mp3 genre "Electronic" --dry-run
mp3-tags set song.mp3 genre "Electronic" --backup
mp3-tags set song.mp3 genre "Electronic" --backup --force
```

Dry runs leave file bytes, timestamps, and backups unchanged.

## Batch operations

```bash
mp3-tags set "./music/*.mp3" genre "Electronic"
mp3-tags set ./music --recursive genre "Electronic"
```

Each file is reported separately. Processing continues after a file failure
unless `--fail-fast` is supplied. Hidden files and hidden directories are
skipped, directory symlinks are not followed, and repeated paths are
deduplicated.
