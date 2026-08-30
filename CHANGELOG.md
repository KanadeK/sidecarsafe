# Changelog

All notable user-visible changes follow Keep a Changelog categories. SidecarSafe uses
semantic versioning; v0.x report contracts remain explicitly versioned.

## [0.1.0] - 2026-08-30

### Added

- Read-only recursive inventory for common photo sources, XMP, and ACR companions.
- Lightroom and darktable pairing, including numbered darktable duplicate edits.
- XMP extension/filename evidence for resolving same-stem ambiguity without guessing.
- Stable `SS001`-`SS008` findings for orphan, ambiguity, unsafe XMP, contradiction,
  case collision, competing primaries, incomplete ACR families, and strict missing-sidecar
  policy.
- Deterministic JSON, CSV, text, and script-free HTML report bundle.
- CLI exits `0` for selected-policy pass, `1` for completed blocking audits, and `2` for
  invalid execution.
- Synthetic clean and blocking migration libraries plus a release-equivalent local gate.

### Security

- Source files are never modified; symbolic links are skipped, XMP size is bounded,
  DOCTYPE/ENTITY is rejected, and untrusted report text is escaped.

[0.1.0]: https://github.com/KanadeK/sidecarsafe/releases/tag/v0.1.0
