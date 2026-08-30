# ADR-0001: Use a read-only, evidence-first pairing model

## Status

Accepted

## Date

2026-08-30

## Context

The product must help before a migration, when a wrong automatic repair can be worse than
an obvious missing file. Lightroom and darktable publish different sidecar filename rules;
same-stem RAW+JPEG capture can still leave more than one valid candidate. ACR is opaque and
newer workflows may store important data there.

## Decision

SidecarSafe will only inventory and report. It will pair from documented names and narrow
with explicit XMP filename/extension evidence. If more than one candidate remains, it will
emit a blocking finding. It will never delete, move, rename, rewrite, or auto-repair user
files.

The immutable audit result is the sole authority for all renderers. Reports expose relative
paths, stable codes, and complete candidate evidence.

## Alternatives considered

### Automatically prefer a RAW source over JPEG

Rejected. A RAW preference is plausible but not proof. It can silently attach a sidecar to
the wrong file when a non-RAW format legitimately owns external metadata.

### Generate rename/delete shell commands

Rejected. Command generation turns an evidence tool into a destructive migration tool and
makes a false positive materially harder to recover from.

### Delegate all metadata reads to ExifTool

Rejected for v0.1.0. ExifTool is broad and proven, but requiring an external binary would
expand installation and execution behavior. SidecarSafe needs only bounded XML filename
evidence; users can still use ExifTool during manual repair.

### Build a catalog or photo manager

Rejected. A second database becomes another authority that can drift. The task is a
pre-migration snapshot, not long-term digital asset management.

## Consequences

- Ambiguous cases require human/editor resolution and may block an otherwise valid move.
- The tool is safe to run repeatedly against originals and simple to integrate into CI.
- ACR ownership is filename-family evidence, not an internal-format guarantee.
- Future write features require a new decision record and explicit user authorization.
