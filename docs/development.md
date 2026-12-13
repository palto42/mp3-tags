# Development

## Setup

```bash
uv sync --locked --all-groups
```

The project requires Python 3.12 or newer.

## Quality gates

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv build
```

Tests enforce at least 90% line and branch coverage.

## Project layout

- `cli.py`: Typer commands and exit-code handling
- `operations.py`: show/set/add/remove use cases
- `id3_backend.py`: Mutagen-specific frame operations
- `safety.py`: backup and atomic replacement
- `discovery.py`: glob and directory discovery
- `output.py`: text and JSON serialization
