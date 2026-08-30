"""Run every local gate required for a SidecarSafe release."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Mapping, Sequence
from importlib.metadata import requires
from pathlib import Path

from sidecarsafe import __version__

REPOSITORY = Path(__file__).resolve().parents[1]


class CheckError(RuntimeError):
    """A release gate did not complete successfully."""


def _run(
    label: str,
    command: list[str],
    *,
    timeout: float,
    expected_codes: tuple[int, ...] = (0,),
    cwd: Path = REPOSITORY,
    environment: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    print(f"==> {label}", flush=True)
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as error:
        raise CheckError(f"{label} timed out after {timeout:g} seconds") from error
    except OSError as error:
        raise CheckError(f"{label} could not start: {error}") from error

    if completed.stdout:
        print(completed.stdout, end="" if completed.stdout.endswith("\n") else "\n")
    if completed.stderr:
        print(
            completed.stderr,
            end="" if completed.stderr.endswith("\n") else "\n",
            file=sys.stderr,
        )
    if completed.returncode not in expected_codes:
        expected = ", ".join(str(code) for code in expected_codes)
        raise CheckError(
            f"{label} exited {completed.returncode}; expected one of: {expected}"
        )
    return completed


def _environment_tool(environment: Path, name: str) -> Path:
    if os.name == "nt":
        return environment / "Scripts" / f"{name}.exe"
    return environment / "bin" / name


def _assert_summary(report: Path, expected: dict[str, int]) -> None:
    inventory = json.loads((report / "inventory.json").read_text(encoding="utf-8"))
    if inventory["summary"] != expected:
        raise CheckError(
            f"installed-wheel audit summary was {inventory['summary']!r}, "
            f"expected {expected!r}"
        )


def run_checks() -> None:
    with tempfile.TemporaryDirectory(prefix="sidecarsafe-check-") as raw:
        workspace = Path(raw)
        check_environment = os.environ.copy()
        check_environment["COVERAGE_FILE"] = str(workspace / ".coverage")
        check_environment["PYTHONDONTWRITEBYTECODE"] = "1"

        _run(
            "tests and branch coverage",
            [
                sys.executable,
                "-m",
                "pytest",
                "--cov=sidecarsafe",
                "--cov-branch",
                "--cov-report=term-missing",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(workspace / "pytest"),
            ],
            timeout=240,
            environment=check_environment,
        )
        _run(
            "Ruff lint",
            [sys.executable, "-m", "ruff", "check", "--no-cache", "."],
            timeout=60,
        )
        _run(
            "Ruff formatting",
            [sys.executable, "-m", "ruff", "format", "--check", "--no-cache", "."],
            timeout=60,
        )
        _run(
            "strict mypy",
            [
                sys.executable,
                "-m",
                "mypy",
                "--cache-dir",
                str(workspace / "mypy"),
                "src",
                "tests",
                "scripts",
            ],
            timeout=120,
        )
        print("==> runtime dependency contract", flush=True)
        runtime_requirements = requires("sidecarsafe")
        if runtime_requirements is not None:
            raise CheckError(
                "package declares unexpected runtime dependencies: "
                + ", ".join(runtime_requirements)
            )
        print("No runtime dependencies declared.")

        release = workspace / "release"
        _run(
            "release asset build",
            [
                sys.executable,
                str(REPOSITORY / "scripts" / "build_release.py"),
                "--output",
                str(release),
            ],
            timeout=180,
        )

        isolated = workspace / "isolated"
        _run(
            "fresh virtual environment",
            [sys.executable, "-m", "venv", str(isolated)],
            timeout=120,
        )
        isolated_python = _environment_tool(isolated, "python")
        wheel = release / f"sidecarsafe-{__version__}-py3-none-any.whl"
        _run(
            "fresh wheel installation",
            [
                str(isolated_python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-deps",
                str(wheel),
            ],
            timeout=120,
        )
        installed_cli = _environment_tool(isolated, "sidecarsafe")
        version = _run(
            "installed CLI version",
            [str(installed_cli), "--version"],
            timeout=30,
        )
        expected_version = f"sidecarsafe {__version__}"
        if version.stdout.strip() != expected_version:
            raise CheckError(
                f"installed CLI returned {version.stdout.strip()!r}, "
                f"expected {expected_version!r}"
            )

        bundle = release / f"sidecarsafe-{__version__}-examples.zip"
        extracted = workspace / "examples"
        with zipfile.ZipFile(bundle) as archive:
            archive.extractall(extracted)
        bundle_root = extracted / f"sidecarsafe-{__version__}-examples"
        clean_report = workspace / "clean-report"
        clean = _run(
            "installed-wheel clean migration audit",
            [
                str(installed_cli),
                "audit",
                str(bundle_root / "clean-library"),
                "--out",
                str(clean_report),
            ],
            cwd=bundle_root,
            timeout=60,
        )
        if "PASS: 2 group(s), 0 error(s), 0 warning(s)" not in clean.stdout:
            raise CheckError("clean example did not report the expected pass result")
        _assert_summary(
            clean_report,
            {
                "errors": 0,
                "groups": 2,
                "recognized_files": 6,
                "unresolved_sidecars": 0,
                "warnings": 0,
            },
        )

        blocked_report = workspace / "blocked-report"
        blocked = _run(
            "installed-wheel blocked migration audit",
            [
                str(installed_cli),
                "audit",
                str(bundle_root / "blocked-library"),
                "--out",
                str(blocked_report),
            ],
            expected_codes=(1,),
            cwd=bundle_root,
            timeout=60,
        )
        if "BLOCKED: 5 group(s), 3 error(s), 2 warning(s)" not in blocked.stdout:
            raise CheckError("blocked example did not report the expected stop result")
        _assert_summary(
            blocked_report,
            {
                "errors": 3,
                "groups": 5,
                "recognized_files": 11,
                "unresolved_sidecars": 2,
                "warnings": 2,
            },
        )


def main(argv: Sequence[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    try:
        run_checks()
    except CheckError as error:
        print(f"check: {error}", file=sys.stderr)
        return 2

    print(f"All SidecarSafe {__version__} release gates passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
