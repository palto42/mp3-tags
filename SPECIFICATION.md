# AI Development Specification: MP3 Tag Manager

- **Document type:** Software development specification
- **Project type:** Python command-line application
- **Status:** Initial implementation specification

## 1. Project overview

Build a reliable, cross-platform Python CLI tool for inspecting and
modifying ID3 metadata in MP3 files.

The tool must support safe metadata operations such as:

- Setting a tag to a specific value.
- Adding a value to a multi-value tag where the ID3 format and target
  field support it.
- Removing a tag or selected value.
- Displaying existing tags.
- Processing one file or multiple files.
- Previewing planned changes without writing to disk.

The primary requirement is **preservation**: an operation must modify
only the requested metadata frame(s). All unrelated ID3 frames and MP3
audio data must remain unchanged, except where an explicitly requested
format conversion requires otherwise.

Use **Mutagen** as the metadata library. Do not use shelling out to
`eyeD3`, `ffmpeg`, or other tag editors for core operations.

## 2. Goals and non-goals

### 2.1 Goals

1. Provide a predictable, scriptable CLI.
2. Preserve unrelated ID3 metadata during edits.
3. Support ID3v2.3 and ID3v2.4.
4. Handle missing tags and malformed files safely.
5. Offer dry-run and backup options.
6. Provide clear errors and meaningful exit codes.
7. Maintain at least **90% automated test coverage**.
8. Enforce linting with Ruff and static type checking with `ty`.
9. Manage dependencies and project tasks with `uv`.
10. Maintain user and developer documentation in Markdown.

### 2.2 Non-goals for the initial release

- Editing audio streams or transcoding audio.
- Editing formats other than MP3.
- Downloading metadata from online databases.
- Automatically guessing genres or other tag values.
- Providing a graphical user interface.
- Guaranteeing that every third-party player interprets multi-value
  tags identically.

## 3. Technical stack

  Area Requirement

  -------------------------------- --------------------------------------------

  Language Python 3.11+
  Package/environment management `uv`
  Metadata library Mutagen
  CLI framework                    Typer
  CLI output Rich (optional but recommended)
  Linting and formatting Ruff
  Type checking                    ty
  Testing pytest
  Coverage pytest-cov
  Documentation                    Markdown
  Build backend                    Hatchling or uv-compatible PEP 517 backend

Pin or constrain dependencies in `pyproject.toml`. Commit `uv.lock` to
provide reproducible development and CI environments.

## 4. Functional requirements

### FR-01: Inspect tags

The CLI must display available ID3 frames and their values.

Example:

``` bash
mp3tag show song.mp3
mp3tag show song.mp3 --json
```

The output should include, where present:

- Title (`TIT2`)
- Artist (`TPE1`)
- Album (`TALB`)
- Album artist (`TPE2`)
- Track number (`TRCK`)
- Disc number (`TPOS`)
- Date/year (`TDRC`, and legacy date frames where present)
- Genre (`TCON`)
- Composer (`TCOM`)
- Comment (`COMM`)
- Lyrics (`USLT`)
- Embedded artwork (`APIC`, with MIME type and description; do not
  dump binary data)
- Other frames not in the common list

The JSON output must be machine-readable and must not include raw binary
artwork data. Represent binary data with safe metadata such as byte
length, MIME type, and description.

### FR-02: Set a tag

Set a tag to an exact value, replacing the existing value(s) for the
selected frame.

Examples:

``` bash
mp3tag set song.mp3 title "New title"
mp3tag set song.mp3 artist "New artist"
mp3tag set song.mp3 genre "Electronic"
```

The command must change only the requested frame. If the frame does not
exist, create it using the correct Mutagen frame class.

### FR-03: Add a tag value

Add a value without discarding existing values, where the target frame
supports multiple values.

Example:

``` bash
mp3tag add song.mp3 genre "Electronic"
```

Requirements:

- Preserve all existing values.
- Do not add duplicate values by default.
- Compare values case-insensitively for duplicate detection, while
  preserving the original spelling of retained values.
- Provide an explicit `--allow-duplicate` option if duplicate values
  are intentionally required.
- Do not silently pretend that a single-value field supports multiple
  values.

For ID3v2.4, use the frame's supported text-value representation where
applicable. ID3v2.3 has less consistent interoperability for multiple
text values. The application must document this limitation and provide
an explicit compatibility policy.

For fields that are inherently single-valued (for example, title), `add`
must fail with a clear error unless the user explicitly selects a
documented append mode. Do not concatenate values silently.

#### Nextcloud Music genre compatibility

- Use semicolon (`;`) as the preferred delimiter for
  multiple genres stored in a single TCON text value.
- Preserve existing genre values when adding another genre.
- Avoid duplicate genres (case-insensitive comparison).
- Do not use commas or spaces as genre delimiters.
- Support slash (`/`) as an optional legacy delimiter.
- Do not automatically convert existing slash-separated values.
- Preserve the original genre representation unless explicitly modified.
- Provide an explicit genre-separator conversion operation:
  `mp3tag convert-genres <paths> --from-separator <source> [--genre-separator <target>]`.
- `--from-separator` specifies the source separator and is required.
- `--genre-separator` specifies the target separator and defaults to `;`.
- Conversion must replace only the TCON genre delimiter and preserve
  unrelated metadata.
- Use exact string matching for separators; do not infer comma or space
  delimiters. Whitespace-only source or target separators are invalid.
- Conversion must preserve existing genre spelling and, unless explicitly
  replacing duplicates, preserve duplicate values.
- The operation must support dry-run, backup, recursive discovery,
  fail-fast, and existing batch result reporting.
- Verify behavior with Nextcloud Music integration tests.

### FR-04: Remove a tag

Support removing a whole frame and, for multi-value frames, removing a
selected value.

Examples:

``` bash
mp3tag remove song.mp3 genre
mp3tag remove song.mp3 genre --value "Electronic"
```

Removing a value must leave other values intact. If no values remain,
remove the frame.

### FR-05: Dry run

All write operations must support:

``` bash
--dry-run
```

A dry run must report the intended change without modifying the MP3
file, its timestamps, or its backup state.

### FR-06: Backup

Before modifying a file, optionally create a byte-for-byte backup.

Example:

``` bash
mp3tag set song.mp3 genre "Electronic" --backup
```

Use a deterministic backup naming convention, such as `song.mp3.bak`.
Never overwrite an existing backup unless the user explicitly requests
it with a documented force option.

### FR-07: Batch operations

Support multiple files and directory traversal.

Examples:

``` bash
mp3tag set "./music/*.mp3" genre "Electronic"
mp3tag set ./music --recursive genre "Electronic"
```

Requirements:

- Make recursive traversal explicit.
- Do not follow directory symlinks by default.
- Report success and failure per file.
- Continue processing other files after an individual file fails,
  unless `--fail-fast` is specified.
- Avoid modifying the same file more than once when input patterns
  overlap.
- Define and document behavior for hidden files.

### FR-08: ID3 version handling

Support ID3v2.3 and ID3v2.4.

- Preserve the existing ID3 version by default.
- Do not convert a file's ID3 version as a side effect of a normal tag
  edit.
- Provide an explicit conversion command or option if conversion is
  implemented.
- Document interoperability trade-offs, especially for multi-value
  text frames.
- Preserve unknown frames where Mutagen supports them.

### FR-09: Validation

Validate input before writing:

- File exists and is a regular file.
- File is readable and writable for write operations.
- File is a valid MP3 with readable metadata or can safely receive an
  ID3 tag.
- Tag name maps to a supported frame.
- Value satisfies the field's expected type and constraints.
- Requested operation is valid for the frame's cardinality.

Do not overwrite or truncate a file when validation fails.

## 5. Data preservation and write-safety requirements

These requirements are critical.

1. Load the existing ID3 tag using Mutagen.
2. Modify only the selected frame(s).
3. Preserve all unrelated frames, including unknown or custom frames
   when supported by Mutagen.
4. Preserve attached artwork, comments, lyrics, track/disc numbers, and
   other metadata.
5. Do not re-encode or rewrite the MP3 audio stream.
6. Preserve the existing ID3 version unless conversion is explicitly
   requested.
7. Do not remove all tags and rebuild them as a shortcut.
8. Do not use a generic operation that replaces the entire tag
   dictionary.
9. Write changes atomically where practical: write to a temporary file
   in the same directory, validate the result, then replace the
   original. If Mutagen's save path cannot meet the desired atomicity
   guarantees, document the actual guarantees and implement a safe
   backup/restore strategy.
10. Preserve filesystem permissions where practical when replacing
    files.
11. Avoid following symlinks unexpectedly. Define whether symlink inputs
    are rejected or resolved, and test that behavior.
12. On failure, leave the original file recoverable and report the
    failure clearly.

**Important format caveat:** ID3 frames do not all have the same value
model. A genre frame (`TCON`) may contain multiple values, while many
other text frames are logically single-valued. Do not treat
semicolon-separated text as a universally interoperable multi-value
encoding. Implement frame-aware behavior and document the ID3v2.3/2.4
differences.

## 6. CLI design

Use Typer. The proposed command structure is:

``` text
mp3tag
├── show <path>
├── set <path> <field> <value>
├── add <path> <field> <value>
├── remove <path> <field>
├── convert-genres <paths> --from-separator <source> [--genre-separator <target>]
├── list-fields
└── version
```

Suggested options:

``` text
--dry-run
--backup
--force
--recursive
--allow-duplicate
--fail-fast
--output-format [text|json]
--id3-version [preserve|2.3|2.4]
--from-separator <source>
--genre-separator <target> (default: ;)
```

Do not implement an option unless its behavior is clearly defined and
tested. In particular, `--id3-version` must not silently convert
versions during ordinary edits.

Frequently used options must have one-character shortcuts derived from the
long-option words: `--output-format/-f`, `--dry-run/-d`, `--backup/-b`,
`--force/-f`, `--recursive/-r`, `--fail-fast/-F`,
`--allow-duplicate/-a`, `--value/-v`, `--from-separator/-s`, and
`--genre-separator/-g`. `show` may retain `--json/-j` as a compatibility
shortcut. Shortcuts need only be unique within their command.

Mandatory options:

```text
--help, -h
--version, -V
```

### Exit codes

```text
Code Meaning
```

  ------ ----------------------------------------

```text
   0 All requested operations succeeded
   1 One or more files failed in a batch
   2 Invalid CLI usage or invalid arguments
   3 Unsupported field or operation
   4 File access or filesystem error
   5 Invalid or unsupported MP3/tag data
   6 Backup or safe-write failure
```

Document the exit codes and ensure they are consistent across commands.

## 7. Architecture and project layout

Use a small layered architecture. Keep CLI parsing separate from
metadata operations so the core logic can be tested without invoking the
command line.

``` text
mp3-tag-manager/
├── pyproject.toml
├── uv.lock
├── README.md
├── LICENSE
├── CHANGELOG.md
├── CONTRIBUTING.md
├── .gitignore
├── .python-version
├── src/
│   └── mp3tag/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── models.py
│       ├── exceptions.py
│       ├── fields.py
│       ├── discovery.py
│       ├── operations.py
│       ├── id3_backend.py
│       ├── safety.py
│       └── output.py
├── tests/
│   ├── conftest.py
│   ├── fixtures/
│   ├── test_cli.py
│   ├── test_show.py
│   ├── test_set.py
│   ├── test_add.py
│   ├── test_remove.py
│   ├── test_preservation.py
│   ├── test_batch.py
│   ├── test_safety.py
│   └── test_errors.py
└── docs/
    ├── user-guide.md
    ├── cli-reference.md
    ├── metadata-and-id3.md
    ├── safety-and-backups.md
    ├── development.md
    └── testing.md
```

### Module responsibilities

- `cli.py`: Typer commands, arguments, options, and user-facing error
  handling.
- `models.py`: Typed internal models for operations and inspection
  results.
- `exceptions.py`: Application-specific exception hierarchy.
- `fields.py`: Field aliases, Mutagen frame mappings, and cardinality
  rules.
- `discovery.py`: File and directory discovery, glob expansion, and
  deduplication.
- `operations.py`: High-level show, set, add, and remove use cases.
- `id3_backend.py`: Mutagen-specific loading, frame manipulation, and
  saving.
- `safety.py`: Backup creation, atomic-write helpers, and recovery
  behavior.
- `output.py`: Human-readable and JSON serialization.

Keep Mutagen-specific types inside the backend where practical. The rest
of the application should depend on small typed interfaces rather than
manipulating Mutagen frames directly.

## 8. Code quality and project tooling

### 8.1 uv

Use `uv` for environment management, dependency installation, locking,
running commands, and building.

Typical developer commands:

``` bash
uv sync --all-groups
uv run mp3tag --help
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run ty check
```

Use `uv add` for runtime dependencies and `uv add --dev` or dependency
groups for development dependencies. Commit the lockfile.

### 8.2 Ruff

Configure Ruff in `pyproject.toml` for linting and formatting.

Minimum expectations:

- Enable a broad, sensible rule set, including `E`, `F`, `I`, `B`, and
  `UP`.
- Set the target Python version to match the supported minimum.
- Use Ruff formatting consistently.
- Avoid blanket `noqa` comments.
- Any suppression must be narrow and justified.

### 8.3 ty

Use `ty` for static type checking.

Requirements:

- Type-annotate public functions and methods.
- Avoid untyped public APIs.
- Avoid `Any` unless justified and isolated at external-library
  boundaries.
- Use `pathlib.Path` for filesystem paths.
- Use explicit return types.
- Use typed exceptions and data models.
- Resolve all actionable `ty` diagnostics before merging.

### 8.4 Suggested `pyproject.toml` configuration

The AI implementation agent should verify the current configuration
syntax against the installed versions of Ruff and ty rather than assume
options remain unchanged.

``` toml
[project]
name = "mp3-tag-manager"
version = "0.1.0"
description = "A safe command-line tool for inspecting and modifying MP3 ID3 tags"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "mutagen>=1.47",
    "typer>=0.12",
    "rich>=13.7",
]

[project.scripts]
mp3tag = "mp3tag.cli:app"

[dependency-groups]
dev = [
    "pytest>=8",
    "pytest-cov>=5",
    "ruff>=0.6",
    "ty",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/mp3tag"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = [
    "--strict-markers",
    "--strict-config",
    "--cov=mp3tag",
    "--cov-branch",
    "--cov-report=term-missing",
    "--cov-report=xml",
    "--cov-fail-under=90",
]

[tool.coverage.run]
branch = true
source = ["mp3tag"]
omit = ["*/__main__.py"]

[tool.coverage.report]
show_missing = true
skip_covered = false
fail_under = 90

[tool.ruff]
target-version = "py311"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP"]
```

Treat this as a starting configuration, not a substitute for checking
tool compatibility. Add or adjust ty configuration only after validating
it against the selected ty release.

## 9. Testing requirements

Use pytest. The project must achieve **at least 90% line coverage and
branch coverage** for application code. Coverage is a release gate, not
an aspirational target.

### 9.1 Unit tests

Test at least:

- Field alias to frame mapping.
- Frame construction for each supported field.
- Single-value and multi-value behavior.
- Case-insensitive duplicate detection.
- Empty and whitespace-only values.
- Unicode values.
- Unsupported field handling.
- Missing ID3 tags.
- Missing frames.
- Existing ID3v2.3 tags.
- Existing ID3v2.4 tags.

### 9.2 Preservation tests

Create synthetic MP3 fixtures or minimal valid test files with a
representative set of ID3 frames.

For each mutation operation:

1. Capture all pre-existing unrelated frames.
2. Perform the operation.
3. Reload the file.
4. Assert the requested frame changed as expected.
5. Assert unrelated frames remain equivalent.
6. Assert artwork binary data remains byte-identical.
7. Assert audio payload bytes remain unchanged.

Include tests with:

- APIC artwork.
- COMM comments.
- USLT lyrics.
- TXXX custom text frames.
- Unknown or uncommon supported frames.
- Multiple artists or other multi-value text frames where relevant.
- Existing genre values.

Do not rely only on checking that a file can be reopened. Assert
preservation explicitly.

### 9.3 CLI tests

Use Typer's test runner or Click's `CliRunner` integration to test:

- Help output.
- Every command.
- Valid and invalid arguments.
- JSON output.
- Exit codes.
- Dry-run behavior.
- Backup behavior.
- Batch continuation and fail-fast behavior.

### 9.4 Safety and failure tests

Test:

- Read-only files.
- Missing files.
- Directories passed as files.
- Invalid MP3 content.
- Corrupt ID3 data.
- Insufficient disk space where practical through mocked filesystem
  failures.
- Backup already exists.
- Failure during save.
- Failure during validation after temporary write.
- Interrupted or failed atomic replacement.
- Symlink handling.
- No changes to original files on dry run or pre-write validation
  failure.

### 9.5 Coverage policy

- Enforce `--cov-fail-under=90` in local and CI test commands.
- Measure branch coverage as well as line coverage.
- Exclude only genuinely untestable code, with a documented reason.
- Do not lower the threshold to make a build pass.
- Do not write tests solely to execute lines; assert meaningful
  behavior.
- Report coverage in CI.

## 10. CI and release quality gates

Use a CI workflow such as GitHub Actions.

For every pull request and main-branch push:

1. Check out the repository.
2. Install the supported Python version.
3. Install uv.
4. Run `uv sync --locked --all-groups`.
5. Run `uv run ruff check .`.
6. Run `uv run ruff format --check .`.
7. Run `uv run ty check`.
8. Run `uv run pytest`.
9. Build the package.
10. Verify the CLI can be invoked from the built or installed package.

A change must not merge if linting, formatting, type checking, tests, or
coverage gates fail.

Test on Linux, macOS, and Windows if cross-platform support is claimed.
At minimum, CI must test Linux and one additional operating system
before a stable release.

## 11. Documentation requirements

All project documentation must be Markdown.

### README.md

Include:

- Project purpose and feature summary.
- Supported Python versions and operating systems.
- Installation using uv.
- Quick-start examples.
- CLI command overview.
- Safety and preservation guarantees.
- ID3v2.3 versus ID3v2.4 limitations.
- Development and test commands.
- License.

### docs/user-guide.md

Explain common workflows with copyable commands:

- Inspect tags.
- Set a field.
- Add a genre.
- Remove a value.
- Process a directory.
- Preview changes.
- Create backups.
- Interpret errors.

### docs/cli-reference.md

Document every command, positional argument, option, exit code, and
example.

### docs/metadata-and-id3.md

Explain:

- ID3 frames and common field mappings.
- Single-value versus multi-value frames.
- ID3v2.3 and ID3v2.4 differences.
- Genre representation and player interoperability.
- Unknown/custom frame preservation behavior.

### docs/safety-and-backups.md

Document write behavior, backups, dry-run guarantees, atomicity
limitations, symlink policy, and recovery instructions.

### docs/development.md

Document setup, dependency management, project layout, Ruff, ty, tests,
and build commands.

### docs/testing.md

Document fixture strategy, preservation assertions, coverage
measurement, and how to run focused or full test suites.

Update documentation whenever CLI behavior, safety guarantees, supported
fields, or compatibility behavior changes.

## 12. Security and robustness

- Treat filenames and tag values as untrusted input.
- Never execute tag contents as code or shell commands.
- Avoid shell invocation for file processing.
- Do not follow symlinks recursively by default.
- Avoid logging private or unnecessary metadata values.
- Handle malformed files without crashing the entire batch.
- Do not silently discard unknown metadata.
- Avoid temporary files with predictable insecure permissions.
- Ensure temporary files are created in the target directory when
  atomic replacement is used.
- Do not claim stronger crash-safety guarantees than the
  implementation provides.

## 13. Implementation plan

Implement in small, testable milestones.

### Milestone 1: Project foundation

- Initialize project with uv.
- Add Mutagen, Typer, pytest, pytest-cov, Ruff, and ty.
- Configure package layout and CLI entry point.
- Add CI quality gates.
- Add initial Markdown documentation.

**Acceptance:** Clean environment can be created with
`uv sync --locked --all-groups`; CLI help works; lint, type check, and
tests run.

### Milestone 2: Read-only inspection

- Implement file validation.
- Implement tag inspection.
- Implement text and JSON output.
- Add tests for common and uncommon frames.

**Acceptance:** Existing metadata can be inspected without modifying the
source file.

### Milestone 3: Safe mutation

- Implement frame-aware set, add, and remove operations.
- Preserve ID3 version by default.
- Implement duplicate handling.
- Add dry-run and backup behavior.
- Add preservation and failure tests.

**Acceptance:** Mutations change only requested frames; unrelated
metadata and audio payload are preserved by tests.

### Milestone 4: Batch processing

- Implement glob and directory discovery.
- Add recursive processing and symlink policy.
- Add per-file result reporting and fail-fast option.

**Acceptance:** Batch processing handles mixed valid and invalid files
predictably.

### Milestone 5: Hardening and release

- Review error handling and safe-write behavior.
- Reach at least 90% line and branch coverage.
- Resolve Ruff and ty diagnostics.
- Complete documentation.
- Test supported operating systems.
- Build and install the package in a clean environment.

**Acceptance:** All release quality gates pass.

## 14. Definition of done

The project is complete only when all of the following are true:

- [ ] CLI supports `show`, `set`, `add`, and `remove`.
- [ ] Core operations use Mutagen, not external tag-editor
  subprocesses.
- [ ] Existing ID3 version is preserved by default.
- [ ] Unrelated ID3 frames are preserved.
- [ ] Embedded artwork and audio payload are preserved.
- [ ] Multi-value behavior is frame-aware and documented.
- [ ] Dry-run works without modifying files.
- [ ] Backup behavior is tested.
- [ ] Batch processing and error reporting work.
- [ ] Public functions have useful type annotations.
- [ ] `uv.lock` is committed and locked installs work.
- [ ] `ruff check` passes.
- [ ] `ruff format --check` passes.
- [ ] `ty check` passes.
- [ ] pytest passes with at least 90% line and branch coverage.
- [ ] CI enforces all quality gates.
- [ ] User and developer documentation is complete and in Markdown.
- [ ] Package builds and the installed CLI works.

## 15. Instructions to the AI implementation agent

When implementing this specification:

1. Inspect the repository before changing files. Preserve existing
   conventions unless they conflict with this specification.
2. Work milestone by milestone. Do not generate the entire project in
   one unreviewed step.
3. Before implementing ID3 behavior, verify Mutagen's actual frame APIs
   and ID3v2.3/v2.4 serialization behavior against the installed
   version.
4. Prefer small functions, explicit models, and clear boundaries
   between CLI, application logic, and Mutagen.
5. Write tests alongside each feature.
6. Never claim metadata preservation based solely on intended behavior;
   prove it with reload-and-compare tests.
7. Run Ruff, ty, and pytest after meaningful changes.
8. Do not suppress errors, weaken coverage, or relax quality gates
   merely to obtain a passing build.
9. Keep documentation synchronized with actual behavior.
10. At completion, provide a concise summary of implemented features,
    commands run, test and coverage results, known limitations, and any
    deviations from this specification.
