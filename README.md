<div align="center">

# SidecarSafe

**Keep the edit beside the photo when the folder moves.**

[中文说明](README.zh-CN.md) · [Pairing rules](docs/RULES.md) ·
[Architecture](docs/ARCHITECTURE.md) · [Repair guide](docs/REPAIR.md)

[![CI](https://github.com/KanadeK/sidecarsafe/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/sidecarsafe/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/sidecarsafe)](https://github.com/KanadeK/sidecarsafe/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-2f855a)](LICENSE)

</div>

SidecarSafe is a read-only, offline CLI that audits loose photo folders before a
copy, rename, deduplication pass, cloud move, or NAS migration. It understands
Lightroom and darktable XMP names, Lightroom/Camera Raw ACR companions, and
numbered darktable edits. It refuses to guess when two photos could own the same
sidecar.

It writes machine-readable inventory, a copy-together CSV, a plain-text handoff
list, and a script-free HTML report. It never opens image pixels, rewrites
metadata, moves files, deletes candidates, uploads content, or contacts a catalog.

## The current failure mode

Modern photo work is often a family of files rather than one file:

```text
PORTRAIT.ARW
PORTRAIT.xmp       metadata and ordinary edit settings
PORTRAIT.acr       heavy/AI edit data in newer Adobe workflows
```

darktable uses another documented shape and can keep duplicate edits:

```text
LAKE.CR3
LAKE.CR3.xmp
LAKE_01.CR3.xmp
```

File Explorer, Finder, cloud drives, generic duplicate tools, and backup scripts
usually see independent files. If one member is renamed or moved alone, the edit
may no longer follow the photo. A same-stem RAW+JPEG pair creates a worse problem:
`FRAME.xmp` has two plausible owners unless its XMP contains decisive evidence.

Adobe documents the XMP/ACR split introduced in Lightroom Classic 15, and
darktable documents both its own names and Lightroom import names. The checked
sources, user pain, representative alternatives, and honest novelty boundary are
in [the landscape review](docs/RESEARCH.md).

## 60-second proof

Python 3.11 or newer is required. With [uv](https://docs.astral.sh/uv/) installed:

```console
git clone https://github.com/KanadeK/sidecarsafe.git
cd sidecarsafe
uv sync --all-extras --locked

uv run sidecarsafe audit examples/clean-library --out clean-report
# PASS: 2 group(s), 0 error(s), 0 warning(s)

uv run sidecarsafe audit examples/blocked-library --out blocked-report
# BLOCKED: 5 group(s), 3 error(s), 2 warning(s)
```

The second command intentionally exits `1` but still writes evidence. Open
`blocked-report/report.html`, inspect `inventory.json`, or hand
`copy-together.txt` to the person performing the migration.

The repository also commits the generated
[clean report](examples/reference-clean-report/report.html) and
[blocked report](examples/reference-blocked-report/report.html) so the real output can be
reviewed without running Python.

The example photo files are labeled synthetic byte placeholders. SidecarSafe
does not decode source bytes, so these fixtures exercise the same inventory and
pairing path as real folders without redistributing a camera image.

## Install the release

Download the wheel from the `v0.1.0` GitHub Release, then install it without
runtime dependencies:

```console
python -m pip install sidecarsafe-0.1.0-py3-none-any.whl
sidecarsafe --version
```

Expected output: `sidecarsafe 0.1.0`.

SidecarSafe is distributed through GitHub Releases, not PyPI. Verify the wheel
against `SHA256SUMS.txt` when consuming a release asset.

## Audit your own folder

```console
sidecarsafe audit D:\Photos\2026 --out D:\Audit\photos-2026
```

The output path must not exist. SidecarSafe publishes these four files together:

| File | Contract |
| --- | --- |
| `inventory.json` | Versioned result, stable finding codes, groups, summary, unresolved sidecars |
| `groups.csv` | One source/member row per group; formula-like cells are neutralized for spreadsheets |
| `copy-together.txt` | Human-readable handoff list and unresolved quarantine |
| `report.html` | Standalone, escaped, script-free review report |

All reported paths are relative to the scanned root with `/` separators. Reports
contain no image bytes, XMP values, EXIF, absolute source directory, or content
hashes. `inventory.json` keeps exact literal paths; a leading apostrophe in a
formula-like CSV cell is a spreadsheet-safety prefix, not part of the filename.

### Policies

By default, errors exit `1`, warnings remain visible but exit `0`, and an ordinary
photo with no sidecar is not treated as proof of a problem.

```console
# Gate warnings too, including ACR without XMP:
sidecarsafe audit Photos --out report --fail-on warning

# Require every recognized source to have at least one sidecar:
sidecarsafe audit Edited-Raws --out report --require-sidecar
```

Exit codes are stable public behavior:

| Code | Meaning |
| --- | --- |
| `0` | The selected failure policy passed; the report may still contain lower-severity findings |
| `1` | The audit completed and the selected policy blocked migration |
| `2` | Arguments, input-tree access, or output publication could not complete as a valid audit |

## What it catches

- orphan XMP/ACR files with no documented source relationship;
- same-stem ambiguity such as `FRAME.ARW`, `FRAME.JPG`, and `FRAME.xmp`;
- malformed, oversized, or entity-bearing XMP packets;
- `SidecarForExtension` evidence that contradicts available source files;
- names that collide on a case-insensitive destination;
- Lightroom and darktable primary XMP files both targeting one source;
- ACR data without the paired XMP metadata file;
- source photos without sidecars when `--require-sidecar` is selected.

Every code, severity, evidence rule, and likely repair is documented in
[Pairing rules and findings](docs/RULES.md).

## What it deliberately does not do

- No delete, rename, move, copy, sanitize, or metadata-write command.
- No pixel decoding, EXIF extraction, thumbnail generation, or edit-quality judgment.
- No claim that an unpaired image has never been edited; catalogs and embedded metadata
  may hold state that SidecarSafe cannot see.
- No DxO DOP, RawTherapee PP3, Capture One COS, Apple Photos, or Google Takeout JSON
  support in v0.1.0.
- No promise that an opaque ACR payload internally belongs to a file; the tool reports
  filename/XMP family evidence only.

## Development and acceptance

```console
uv sync --all-extras --locked
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests scripts
uv run python scripts/check.py
```

`scripts/check.py` is the release-equivalent gate: branch coverage, lint,
formatting, strict types, the zero-runtime-dependency contract, wheel/sdist/example archive,
fresh wheel installation, version check, and installed clean/blocking examples.

The design contract is [docs/SPEC.md](docs/SPEC.md). Contribution scope and the
full gate are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Safety boundary

SidecarSafe is migration evidence, not a backup and not proof that an application
catalog can be discarded. Keep a recoverable backup, review unresolved groups,
move complete families, then verify the destination in the editor that owns the
workflow. Follow [the repair guide](docs/REPAIR.md) instead of deleting a sidecar
because it looks orphaned.
