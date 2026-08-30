from pathlib import Path

from sidecarsafe.audit import audit_tree
from sidecarsafe.cli import main
from sidecarsafe.reports import REPORT_FILENAMES, write_report_bundle

REPOSITORY = Path(__file__).resolve().parents[1]


def test_clean_example_is_a_complete_two_editor_migration() -> None:
    result = audit_tree(REPOSITORY / "examples" / "clean-library")

    assert len(result.groups) == 2
    assert result.scanned_file_count == 6
    assert result.error_count == 0
    assert result.warning_count == 0
    assert result.unresolved_sidecars == ()


def test_blocking_example_preserves_every_failure_class() -> None:
    result = audit_tree(REPOSITORY / "examples" / "blocked-library")

    assert len(result.groups) == 5
    assert result.scanned_file_count == 11
    assert result.error_count == 3
    assert result.warning_count == 2
    assert [finding.code for finding in result.findings] == [
        "SS007",
        "SS002",
        "SS003",
        "SS006",
        "SS001",
    ]
    assert result.unresolved_sidecars == ("AMBIG/FRAME.xmp", "LOST.xmp")


def test_installed_shape_cli_runs_both_examples(tmp_path: Path) -> None:
    clean = main(
        [
            "audit",
            str(REPOSITORY / "examples" / "clean-library"),
            "--out",
            str(tmp_path / "clean-report"),
        ]
    )
    blocked = main(
        [
            "audit",
            str(REPOSITORY / "examples" / "blocked-library"),
            "--out",
            str(tmp_path / "blocked-report"),
        ]
    )

    assert clean == 0
    assert blocked == 1


def test_committed_reference_reports_match_current_engine(tmp_path: Path) -> None:
    for example, reference in (
        ("clean-library", "reference-clean-report"),
        ("blocked-library", "reference-blocked-report"),
    ):
        generated = tmp_path / example
        write_report_bundle(audit_tree(REPOSITORY / "examples" / example), generated)
        for filename in REPORT_FILENAMES:
            assert (generated / filename).read_bytes() == (
                REPOSITORY / "examples" / reference / filename
            ).read_bytes()


def test_committed_reference_reports_are_checked_out_with_lf() -> None:
    for reference in ("reference-clean-report", "reference-blocked-report"):
        for filename in REPORT_FILENAMES:
            assert (
                b"\r\n"
                not in (REPOSITORY / "examples" / reference / filename).read_bytes()
            )
