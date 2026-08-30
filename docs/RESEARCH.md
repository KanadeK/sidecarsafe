# SidecarSafe landscape review

Review date: 2026-08-30

## Problem evidence

Photo edits and metadata are often stored outside the image that they describe. The
relationship is therefore vulnerable to ordinary file operations that understand files,
not photo families.

- Adobe documents that Lightroom Classic can store edits in an XMP sidecar next to the
  native image. Since Lightroom Classic 15.0, heavy edits can also create an ACR sidecar
  beside the XMP file: <https://helpx.adobe.com/lightroom-classic/desktop/organize-photos-in-lightroom-classic/create-xmp-acr-files.html>
- Adobe's XMP overview explicitly notes that separately stored metadata introduces
  problems that embedding avoids: <https://developer.adobe.com/xmp/docs/xmp-specifications/>
- Adobe's Camera Raw namespace defines `crs:RawFileName` as the raw file name rather than
  a complete path: <https://developer.adobe.com/xmp/docs/xmp-namespaces/crs/>
- darktable stores edit history beside the source as
  `<basename>.<extension>.xmp`, and numbered duplicate edits as
  `<basename>_<number>.<extension>.xmp`:
  <https://docs.darktable.org/usermanual/development/en/overview/sidecar-files/sidecar/>
- darktable also recognizes Lightroom's different `<basename>.xmp` convention:
  <https://docs.darktable.org/usermanual/3.6/en/overview/sidecar-files/sidecar-import/>
- A July 2026 migration report describes XMP files becoming separated from the photos
  they describe after a cloud move:
  <https://www.reddit.com/r/ProtonDrive/comments/1v239wm/help_with_xmp_files/>
- A Lightroom 15 user specifically describes the new ACR split making post-edit batch
  renaming difficult because the extra files must stay attached to the correct image:
  <https://community.adobe.com/questions-675/p-a-toggle-to-force-lightroom-to-go-back-to-just-xmp-984040>

The user reports are evidence of workflow pain, not normative format documentation. The
pairing rules in SidecarSafe are grounded in the Adobe and darktable documentation above.

## Representative alternatives

| Project or category | What it does well | Gap left for SidecarSafe |
| --- | --- | --- |
| [ExifTool](https://exiftool.org/metafiles.html) | Reads and writes a very broad range of metadata and can generate XMP sidecars | A powerful metadata engine, not a read-only cross-convention migration audit with pair ambiguity and group manifests |
| [photo-sidecar-cleaner](https://github.com/sisyphosloughs/photo-sidecar-cleaner) | Finds sidecars whose same-stem image appears absent and prepares reviewable delete commands | Shell-oriented orphan cleanup; no Lightroom/darktable convention model, ACR relationship, XMP evidence, ambiguity classification, deterministic report bundle, or CI contract |
| [darktable](https://www.darktable.org/) | Full non-destructive editor and catalog with its own XMP lifecycle | A DAM/editor owns a catalog; SidecarSafe audits loose files before or after external moves without importing or editing them |
| Google Takeout sidecar tools such as [TakePair](https://dev.to/nekoautomata/a-takeout-sidecar-is-not-automatically-the-photo-it-describes-audit-pairings-with-takepair-3aea) | Repair or audit Google Photos JSON-to-media matching | Different sidecar format and naming problem; SidecarSafe is deliberately limited to XMP/ACR photo-editor families |

## Search log and novelty boundary

Queries covered GitHub repository search and public web results for combinations of
`XMP sidecar orphan audit`, `RAW XMP pair`, `photo sidecar integrity`, `Lightroom ACR
sidecar rename`, and `darktable Lightroom XMP naming`.

No search proves that a similar repository does not exist. The defensible distinction as
of the review date is the checked feature combination:

1. read-only XMP and ACR inventory;
2. explicit Lightroom and darktable naming rules, including numbered darktable edits;
3. XMP filename/extension evidence used to resolve or expose ambiguity;
4. conflict, orphan, malformed-XMP, case-collision, and incomplete ACR/XMP findings;
5. deterministic machine and human reports plus copy-together groups;
6. stable exit codes suitable for a migration gate or CI.

SidecarSafe does not claim to replace ExifTool, a catalog database, or an editor. It does
not infer whether an unpaired photo was ever edited.
