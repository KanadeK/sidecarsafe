"""Read the small amount of XMP evidence used for sidecar pairing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

MAX_XMP_BYTES = 1024 * 1024
_FILENAME_FIELDS = {"PreservedFileName", "RawFileName"}


class XmpReadError(ValueError):
    """The XMP packet cannot safely provide pairing evidence."""


@dataclass(frozen=True)
class XmpEvidence:
    """Filename evidence carried by one XMP packet."""

    extension_hint: str | None
    filename_hints: tuple[str, ...]


def _local_name(name: str) -> str:
    return name.rsplit("}", 1)[-1].rsplit(":", 1)[-1]


def _append_unique(values: list[str], value: str) -> None:
    clean = value.strip()
    if clean and clean not in values:
        values.append(clean)


def read_xmp_evidence(path: Path) -> XmpEvidence:
    """Read documented filename hints without exposing unrelated metadata."""

    try:
        payload = path.read_bytes()
    except OSError as error:
        detail = error.strerror or type(error).__name__
        raise XmpReadError(f"cannot read XMP: {detail}") from error

    if len(payload) > MAX_XMP_BYTES:
        raise XmpReadError(f"XMP is larger than {MAX_XMP_BYTES} bytes")

    upper = payload.upper()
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
        if element.text and _local_name(element.tag) in {
            "SidecarForExtension",
            *_FILENAME_FIELDS,
        }:
            fields.append((element.tag, element.text))

        for raw_name, raw_value in fields:
            field = _local_name(raw_name)
            if field == "SidecarForExtension":
                _append_unique(extension_hints, raw_value.lstrip(".").casefold())
            elif field in _FILENAME_FIELDS:
                _append_unique(filename_hints, raw_value)

    if len(extension_hints) > 1:
        raise XmpReadError("XMP contains conflicting SidecarForExtension values")

    return XmpEvidence(
        extension_hint=extension_hints[0] if extension_hints else None,
        filename_hints=tuple(filename_hints),
    )
