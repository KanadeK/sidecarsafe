# SidecarSafe agent context

## Product boundary

SidecarSafe is a read-only, offline XMP/ACR photo-family migration audit. It never
deletes, renames, moves, rewrites, uploads, or visually judges user files.

## Stack and commands

- Python 3.11-3.14, standard library at runtime
- Sync: `uv sync --all-extras --locked`
- Focused tests: `uv run pytest tests/<file>.py -q`
- Full release gate: `uv run python scripts/check.py`
- Build release: `uv run python scripts/build_release.py --output release`

## Conventions

- Write a failing behavior test before implementation.
- Use dataclasses/enums for domain state and pure functions for filename rules.
- Report paths relative to the scanned root with POSIX separators.
- Pair only from documented filenames or explicit XMP evidence; expose ambiguity.
- Validate only at filesystem, CLI, XML, and report boundaries.
- Never swallow errors or add compatibility fallbacks without a documented requirement.
- Stage exact files; never use `git add .` or `git add -A` from the outer workspace.

## Authoritative documents

- Product contract: `docs/SPEC.md`
- Research boundary: `docs/RESEARCH.md`
- Implementation order: `tasks/plan.md`
- Completion status: `tasks/todo.md`
