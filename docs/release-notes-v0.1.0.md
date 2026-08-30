# SidecarSafe v0.1.0

SidecarSafe's first public release audits XMP/ACR photo families before a folder is copied,
renamed, deduplicated, uploaded, or moved to a NAS.

## Highlights

- Understands Lightroom `<name>.xmp`, current ACR companions, darktable
  `<name>.<ext>.xmp`, and numbered darktable duplicate edits.
- Refuses same-stem RAW/JPEG guesses unless XMP filename/extension evidence selects one
  source.
- Emits stable findings and four deterministic, relative-path-only reports.
- Runs offline with zero runtime dependencies and never changes the source tree.

## Install

Download `sidecarsafe-0.1.0-py3-none-any.whl` and `SHA256SUMS.txt`, verify the wheel,
then run:

```console
python -m pip install sidecarsafe-0.1.0-py3-none-any.whl
sidecarsafe --version
```

The release also includes `sidecarsafe-0.1.0-examples.zip` with one clean and one
intentionally blocked migration library.

## Boundary

SidecarSafe is evidence, not a backup or automatic repair. ACR remains opaque; an exit `0`
does not certify catalog state, edit quality, image bytes, or application compatibility.
