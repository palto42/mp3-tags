# Safety and Backups

## File validation

Write operations reject symlinks, directories, missing files, unreadable or
unwritable files, malformed MP3 content, and files Mutagen cannot read safely.

## Atomic replacement

The tool copies the original into a same-directory temporary file, saves only
the Mutagen ID3 object to that copy, validates the temporary MP3, and replaces
the original. If validation or replacement fails, the original remains available
except in the unlikely event that an OS-level replacement reports failure after
completion.

## Backups

`--backup` writes a byte-for-byte copy to `path.bak`. An existing backup is
never overwritten unless `--force` is supplied.

## Dry runs

Dry-run operations load and validate the file and calculate the result, but do
not write the file, change timestamps, or create or overwrite backups.

## Symlinks and discovery

File symlinks are rejected. Directory symlinks are not followed recursively.
Hidden files and hidden directories are skipped. Input paths are resolved and
deduplicated so an overlapping glob and directory do not modify a file twice.
