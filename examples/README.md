# Synthetic migration libraries

These fixtures contain tiny text placeholders with real photo extensions. SidecarSafe never
decodes photo pixels, so the filesystem relationships exercise the installed product without
redistributing a camera file.

- `clean-library` combines one Lightroom XMP+ACR family and one darktable family with a
  numbered duplicate edit. It must exit `0`.
- `blocked-library` combines an orphan, an ambiguous RAW+JPEG stem, malformed XMP, two
  competing primary XMP files, and an ACR-without-XMP warning. It must exit `1` by default.

Run both from the repository root:

```console
sidecarsafe audit examples/clean-library --out clean-report
sidecarsafe audit examples/blocked-library --out blocked-report
```
