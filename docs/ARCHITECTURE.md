# Architecture

## One-way data flow

```text
user directory
  -> recognized relative paths
    -> safe XMP filename evidence
      -> documented pairing rules
        -> immutable AuditResult
          -> JSON / CSV / text / script-free HTML
```

The only authority for audit facts is the immutable `AuditResult` returned by
`sidecarsafe.audit.audit_tree`. The explicit failure threshold is evaluated only by
`model.is_blocked`, which is shared by the CLI, JSON, and HTML. Renderers never rescan the
directory or invent a second interpretation.

## Modules

| Module | Responsibility | Boundary |
| --- | --- | --- |
| `xmp.py` | Read only filename/extension hints from a bounded XMP packet | Rejects oversized, malformed, DOCTYPE, and ENTITY input |
| `audit.py` | Inventory supported paths, apply pairing rules, emit stable findings | Reads names and XMP only; skips symbolic links and image bytes |
| `model.py` | Immutable groups, members, findings, severities, and summary counts | Contains no filesystem or rendering behavior |
| `reports.py` | Project one result into four deterministic reports | Escapes paths/messages and publishes through a temporary sibling directory |
| `cli.py` | Validate arguments, choose policy, map result to exit 0/1/2 | The only installed user entry point |

The installed CLI and versioned JSON schema are supported public interfaces in v0.1.0.
Python module imports are implementation surfaces and may be extended before a 1.0 library
contract is declared.

## Pairing authority

Filename rules come from the documented application convention. XMP evidence can narrow a
candidate set but cannot broaden it to an unrelated directory or unsupported source type.
When evidence and names conflict, `SS004` blocks the group. When multiple candidates remain,
`SS002` preserves the ambiguity.

ACR is intentionally opaque. The engine associates it through the same-stem family and a
resolved XMP when available; it never claims to validate the internal ACR payload.

Source paths are indexed once by exact relative path and by directory/stem. A Windows
Python 3.13 review benchmark over 2,000 Lightroom families (4,000 files) changed from
50,908 ms with per-sidecar source scans to 1,752 ms with the index; the same acceptance
suite remained green.

See [ADR-0001](decisions/0001-read-only-evidence-first.md) for the accepted decision and
[RULES.md](RULES.md) for the exact public behavior.

## Output publication

All report strings are produced in memory. `write_report_bundle` refuses an existing output,
writes the four files to a temporary sibling, and renames that complete directory into place.
An exception removes the temporary directory and propagates. SidecarSafe never uses an old
output as a fallback.

Ordering is part of the observable contract:

- paths sort case-insensitively, with the original spelling as the tie-breaker;
- groups follow source-path order;
- group members follow sidecar-path order;
- findings follow subject path, finding code, then related evidence;
- JSON keys and report newlines are deterministic.

## Security and privacy model

User paths and XMP are untrusted data. Validation exists only at the CLI, filesystem, XML,
and HTML boundaries. Reports contain relative paths and finding messages, not XMP values,
image data, EXIF, absolute source roots, or content hashes.

HTML escapes untrusted text. CSV preserves ordinary literal paths but prefixes
formula-like cells with an apostrophe so spreadsheet applications treat them as text;
`inventory.json` is the exact-path machine authority.

The tool is not a sandbox. A user who can replace files while a scan is in progress can make
the result stale. Run it against a quiescent snapshot and verify the destination application
after the move.
