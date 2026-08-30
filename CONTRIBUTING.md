# Contributing

SidecarSafe favors small, evidence-backed changes that preserve the read-only boundary.

## Setup

```console
git clone https://github.com/KanadeK/sidecarsafe.git
cd sidecarsafe
uv sync --all-extras --locked
uv run python scripts/check.py
```

## Change rules

1. Link a documented application naming/lifecycle rule for every new sidecar format.
2. Add a failing behavior test before implementation.
3. Expose uncertainty; do not add extension preferences or silent fallback pairing.
4. Keep source files read-only and reports free of absolute paths/XMP values.
5. Additive report fields require tests and docs. Removing/renaming a field, code, or exit
   behavior is a breaking API change.
6. Do not commit real user photos, metadata, catalogs, secrets, or generated environments.

Write changes as focused commits. Before committing, inspect the exact staged diff, run the
full gate, and confirm author identity uses the intended public noreply address.

## Full gate

`uv run python scripts/check.py` must pass without skipped tests. It runs branch coverage,
Ruff lint/format, strict mypy, the zero-runtime-dependency contract, artifact construction, a fresh
wheel install, version verification, and installed CLI acceptance against both examples.

When the gate fails, repair the root cause and rerun the whole command. Do not lower
coverage, skip a finding, relax the XML boundary, or turn an error into a warning merely to
make CI green.

## Pull requests

Explain:

- the user-visible problem and evidence;
- the exact contract change;
- tests that failed before and pass after;
- compatibility and privacy impact;
- documentation updated with the change.
