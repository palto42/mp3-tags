# MP3 Tag Manager

![python version](https://img.shields.io/badge/python-3.12+-blue.svg)
<!-- [![PyPI](https://img.shields.io/pypi/v/mp3-tags)](https://pypi.org/project/mp3-tags) -->
[![Build status](https://img.shields.io/github/actions/workflow/status/palto42/mp3-tags/main.yml?branch=main)](https://github.com/palto42/mp3-tags/actions/workflows/main.yml?query=branch%3Amain)
<!-- [![codecov](https://codecov.io/gh/palto42/mp3-tags/graph/badge.svg?token=I0TFAE5539)](https://codecov.io/gh/palto42/mp3-tags) -->
[![Commit activity](https://img.shields.io/github/commit-activity/m/palto42/mp3-tags)](https://img.shields.io/github/commit-activity/m/palto42/mp3-tags)
[![License](https://img.shields.io/github/license/palto42/mp3-tags)](https://img.shields.io/github/license/palto42/mp3-tags)

`mp3-tags` safely inspects and modifies ID3 metadata in MP3 files. It uses
Mutagen and changes only the requested frame where possible.

## Install

```bash
uv sync --locked --all-groups
uv run mp3-tags --help
```

## Quick start

```bash
uv run mp3-tags show song.mp3
uv run mp3-tags show song.mp3 --json
uv run mp3-tags set song.mp3 title "New title"
uv run mp3-tags add song.mp3 genre "Electronic"
uv run mp3-tags remove song.mp3 genre --value "Electronic"
uv run mp3-tags convert-genres song.mp3 --from-separator "/"
uv run mp3-tags set song.mp3 genre "Electronic" --dry-run --backup
uv run mp3-tags set ./music --recursive genre "Electronic"
```

Supported fields: `title`, `artist`, `album`, `album_artist`, `track`, `disc`,
`date`/`year`, `genre`, `composer`, `comment`, and `lyrics`.

## Safety

- Ordinary edits preserve the existing ID3v2.3 or ID3v2.4 version.
- Set, add, and remove operate on specific frames and preserve unrelated
  frames, artwork, comments, and lyrics.
- `--dry-run` does not modify the file or create a backup.
- `--backup` creates `song.mp3.bak`; existing backups require `--force`.
- Symlink inputs and recursive directory symlinks are rejected or not followed.
- Hidden files and hidden directories are skipped during discovery.

## Development

```bash
uv sync --locked --all-groups
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv build
```
