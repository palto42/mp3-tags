# AGENTS.md --- AI Coding Agent Instructions

## 1. Purpose

You are working on **MP3 Tag Manager**, a Python command-line
application for inspecting and modifying MP3 ID3 metadata.

Your job is to implement, test, maintain, and document the project while
preserving existing metadata and following the project's engineering
standards.

## 2. Read the specification first

Before planning or changing code, read `SPECIFICATION.md` in full.

- `SPECIFICATION.md` is the authoritative source for product behavior,
  architecture, safety requirements, testing, and acceptance criteria.
- If an instruction in this file conflicts with `SPECIFICATION.md`,
  follow the specification and flag the conflict.
- If requirements are ambiguous, inspect the existing implementation
  and tests. Ask for clarification rather than inventing risky
  behavior.
- Do not silently change the scope or weaken a requirement.

## 3. Core engineering principles

- Prefer simple, explicit, maintainable Python.
- Keep functions focused and modules cohesive.
- Separate CLI handling, application logic, metadata handling,
  filesystem safety, and output formatting.
- Use `pathlib.Path` for filesystem paths.
- Add type annotations to public functions and important internal
  interfaces.
- Use clear domain-specific exceptions.
- Avoid unnecessary abstractions and dependencies.
- Do not introduce global mutable state.
- Do not catch broad exceptions unless the boundary requires it;
  preserve useful diagnostic context.
- Keep behavior deterministic and suitable for scripting.

## 4. Required technology

Use the following tools and libraries:

- Python 3.11 or newer.
- `uv` for dependency management, environments, commands, locking, and
  builds.
- Mutagen for MP3 ID3 metadata operations.
- Typer for the command-line interface.
- Ruff for linting and formatting.
- `ty` for static type checking.
- pytest and pytest-cov for testing.
- Markdown for project documentation.

Do not use another tag-editing executable or subprocess as the core
metadata implementation. Do not add a dependency without a clear need;
use `uv add` and commit the updated `uv.lock`.

## 5. Metadata preservation is mandatory

This project must modify only the metadata explicitly requested by the
user.

For every mutation:

1. Load the existing ID3 metadata using Mutagen.
2. Identify the exact frame or frames corresponding to the requested
   field.
3. Modify only those frames.
4. Preserve unrelated frames, including artwork, comments, lyrics,
   custom text, and unknown frames where Mutagen supports them.
5. Preserve the existing ID3 version by default.
6. Do not re-encode or intentionally modify the MP3 audio stream.
7. Save safely and verify the resulting file where practical.
8. Report failures clearly and avoid leaving a partially written or
   unrecoverable original.

Never implement an edit by deleting all tags and rebuilding only the
common fields.

### Frame-aware behavior

ID3 frames have different value models.

- Distinguish single-value fields from multi-value fields.
- `add` must not silently overwrite an existing value.
- Avoid duplicates by default, using documented comparison rules.
- Do not assume semicolon-separated text is a universally
  interoperable multi-value representation.
- Document and test ID3v2.3 versus ID3v2.4 behavior.
- Do not convert ID3 versions unless explicitly requested.

Do not claim preservation guarantees that have not been verified by
tests.

## 6. Safe filesystem operations

- Validate paths and inputs before writing.
- Dry-run operations must not modify the source file, its timestamps,
  or backup state.
- Never overwrite an existing backup unless an explicit force option
  permits it.
- Use temporary files in the target directory when implementing atomic
  replacement.
- Preserve file permissions where practical.
- Define and test symlink behavior; do not follow directory symlinks
  recursively by default.
- On write or validation failure, keep the original recoverable.
- Avoid insecure temporary-file permissions and predictable shared
  temporary paths.
- Do not invoke shell commands using filenames or tag values.

## 7. CLI behavior

Keep CLI parsing and presentation in the CLI layer. Put metadata
operations in testable application functions.

Implement and maintain the commands specified in `SPECIFICATION.md`,
including:

- `show`
- `set`
- `add`
- `remove`
- `list-fields`
- `version`

Keep help text, examples, option names, and exit codes synchronized with
the documentation.

For batch operations:

- Report results per file.
- Continue after an individual failure unless fail-fast is requested.
- Avoid processing duplicate paths more than once.
- Do not let one malformed file crash the entire batch by default.

## 8. Type safety and code quality

Before completing a task:

- Run `uv run ruff check .`.
- Run `uv run ruff format --check .`.
- Run `uv run ty check`.
- Resolve actionable diagnostics rather than suppressing them.
- Use narrow, justified suppressions only when unavoidable.
- Avoid `Any`; isolate unavoidable dynamic typing at external-library
  boundaries.
- Keep public interfaces fully type-annotated.
- Do not use `# type: ignore` without a specific code and a clear
  reason.

Do not weaken Ruff, ty, or project configuration merely to make a check
pass.

## 9. Testing and coverage

Tests are required for every feature, bug fix, and behavior change.

The project must maintain **at least 90% line coverage and branch
coverage**, as enforced by the project test configuration.

Use pytest and pytest-cov. Tests must verify behavior, not merely
execute lines.

For metadata mutation tests:

1. Create or use a representative MP3/ID3 fixture.
2. Capture the original unrelated frames and audio payload.
3. Perform the requested mutation.
4. Reload the resulting file.
5. Assert that the requested change is correct.
6. Assert that unrelated frames and artwork remain intact.
7. Assert that the audio payload is unchanged where the fixture and
   test method permit this verification.

Cover normal cases, boundary cases, invalid input, malformed files,
filesystem failures, and ID3v2.3/2.4 behavior.

Do not:

- Lower the coverage threshold.
- Exclude code merely to improve the coverage percentage.
- Mock away the behavior that a test is intended to verify.
- Replace preservation assertions with a simple "file opens
  successfully" assertion.

Run the full test suite before declaring work complete.

## 10. Dependency and environment management

Use `uv` for all project environment and dependency operations.

Typical commands:

``` bash
uv sync --locked --all-groups
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv build
```

Use `uv add` for runtime dependencies and the appropriate development
dependency group for development tools.

Commit `uv.lock` whenever dependency resolution changes. Do not manually
edit the lockfile.

## 11. Documentation

All project documentation must be Markdown.

Update documentation whenever a change affects:

- CLI commands or options.
- Supported metadata fields.
- ID3 version behavior.
- Multi-value semantics.
- Preservation or backup guarantees.
- Error handling or exit codes.
- Installation or development workflows.

Keep `README.md`, `docs/`, and CLI help consistent with actual
implementation. Include copyable examples and explain compatibility
limitations honestly.

## 12. Working process

Work in small, reviewable steps.

For each task:

1. Read `SPECIFICATION.md` and the relevant existing code and tests.
2. Summarize the intended change and identify affected modules.
3. Implement the smallest coherent change.
4. Add or update tests alongside the implementation.
5. Update relevant Markdown documentation.
6. Run focused tests during development.
7. Run the full quality checks before completion.
8. Review the diff for unrelated changes, accidental data loss, and
   weakened guarantees.

Do not rewrite unrelated modules or reformat unrelated files without a
reason.

Do not claim that a command, test, build, or check passed unless you
actually ran it and observed success.

## 13. Completion report

When finishing a task, provide a concise report containing:

- What changed.
- Important implementation decisions.
- Tests added or updated.
- Commands actually run and their results.
- Current line and branch coverage, when measured.
- Any known limitations, unresolved issues, or deviations from
  `SPECIFICATION.md`.

If a quality gate fails, state that clearly. Do not describe incomplete
work as complete.

## 14. Priority rule

When making trade-offs, prioritize in this order:

1. Prevent metadata loss and preserve the original file.
2. Meet the behavior in `SPECIFICATION.md`.
3. Maintain correctness and type safety.
4. Maintain test coverage and quality gates.
5. Keep the implementation and documentation clear.
6. Optimize for convenience or performance only when it does not
   compromise the above.
