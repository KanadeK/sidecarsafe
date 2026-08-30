"""Command-line interface for SidecarSafe."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from sidecarsafe import __version__
from sidecarsafe.audit import audit_tree
from sidecarsafe.model import Severity, is_blocked
from sidecarsafe.reports import REPORT_FILENAMES, write_report_bundle


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sidecarsafe",
        description="Audit XMP and ACR photo sidecars before migration.",
    )
    parser.add_argument(
        "-V", "--version", action="store_true", help="show the installed version"
    )
    commands = parser.add_subparsers(dest="command")
    audit = commands.add_parser(
        "audit", help="scan a photo tree and write a read-only evidence bundle"
    )
    audit.add_argument("root", type=Path, help="photo directory to scan")
    audit.add_argument("--out", type=Path, required=True, help="new report directory")
    audit.add_argument(
        "--require-sidecar",
        action="store_true",
        help="treat every source without a recognized sidecar as an error",
    )
    audit.add_argument(
        "--fail-on",
        choices=("error", "warning"),
        default="error",
        help="lowest finding severity that exits 1 (default: error)",
    )
    return parser


def _run_audit(arguments: argparse.Namespace) -> int:
    fail_on = Severity(arguments.fail_on)
    try:
        result = audit_tree(arguments.root, require_sidecar=arguments.require_sidecar)
        write_report_bundle(result, arguments.out, fail_on=fail_on)
    except (OSError, ValueError) as error:
        print(f"sidecarsafe: {error}", file=sys.stderr)
        return 2

    blocked = is_blocked(result, fail_on)
    state = "BLOCKED" if blocked else "PASS"
    print(
        f"{state}: {len(result.groups)} group(s), "
        f"{result.error_count} error(s), {result.warning_count} warning(s)"
    )
    print(
        f"Unresolved sidecars: {len(result.unresolved_sidecars)}; "
        f"recognized files: {result.scanned_file_count}"
    )
    print(f"Reports: {arguments.out}")
    for filename in REPORT_FILENAMES:
        print(f"  {filename}")
    return 1 if blocked else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its stable process exit code."""

    parser = _build_parser()
    arguments = parser.parse_args(argv)
    if arguments.version:
        print(f"sidecarsafe {__version__}")
        return 0
    if arguments.command == "audit":
        return _run_audit(arguments)
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
