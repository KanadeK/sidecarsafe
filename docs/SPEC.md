# Spec: SidecarSafe

## Assumptions

1. The public repository is `KanadeK/sidecarsafe`, licensed under MIT, with an initial
   `v0.1.0` GitHub Release.
2. The first users are photographers, archivists, and self-hosters preparing to copy,
   rename, deduplicate, or migrate loose photo folders.
3. The tool must be safe to run against originals: it is read-only and never offers a
   delete, rename, move, rewrite, or repair command.
4. Python 3.11 or newer is acceptable. The installed package has no runtime dependency
   and makes no network request.
5. A high-quality differentiated release can earn attention, but no star or traffic count
   is a completion criterion or guarantee.

## Objective

Build a deterministic CLI that inventories photo source files and their XMP/ACR sidecars,
resolves documented Lightroom and darktable naming conventions, exposes unsafe ambiguity,
and writes a portable evidence bundle showing which files must travel together.

The result is successful when a user can run one command before a migration, distinguish
safe groups from blocking relationships, and reproduce the same result in CI or on a fresh
installation.

## Tech stack

- Python 3.11-3.14
- Standard library only at runtime
- pytest + branch coverage, Ruff, and strict mypy for development
- Hatchling for wheel and source-distribution builds
- uv for the locked development environment
- GitHub Actions for Linux/Windows CI and tagged Release publication

## Commands

```console
uv sync --all-extras --locked
uv run sidecarsafe audit examples/mixed-library --out demo-report
uv run python scripts/check.py
uv run python scripts/build_release.py --output release
```

Installed acceptance command:

```console
sidecarsafe audit mixed-library --out sidecarsafe-report
```

## Project structure

```text
src/sidecarsafe/       package, pairing engine, audit, reporting, CLI
tests/                 unit and CLI integration tests
examples/              synthetic but structurally real photo/sidecar fixtures
docs/                  research, architecture, rules, repair, release notes
scripts/               complete release gate and artifact builder
tasks/                 implementation plan and completion ledger
.github/workflows/     CI and tag-triggered GitHub Release workflow
```

## Input and pairing rules

The scanner walks one user-supplied directory without following symbolic links. Paths in
reports are relative POSIX-style paths; the absolute source root is not persisted.

Recognized photo sources use a documented extension allowlist covering common camera RAW
and rendered-photo formats. Extension matching is case-insensitive.

Recognized sidecars:

- Lightroom XMP: `<basename>.xmp`.
- darktable primary XMP: `<basename>.<source-extension>.xmp`.
- darktable duplicate XMP: `<basename>_<number>.<source-extension>.xmp`.
- Lightroom/Camera Raw companion: `<basename>.acr`, treated as opaque data.

When a same-basename sidecar has multiple possible sources, the engine may resolve it only
with explicit XMP evidence such as `photoshop:SidecarForExtension`,
`xmpMM:PreservedFileName`, or a documented raw filename field. Otherwise it reports the
relationship as ambiguous. It never picks a candidate by extension preference alone.

## Finding contract

Stable finding codes cover:

- orphan sidecar;
- ambiguous sidecar;
- malformed or unsafe XMP;
- XMP filename/extension evidence that contradicts available files;
- case-insensitive filename collision;
- multiple XMP primaries attached to one source;
- ACR companion without a paired XMP;
- optional source-without-sidecar enforcement.

Every finding includes severity, code, subject path, concise evidence, and related paths.
Warnings do not fail the default gate. Errors exit `1`. Invalid arguments, inaccessible
input, or output I/O failures exit `2`.

## Output contract

`audit --out DIRECTORY` refuses to overwrite an existing path and publishes one complete
directory containing:

- `inventory.json`: versioned, deterministic machine result;
- `groups.csv`: one row per source/sidecar membership with relationship state;
- `copy-together.txt`: reviewable groups for humans and simple scripts;
- `report.html`: standalone, script-free, escaped review report.

The output carries no file contents, XMP values, EXIF, absolute source path, or hashes of
photo bytes. Sidecars and source photos are never modified.

## Code style

```python
def relative_key(path: Path, root: Path) -> str:
    """Return one stable, portable inventory key."""
    return path.relative_to(root).as_posix()
```

- Explicit dataclasses and enums for domain state.
- Small pure functions for filename rules.
- Boundary validation in the CLI, filesystem scanner, and XMP parser.
- No broad exception swallowing, silent defaults, speculative abstractions, or hidden
  repair behavior.

## Testing strategy

- Unit tests first for every pairing convention and finding code.
- Integration tests for directory scan, deterministic outputs, HTML escaping, and CLI
  exit codes.
- Committed synthetic fixtures cover a clean mixed Lightroom/darktable directory and a
  blocking migration directory.
- Minimum 90% branch coverage; no skipped tests.
- Final gate runs tests, Ruff, strict mypy, the zero-runtime-dependency contract, artifact build,
  clean wheel installation, installed CLI version, and installed-fixture acceptance.

## Boundaries

Always:

- preserve user files byte-for-byte;
- fail fast on invalid roots and pre-existing output paths;
- expose ambiguity rather than guess;
- escape untrusted paths and XMP-derived text in HTML;
- run the full release gate before each release commit/tag.

Ask first:

- any future write/repair command;
- support for a new sidecar format whose lifecycle is not documented;
- a breaking report-schema or exit-code change.

Never:

- delete, rename, move, rewrite, or upload user files;
- claim that no sidecar means no edit exists;
- parse or judge image pixels;
- treat application catalogs as interchangeable with sidecars;
- hide malformed input behind fallback pairing.

## Success criteria

1. Clean Lightroom and darktable examples resolve into correct copy-together groups.
2. Orphan, ambiguous, malformed, case-collision, conflicting-XMP, incomplete-ACR, and
   required-sidecar failures have tested evidence and stable exit behavior.
3. All four reports are deterministic and contain only relative escaped paths/metadata.
4. The release gate passes locally and on GitHub Actions for supported Linux/Windows
   versions.
5. A clean environment installs the Release wheel and reproduces both the clean exit `0`
   and blocking exit `1` fixture behavior.
6. The public repository, annotated `v0.1.0` tag, non-draft Release, assets, contributor
   identity, and Gmail self-notification are verified remotely.

## Open questions

None block v0.1.0. Additional formats such as DxO DOP, RawTherapee PP3, Capture One COS,
and Google Takeout JSON are explicit non-goals until their pairing contracts are separately
researched.
