# CLI Reference

## Commands

### `show`

```bash
mp3-tags show <mp3-file> [--json]
```

### `set`

```bash
mp3-tags set <path-or-glob-or-directory>... <field> <value> [options]
```

Options: `--dry-run`, `--backup`, `--force`, `--recursive`, `--fail-fast`.

### `add`

```bash
mp3-tags add <path-or-glob-or-directory>... <field> <value> [options]
```

Options include `--allow-duplicate`, `--dry-run`, `--backup`, `--force`,
`--recursive`, and `--fail-fast`.

### `remove`

```bash
mp3-tags remove <path-or-glob-or-directory>... <field> [--value <value>] [options]
```

### `convert-genres`

```bash
mp3-tags convert-genres <path-or-glob-or-directory>... --from-separator <source> [--genre-separator <target>]
```

`--from-separator` is required. `--genre-separator` defaults to `;`.
The command also supports `--dry-run`, `--backup`, `--force`, `--recursive`,
and `--fail-fast`.

### `list-fields`

```bash
mp3-tags list-fields
```

### `version`

```bash
mp3-tags version
```

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | All requested operations succeeded |
| 1 | One or more files failed in a batch |
| 2 | Invalid CLI usage or arguments |
| 3 | Unsupported field or operation |
| 4 | File access or filesystem error |
| 5 | Invalid or unsupported MP3/tag data |
| 6 | Backup or safe-write failure |
