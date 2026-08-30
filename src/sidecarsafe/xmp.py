"""Read the small amount of XMP evidence used for sidecar pairing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

MAX_XMP_BYTES = 1024 * 1024
_PHOTOSHOP_NAMESPACE = "http://ns.adobe.com/photoshop/1.0/"
_CAMERA_RAW_NAMESPACE = "http://ns.adobe.com/camera-raw-settings/1.0/"
_EXTENSION_FIELD = f"{{{_PHOTOSHOP_NAMESPACE}}}SidecarForExtension"
_RAW_FILENAME_FIELD = f"{{{_CAMERA_RAW_NAMESPACE}}}RawFileName"


class XmpReadError(ValueError):
    """The XMP packet cannot safely provide pairing evidence."""


@dataclass(frozen=True)
class XmpEvidence:
    """Filename evidence carried by one XMP packet."""

    extension_hint: str | None
    filename_hints: tuple[str, ...]


def _append_unique(values: list[str], value: str) -> None:
    clean = value.strip()
    if clean and clean not in values:
        values.append(clean)


def read_xmp_evidence(path: Path) -> XmpEvidence:
    """Read recognized filename hints without exposing unrelated metadata."""

    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_XMP_BYTES + 1)
    except OSError as error:
        detail = error.strerror or type(error).__name__
        raise XmpReadError(f"cannot read XMP: {detail}") from error

    if len(payload) > MAX_XMP_BYTES:
        raise XmpReadError(f"XMP is larger than {MAX_XMP_BYTES} bytes")

    upper = payload.replace(b"\x00", b"").upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise XmpReadError("XMP contains a forbidden DOCTYPE or ENTITY declaration")

    try:
        root = ElementTree.fromstring(payload)
    except ElementTree.ParseError as error:
        raise XmpReadError(f"XMP is not well-formed XML: {error}") from error

    extension_hints: list[str] = []
    filename_hints: list[str] = []
    for element in root.iter():
        fields = [*element.attrib.items()]
        if element.text and element.tag in {_EXTENSION_FIELD, _RAW_FILENAME_FIELD}:
            fields.append((element.tag, element.text))

        for raw_name, raw_value in fields:
            if raw_name == _EXTENSION_FIELD:
                _append_unique(extension_hints, raw_value.lstrip(".").casefold())
            elif raw_name == _RAW_FILENAME_FIELD:
                _append_unique(filename_hints, raw_value)

    if len(extension_hints) > 1:
        raise XmpReadError("XMP contains conflicting SidecarForExtension values")

    return XmpEvidence(
        extension_hint=extension_hints[0] if extension_hints else None,
        filename_hints=tuple(filename_hints),
    )
