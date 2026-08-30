from pathlib import Path

from sidecarsafe.audit import audit_tree, find_case_collisions
from sidecarsafe.model import Severity

XMP_TEMPLATE = """<x:xmpmeta xmlns:x='adobe:ns:meta/'
 xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'
 xmlns:photoshop='http://ns.adobe.com/photoshop/1.0/'>
 <rdf:RDF><rdf:Description {attributes} /></rdf:RDF>
</x:xmpmeta>
"""


def touch(path: Path, content: str = "synthetic photo bytes") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def codes(result: object) -> list[str]:
    return [finding.code for finding in result.findings]  # type: ignore[attr-defined]


def test_pairs_lightroom_xmp_by_single_candidate(tmp_path: Path) -> None:
    touch(tmp_path / "IMG_0001.NEF")
    touch(tmp_path / "IMG_0001.xmp", XMP_TEMPLATE.format(attributes=""))

    result = audit_tree(tmp_path)

    assert result.error_count == 0
    assert result.groups[0].source == "IMG_0001.NEF"
    assert [member.path for member in result.groups[0].members] == ["IMG_0001.xmp"]
    assert result.groups[0].members[0].relation == "lightroom-xmp"


def test_pairs_darktable_primary_and_numbered_duplicate(tmp_path: Path) -> None:
    touch(tmp_path / "IMG_0002.CR3")
    touch(tmp_path / "IMG_0002.CR3.xmp", XMP_TEMPLATE.format(attributes=""))
    touch(tmp_path / "IMG_0002_01.CR3.xmp", XMP_TEMPLATE.format(attributes=""))

    result = audit_tree(tmp_path)

    group = result.groups[0]
    assert result.error_count == 0
    assert [(item.path, item.relation, item.version) for item in group.members] == [
        ("IMG_0002.CR3.xmp", "darktable-primary", None),
        ("IMG_0002_01.CR3.xmp", "darktable-duplicate", 1),
    ]
    assert "SS006" not in codes(result)


def test_same_stem_sources_are_ambiguous_without_evidence(tmp_path: Path) -> None:
    touch(tmp_path / "FRAME.ARW")
    touch(tmp_path / "FRAME.JPG")
    touch(tmp_path / "FRAME.xmp", XMP_TEMPLATE.format(attributes=""))

    result = audit_tree(tmp_path)

    finding = next(item for item in result.findings if item.code == "SS002")
    assert finding.severity is Severity.ERROR
    assert finding.subject == "FRAME.xmp"
    assert finding.related == ("FRAME.ARW", "FRAME.JPG")


def test_xmp_extension_evidence_resolves_same_stem_sources(tmp_path: Path) -> None:
    touch(tmp_path / "FRAME.ARW")
    touch(tmp_path / "FRAME.JPG")
    touch(
        tmp_path / "FRAME.xmp",
        XMP_TEMPLATE.format(attributes="photoshop:SidecarForExtension='ARW'"),
    )

    result = audit_tree(tmp_path)

    assert "SS002" not in codes(result)
    arw = next(group for group in result.groups if group.source == "FRAME.ARW")
    assert [member.path for member in arw.members] == ["FRAME.xmp"]


def test_contradictory_xmp_evidence_is_an_error(tmp_path: Path) -> None:
    touch(tmp_path / "FRAME.ARW")
    touch(
        tmp_path / "FRAME.xmp",
        XMP_TEMPLATE.format(attributes="photoshop:SidecarForExtension='NEF'"),
    )

    result = audit_tree(tmp_path)

    assert "SS004" in codes(result)
    assert result.error_count == 1


def test_raw_filename_evidence_with_no_candidate_is_an_error(tmp_path: Path) -> None:
    touch(tmp_path / "FRAME.ARW")
    touch(
        tmp_path / "FRAME.xmp",
        """<x:xmpmeta xmlns:x='adobe:ns:meta/'
 xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'
 xmlns:crs='http://ns.adobe.com/camera-raw-settings/1.0/'>
 <rdf:RDF><rdf:Description crs:RawFileName='OTHER.ARW' /></rdf:RDF>
</x:xmpmeta>
""",
    )

    result = audit_tree(tmp_path)

    assert "SS004" in codes(result)
    assert result.unresolved_sidecars == ("FRAME.xmp",)


def test_reports_orphan_sidecar(tmp_path: Path) -> None:
    touch(tmp_path / "LOST.xmp", XMP_TEMPLATE.format(attributes=""))

    result = audit_tree(tmp_path)

    assert codes(result) == ["SS001"]
    assert result.unresolved_sidecars == ("LOST.xmp",)


def test_pairs_acr_through_resolved_xmp_family(tmp_path: Path) -> None:
    touch(tmp_path / "PORTRAIT.ARW")
    touch(
        tmp_path / "PORTRAIT.xmp",
        XMP_TEMPLATE.format(attributes="photoshop:SidecarForExtension='ARW'"),
    )
    touch(tmp_path / "PORTRAIT.acr", "opaque ACR payload")

    result = audit_tree(tmp_path)

    assert result.error_count == 0
    assert [(item.path, item.relation) for item in result.groups[0].members] == [
        ("PORTRAIT.acr", "lightroom-acr"),
        ("PORTRAIT.xmp", "lightroom-xmp"),
    ]
    assert "SS007" not in codes(result)


def test_warns_when_acr_has_no_xmp_companion(tmp_path: Path) -> None:
    touch(tmp_path / "PORTRAIT.ARW")
    touch(tmp_path / "PORTRAIT.acr", "opaque ACR payload")

    result = audit_tree(tmp_path)

    finding = next(item for item in result.findings if item.code == "SS007")
    assert finding.severity is Severity.WARNING
    assert result.error_count == 0


def test_warns_when_two_primary_xmp_files_target_one_source(tmp_path: Path) -> None:
    touch(tmp_path / "PORTRAIT.ARW")
    touch(tmp_path / "PORTRAIT.xmp", XMP_TEMPLATE.format(attributes=""))
    touch(tmp_path / "PORTRAIT.ARW.xmp", XMP_TEMPLATE.format(attributes=""))

    result = audit_tree(tmp_path)

    finding = next(item for item in result.findings if item.code == "SS006")
    assert finding.severity is Severity.WARNING
    assert finding.related == ("PORTRAIT.ARW.xmp", "PORTRAIT.xmp")


def test_malformed_xmp_is_paired_by_unambiguous_name_but_blocks(tmp_path: Path) -> None:
    touch(tmp_path / "BROKEN.NEF")
    touch(tmp_path / "BROKEN.xmp", "<broken>")

    result = audit_tree(tmp_path)

    assert result.groups[0].members[0].path == "BROKEN.xmp"
    assert codes(result) == ["SS003"]
    assert result.error_count == 1


def test_require_sidecar_turns_unpaired_source_into_error(tmp_path: Path) -> None:
    touch(tmp_path / "UNEDITED.RAF")

    default = audit_tree(tmp_path)
    required = audit_tree(tmp_path, require_sidecar=True)

    assert default.findings == ()
    assert codes(required) == ["SS008"]


def test_case_collision_detection_is_platform_independent() -> None:
    collisions = find_case_collisions(
        ["trip/IMG_1.NEF", "trip/img_1.nef", "trip/IMG_1.xmp"]
    )

    assert collisions == (("trip/IMG_1.NEF", "trip/img_1.nef"),)
