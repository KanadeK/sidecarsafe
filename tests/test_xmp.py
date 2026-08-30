from pathlib import Path
from unittest.mock import patch

import pytest

from sidecarsafe.xmp import XmpReadError, read_xmp_evidence


def write_xmp(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")


def test_reads_extension_and_filename_evidence(tmp_path: Path) -> None:
    sidecar = tmp_path / "frame.xmp"
    write_xmp(
        sidecar,
        """<?xpacket begin='﻿'?>
<x:xmpmeta xmlns:x='adobe:ns:meta/'
  xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'
  xmlns:photoshop='http://ns.adobe.com/photoshop/1.0/'
  xmlns:crs='http://ns.adobe.com/camera-raw-settings/1.0/'>
  <rdf:RDF><rdf:Description photoshop:SidecarForExtension='NEF'
    crs:RawFileName='FRAME.NEF' /></rdf:RDF>
</x:xmpmeta><?xpacket end='w'?>""",
    )

    evidence = read_xmp_evidence(sidecar)

    assert evidence.extension_hint == "nef"
    assert evidence.filename_hints == ("FRAME.NEF",)


def test_ignores_pairing_names_from_unknown_namespaces(tmp_path: Path) -> None:
    sidecar = tmp_path / "untrusted-fields.xmp"
    write_xmp(
        sidecar,
        """<x:xmpmeta xmlns:x='adobe:ns:meta/' xmlns:fake='urn:not-adobe'>
<fake:SidecarForExtension>NEF</fake:SidecarForExtension>
<fake:RawFileName>FRAME.NEF</fake:RawFileName>
</x:xmpmeta>""",
    )

    evidence = read_xmp_evidence(sidecar)

    assert evidence.extension_hint is None
    assert evidence.filename_hints == ()


def test_rejects_document_type_before_xml_parse(tmp_path: Path) -> None:
    sidecar = tmp_path / "unsafe.xmp"
    write_xmp(sidecar, "<!DOCTYPE x [<!ENTITY e 'payload'>]><x>&e;</x>")

    with pytest.raises(XmpReadError, match="DOCTYPE or ENTITY"):
        read_xmp_evidence(sidecar)


def test_rejects_utf16_entity_declaration_before_xml_parse(tmp_path: Path) -> None:
    sidecar = tmp_path / "unsafe-utf16.xmp"
    sidecar.write_text(
        "<!DOCTYPE x [<!ENTITY e 'payload'>]><x>&e;</x>",
        encoding="utf-16",
    )

    with pytest.raises(XmpReadError, match="DOCTYPE or ENTITY"):
        read_xmp_evidence(sidecar)


def test_reads_only_up_to_the_hard_xmp_limit(tmp_path: Path) -> None:
    sidecar = tmp_path / "bounded.xmp"
    write_xmp(sidecar, "<xmpmeta />")

    with patch.object(
        Path,
        "read_bytes",
        side_effect=AssertionError("unbounded read_bytes must not be used"),
    ):
        evidence = read_xmp_evidence(sidecar)

    assert evidence.extension_hint is None


def test_rejects_malformed_xml(tmp_path: Path) -> None:
    sidecar = tmp_path / "broken.xmp"
    write_xmp(sidecar, "<xmpmeta>")

    with pytest.raises(XmpReadError, match="not well-formed XML"):
        read_xmp_evidence(sidecar)


def test_rejects_sidecar_over_size_limit(tmp_path: Path) -> None:
    sidecar = tmp_path / "large.xmp"
    sidecar.write_bytes(b" " * (1024 * 1024 + 1))

    with pytest.raises(XmpReadError, match="larger than"):
        read_xmp_evidence(sidecar)
