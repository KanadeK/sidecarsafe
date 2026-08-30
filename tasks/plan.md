# Implementation Plan: SidecarSafe v0.1.0

## Overview

Build the smallest complete read-only migration gate for loose XMP/ACR photo families,
then prove the installed artifact against clean and blocking examples before publication.

## Architecture decisions

- The scanner, pairing engine, and renderers share a versioned domain result rather than
  re-reading files independently.
- Pairing is evidence-first: documented filenames establish candidates; XMP hints may
  resolve ambiguity; extension preference never guesses.
- XMP parsing is limited to filename/extension evidence with a size limit and explicit
  rejection of document types/entities.
- Reports are complete in-memory products published through a temporary sibling directory
  so a failed write cannot resemble a complete result.
- The package is zero-dependency at runtime; release artifacts come only from the tagged
  source and are checked by one local/CI gate.

## Dependency graph

```text
domain model
  -> filename/XMP evidence rules
    -> directory audit and findings
      -> JSON/CSV/text/HTML reports
        -> CLI exit contract
          -> examples, packaging, CI, release
```

## Phases

### Phase 1: Evidence and core pairing

- Add the package skeleton and failing tests for Lightroom, darktable, ACR, ambiguity,
  orphans, and malformed XMP.
- Implement the minimum model and pairing engine until focused tests pass.

Checkpoint: focused pairing tests pass; no report or packaging claims yet.

### Phase 2: Audit result and reports

- Add failing tests for case collisions, competing XMP, incomplete ACR, required sidecars,
  deterministic reports, and escaped HTML.
- Implement scanner, stable findings, and the four-output report bundle.
- Add CLI integration tests for exits 0, 1, and 2.

Checkpoint: a synthetic clean library and blocking library behave end to end.

### Phase 3: Release surface

- Add examples, complete user/architecture/repair documentation, package metadata,
  artifact builder, CI, Release workflow, changelog, and release notes.
- Run the full local gate, review the diff, and repair root causes without weakening tests.

Checkpoint: wheel/sdist/example ZIP install and run in a fresh environment.

### Phase 4: Publication

- Commit atomic increments, create the public repository, push `main`, and wait for CI.
- Create annotated `v0.1.0`, publish verified assets, and inspect public release metadata.
- Fresh-download/install the public wheel, run both fixtures, verify contributors, then
  send and verify the Gmail notification.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Same-stem RAW/JPEG pairs make Lightroom names ambiguous | Wrong migration grouping | Require explicit XMP evidence or report an error; never prefer RAW silently |
| Untrusted XMP abuses XML features or huge files | Resource exhaustion or unsafe parse | Enforce a small size limit and reject DOCTYPE/ENTITY before ElementTree |
| Application-specific names drift | False confidence | Document the 2026-08-30 sources, keep rules explicit, and reject unknown formats |
| ACR is opaque | Cannot prove its internal target | Pair only through filename/XMP family evidence and report incomplete families |
| CI succeeds but public release is incomplete | False delivery claim | Verify exact tag, Release state, asset names, fresh install, and sent mail separately |

## Open questions

None for v0.1.0.
