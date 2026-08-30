import json
from pathlib import Path

import pytest

from sidecarsafe.audit import audit_tree
from sidecarsafe.reports import REPORT_FILENAMES, write_report_bundle

from .test_audit import XMP_TEMPLATE, touch


def test_writes_deterministic_relative_report_bundle(tmp_path: Path) -> None:
    library = tmp_path / "library"
    touch(library / "set" / "FRAME.NEF")
    touch(
        library / "set" / "FRAME.xmp",
        XMP_TEMPLATE.format(attributes=""),
    )
    result = audit_tree(library)

    first = tmp_path / "first"
    second = tmp_path / "second"
    write_report_bundle(result, first)
    write_report_bundle(result, second)

    assert {path.name for path in first.iterdir()} == set(REPORT_FILENAMES)
    for filename in REPORT_FILENAMES:
        assert (first / filename).read_bytes() == (second / filename).read_bytes()

    inventory = json.loads((first / "inventory.json").read_text(encoding="utf-8"))
    assert inventory["schema"] == "sidecarsafe-audit"
    assert inventory["summary"] == {
        "errors": 0,
        "groups": 1,
        "recognized_files": 2,
        "unresolved_sidecars": 0,
        "warnings": 0,
    }
    assert inventory["groups"][0]["source"] == "set/FRAME.NEF"
    assert str(library) not in (first / "inventory.json").read_text(encoding="utf-8")


def test_groups_csv_and_copy_list_keep_family_together(tmp_path: Path) -> None:
    touch(tmp_path / "PORTRAIT.ARW")
    touch(tmp_path / "PORTRAIT.xmp", XMP_TEMPLATE.format(attributes=""))
    touch(tmp_path / "PORTRAIT.acr", "opaque ACR")
    output = tmp_path / "report"

    write_report_bundle(audit_tree(tmp_path), output)

    groups = (output / "groups.csv").read_text(encoding="utf-8")
    assert "group-001,PORTRAIT.ARW,PORTRAIT.ARW,source,source," in groups
    assert "group-001,PORTRAIT.ARW,PORTRAIT.acr,acr,lightroom-acr," in groups
    assert "group-001,PORTRAIT.ARW,PORTRAIT.xmp,xmp,lightroom-xmp," in groups

    copy_list = (output / "copy-together.txt").read_text(encoding="utf-8")
    assert "group-001" in copy_list
    assert "source  PORTRAIT.ARW" in copy_list
    assert "acr     PORTRAIT.acr" in copy_list
    assert "xmp     PORTRAIT.xmp" in copy_list


def test_html_escapes_untrusted_paths(tmp_path: Path) -> None:
    touch(tmp_path / "A&B.NEF")
    touch(tmp_path / "A&B.xmp", XMP_TEMPLATE.format(attributes=""))
    output = tmp_path / "report"

    write_report_bundle(audit_tree(tmp_path), output)

    html = (output / "report.html").read_text(encoding="utf-8")
    assert "A&amp;B.NEF" in html
    assert "A&amp;B.xmp" in html
    assert "<script" not in html.casefold()


def test_csv_neutralizes_spreadsheet_formulas_but_json_keeps_exact_paths(
    tmp_path: Path,
) -> None:
    touch(tmp_path / "=1+1.NEF")
    touch(tmp_path / "=1+1.xmp", XMP_TEMPLATE.format(attributes=""))
    output = tmp_path / "report"

    write_report_bundle(audit_tree(tmp_path), output)

    groups = (output / "groups.csv").read_text(encoding="utf-8")
    assert "'=1+1.NEF" in groups
    assert "'=1+1.xmp" in groups
    inventory = json.loads((output / "inventory.json").read_text(encoding="utf-8"))
    assert inventory["groups"][0]["source"] == "=1+1.NEF"
    assert inventory["groups"][0]["members"][0]["path"] == "=1+1.xmp"


def test_existing_output_is_never_overwritten(tmp_path: Path) -> None:
    touch(tmp_path / "FRAME.NEF")
    output = tmp_path / "existing"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("keep", encoding="utf-8")

    with pytest.raises(FileExistsError, match="already exists"):
        write_report_bundle(audit_tree(tmp_path), output)

    assert marker.read_text(encoding="utf-8") == "keep"
    assert list(output.iterdir()) == [marker]
