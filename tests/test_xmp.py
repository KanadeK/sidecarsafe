from pathlib import Path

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
  xmlns:xmpMM='http://ns.adobe.com/xap/1.0/mm/'>
  <rdf:RDF><rdf:Description photoshop:SidecarForExtension='NEF'
    xmpMM:PreservedFileName='FRAME.NEF' /></rdf:RDF>
</x:xmpmeta><?xpacket end='w'?>""",
    )

    evidence = read_xmp_evidence(sidecar)

    assert evidence.extension_hint == "nef"
    assert evidence.filename_hints == ("FRAME.NEF",)


def test_rejects_document_type_before_xml_parse(tmp_path: Path) -> None:
    sidecar = tmp_path / "unsafe.xmp"
    write_xmp(sidecar, "<!DOCTYPE x [<!ENTITY e 'payload'>]><x>&e;</x>")

    with pytest.raises(XmpReadError, match="DOCTYPE or ENTITY"):
        read_xmp_evidence(sidecar)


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
