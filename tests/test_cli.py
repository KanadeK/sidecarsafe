import json
from pathlib import Path

from sidecarsafe import __version__
from sidecarsafe.cli import main

from .test_audit import XMP_TEMPLATE, touch


def test_clean_audit_exits_zero_and_writes_bundle(
    tmp_path: Path, capsys: object
) -> None:
    library = tmp_path / "clean"
    touch(library / "FRAME.NEF")
    touch(library / "FRAME.xmp", XMP_TEMPLATE.format(attributes=""))
    output = tmp_path / "report"

    exit_code = main(["audit", str(library), "--out", str(output)])

    assert exit_code == 0
    assert (output / "inventory.json").is_file()
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "PASS: 1 group(s), 0 error(s), 0 warning(s)" in captured.out


def test_blocking_audit_exits_one_but_keeps_evidence(
    tmp_path: Path, capsys: object
) -> None:
    library = tmp_path / "blocked"
    touch(library / "LOST.xmp", XMP_TEMPLATE.format(attributes=""))
    output = tmp_path / "report"

    exit_code = main(["audit", str(library), "--out", str(output)])

    assert exit_code == 1
    assert (output / "report.html").is_file()
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "BLOCKED: 0 group(s), 1 error(s), 0 warning(s)" in captured.out


def test_fail_on_warning_can_gate_incomplete_acr_family(tmp_path: Path) -> None:
    library = tmp_path / "warning"
    touch(library / "FRAME.NEF")
    touch(library / "FRAME.acr", "opaque ACR")

    default = main(["audit", str(library), "--out", str(tmp_path / "default-report")])
    strict = main(
        [
            "audit",
            str(library),
            "--out",
            str(tmp_path / "strict-report"),
            "--fail-on",
            "warning",
        ]
    )

    assert default == 0
    assert strict == 1
    strict_inventory = json.loads(
        (tmp_path / "strict-report" / "inventory.json").read_text(encoding="utf-8")
    )
    assert strict_inventory["policy"] == {"blocked": True, "fail_on": "warning"}
    assert "<h1>BLOCKED</h1>" in (tmp_path / "strict-report" / "report.html").read_text(
        encoding="utf-8"
    )


def test_require_sidecar_is_a_real_failure_policy(tmp_path: Path) -> None:
    library = tmp_path / "required"
    touch(library / "FRAME.NEF")

    exit_code = main(
        [
            "audit",
            str(library),
            "--out",
            str(tmp_path / "report"),
            "--require-sidecar",
        ]
    )

    assert exit_code == 1


def test_invalid_root_exits_two_without_creating_output(
    tmp_path: Path, capsys: object
) -> None:
    output = tmp_path / "report"

    exit_code = main(["audit", str(tmp_path / "missing"), "--out", str(output)])

    assert exit_code == 2
    assert not output.exists()
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "audit root is not a directory" in captured.err


def test_version_is_copy_ready(capsys: object) -> None:
    exit_code = main(["--version"])

    assert exit_code == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert captured.out.strip() == f"sidecarsafe {__version__}"
