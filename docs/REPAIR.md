# Repair and rerun guide

SidecarSafe never performs the repair. Work from a recoverable copy, use the editor that
owns the edits when possible, then rerun the same audit into a new output directory.

## Minimal failure loop

1. Preserve the report and stop the planned bulk move.
2. Find the exact finding code and subject path in `inventory.json` or `report.html`.
3. Inspect only that family and its listed candidates in Lightroom, Camera Raw, darktable,
   or the backup source.
4. Make the smallest correction in the owning application or restore the missing member.
5. Rerun SidecarSafe to a new output directory.
6. Continue only when the selected failure policy exits `0`.
7. Move complete groups, then open a representative set in the destination application.

Do not execute a delete command copied from an unrelated cleanup guide merely because
SidecarSafe calls a file an orphan. `SS001` means the source was not found under v0.1.0's
documented rules in this scanned root; it does not prove the sidecar has no value.

## By finding code

### SS001 orphan sidecar

- Search backups and the pre-migration location for the same basename.
- Check whether the source extension is outside the supported allowlist.
- Check whether a prior rename moved only the source or only the sidecar.
- If the owner cannot be proven, quarantine the sidecar with the report rather than delete it.

### SS002 ambiguous sidecar

- Open the candidate RAW/JPEG files in the owning editor.
- Use the editor's metadata/sidecar view to establish which source owns the edit.
- Rename or save metadata from inside that editor so the family relationship is explicit.
- Rerun; do not rename only the `.xmp` in a generic file manager.

### SS003 malformed or unsafe XMP

- Restore the XMP from backup, or ask the owning editor to save metadata again.
- If the file intentionally exceeds 1 MiB, preserve it and report the use case before
  requesting a limit change; do not truncate it.
- If DOCTYPE/ENTITY is present, do not weaken the parser. Produce a normal XMP packet from
  the trusted application.

### SS004 contradictory evidence

- Compare the current filename with the XMP `SidecarForExtension` and preserved/raw name.
- Review rename history and any same-stem candidates.
- Correct the family in the application that owns the metadata, then rerun.

### SS005 case collision

- Decide the destination's case sensitivity before moving.
- Rename a complete family inside the owning editor so sources and all sidecars change
  together.
- Test the new names on a copy of the destination filesystem.

### SS006 competing primary XMP

- Determine whether Lightroom or darktable contains the current edit authority.
- Preserve both XMP files until the intended application has imported and verified the
  history.
- SidecarSafe warns because two primaries can be legitimate during migration.

### SS007 ACR without XMP

- In current Lightroom/Camera Raw, verify whether the photo reports both sidecars.
- Save metadata to file again or restore the missing XMP.
- Keep the opaque ACR; SidecarSafe cannot reconstruct it.

### SS008 source without sidecar

- This appears only under `--require-sidecar`.
- Confirm the directory is truly an edited-only collection. If unedited sources are valid,
  remove that policy rather than fabricate empty sidecars.

## Command failures (exit 2)

- Missing/not-directory root: correct the input path.
- Existing output: choose a new path; SidecarSafe never merges or overwrites reports.
- Permission/read failure: grant read access to the source and write access to the output
  parent, or audit a readable snapshot.
- Development gate failure: read the first failing command from `scripts/check.py`, repair
  the root cause, and rerun the complete gate. Do not disable the assertion or security
  audit.

If the same valid input fails after a release upgrade, attach the smallest synthetic
filename/XMP reproduction and `inventory.json` to a GitHub issue. Never attach private
photos or sidecars unless you have independently reviewed their contents.
