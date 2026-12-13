# Testing

Run the complete suite with:

```bash
uv run pytest
```

The suite uses both synthetic temporary tags and a project-generated real MP3
fixture in `tests/fixtures/project-tone.mp3`. The fixture license and source
are documented beside the binary.

Mutation tests reload the file and compare unrelated frames, custom text,
artwork data, and MP3 audio payload bytes. Safety tests cover missing,
malformed, read-only, and symlink inputs. CLI tests cover text/JSON output,
batch continuation, dry runs, and exit codes.
