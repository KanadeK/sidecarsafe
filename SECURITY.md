# Security policy

## Supported version

The latest GitHub Release is supported. SidecarSafe v0.x is an alpha contract; security
fixes are released as new immutable tags rather than moving an existing tag.

## Report a vulnerability

Use GitHub's private vulnerability reporting for `KanadeK/sidecarsafe`. Do not open a
public issue containing a malicious XMP packet if it may expose private metadata or a
working exploit.

Include:

- SidecarSafe version and operating system;
- the smallest synthetic reproduction;
- expected versus actual security boundary;
- whether source files or report output were modified or disclosed.

Do not attach real customer photos, XMP, ACR, catalog databases, credentials, or absolute
private paths.

## Security boundaries

- The scanner is read-only with respect to the input tree.
- It does not follow symbolic links or contact a network service.
- XMP is capped at 1 MiB and rejects DOCTYPE/ENTITY declarations.
- ACR remains opaque.
- HTML is script-free and escapes paths and messages.
- CSV formula-like path cells receive a leading apostrophe for spreadsheet safety;
  `inventory.json` remains the exact-path machine authority.
- Reports intentionally contain relative filenames, which can still be sensitive. Review
  a report before sharing it.

SidecarSafe does not defend against a local user who changes files during a scan, controls
the Python interpreter, or can alter the installed package.
