# CLI Reference

## Commands

Use the global version option to print the installed application version:

```bash
mp3-tags --version
mp3-tags -V
```

### `show`

```bash
mp3-tags show <mp3-file> [--output-format text|json] [--json]
```

`--output-format` has shortcut `-f`. `--json` remains available with shortcut
`-j` for compatibility.

### `set`

```bash
mp3-tags set <path-or-glob-or-directory>... <field> <value> [options]
```

Options: `--dry-run` (`-d`), `--backup` (`-b`), `--force` (`-f`),
`--recursive` (`-r`), and `--fail-fast` (`-F`).

### `add`

```bash
mp3-tags add <path-or-glob-or-directory>... <field> <value> [options]
```

Options include `--allow-duplicate` (`-a`), `--dry-run` (`-d`),
`--backup` (`-b`), `--force` (`-f`), `--recursive` (`-r`), and
`--fail-fast` (`-F`).

### `remove`

```bash
mp3-tags remove <path-or-glob-or-directory>... <field> [--value <value>] [options]
```

`--value` has shortcut `-v`. Other options are `--dry-run` (`-d`),
`--backup` (`-b`), `--force` (`-f`), `--recursive` (`-r`), and
`--fail-fast` (`-F`).

### `convert-genres`

```bash
mp3-tags convert-genres <path-or-glob-or-directory>... --from-separator <source> [--genre-separator <target>]
```

`--from-separator` (`-s`) is required. `--genre-separator` (`-g`) defaults
to `;`. The command also supports `--dry-run` (`-d`), `--backup` (`-b`),
`--force` (`-f`), `--recursive` (`-r`), and `--fail-fast` (`-F`).

### `list-fields`

```bash
mp3-tags list-fields
```

### `version`

```bash
mp3-tags version
```

The `version` subcommand remains available as an alternative.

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
