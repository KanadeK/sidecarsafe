# Pairing rules and stable findings

## Recognized sources

Extension comparison is case-insensitive. v0.1.0 recognizes common RAW formats plus AVIF,
HEIC/HEIF, JPEG, PNG, TIFF, and WebP. Other files are ignored rather than guessed into a
photo family.

The complete allowlist is the `SOURCE_EXTENSIONS` constant in `src/sidecarsafe/audit.py`.

## XMP rules

Rules are evaluated within one directory.

1. `<name>.<source-extension>.xmp` targets the exact source filename and is a darktable
   primary sidecar.
2. `<name>_<number>.<source-extension>.xmp` targets `<name>.<source-extension>` and is a
   numbered darktable duplicate.
3. `<name>.xmp` targets supported source files whose stem is `<name>`, following the
   Lightroom convention.
4. If rule 3 produces more than one candidate, namespaced `SidecarForExtension` or
   Camera Raw `RawFileName` may narrow the set. A unique candidate is required.
5. A hint that contradicts the available candidates blocks the sidecar; it is not ignored.

XMP reads are hard-limited to 1 MiB for v0.1.0. DOCTYPE and ENTITY declarations are
rejected before XML parsing, including UTF-16/32 encodings. Only pairing fields from their
known namespaces are retained; other metadata values never enter a report.

## ACR rules

`<name>.acr` first looks for a source named exactly `<name>`. If none exists, it considers
supported same-stem sources. A uniquely resolved XMP family narrows that candidate set.

The ACR bytes are never parsed. An ACR member with no paired XMP generates `SS007`, because
Adobe documents that heavy edits create an XMP and ACR pair in the current workflow. This is
a warning rather than proof of lost edits.

## Stable finding catalog

| Code | Default severity | Meaning | Migration response |
| --- | --- | --- | --- |
| `SS001` | error | Sidecar has no source under a supported naming rule | Locate the original or quarantine the sidecar; do not delete from this report alone |
| `SS002` | error | Sidecar has multiple plausible sources | Resolve in the owning editor or supply decisive XMP evidence |
| `SS003` | error | XMP is unreadable, oversized, unsafe, or malformed | Restore/rewrite it through the owning editor, then audit again |
| `SS004` | error | XMP extension/filename evidence conflicts with available sources | Verify rename history and the actual owner before moving anything |
| `SS005` | error | Paths collide after case folding | Rename the complete families in the owning editor for the destination filesystem |
| `SS006` | warning | Lightroom and darktable primary XMP conventions both target one source | Confirm which application owns current edits; keep both until verified |
| `SS007` | warning | ACR is paired but no XMP companion is present | Re-save metadata or restore the missing XMP from the owning workflow |
| `SS008` | error when enabled | Source has no sidecar under `--require-sidecar` | Confirm the source belongs in this strict edited-only collection |

Finding codes, severity names, CLI exits, JSON field names, and `schema_version` are public
contracts. A future breaking change requires a major version and migration note; additive
JSON fields may appear in a compatible minor release.

## Policy mapping

- Default `--fail-on error`: any error exits `1`; warning-only reports exit `0`.
- `--fail-on warning`: either severity exits `1`.
- Invalid command/input/output execution exits `2` and is not represented as a completed
  audit bundle.

An exit `0` means only that the selected policy passed. It does not certify a backup,
catalog, edit history, photo contents, or future application compatibility.
