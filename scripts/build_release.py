"""Build the complete SidecarSafe release asset set."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Iterable, Sequence
from pathlib import Path

from sidecarsafe import __version__

REPOSITORY = Path(__file__).resolve().parents[1]
EXAMPLE_ROOT = REPOSITORY / "examples"
EXAMPLE_INPUTS = (
    EXAMPLE_ROOT / "README.md",
    EXAMPLE_ROOT / "clean-library",
    EXAMPLE_ROOT / "blocked-library",
)
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


class ReleaseBuildError(RuntimeError):
    """A release asset could not be built or verified."""


def _build_distributions(destination: Path) -> None:
    try:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "build",
                "--no-isolation",
                "--outdir",
                str(destination),
            ],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as error:
        raise ReleaseBuildError("package build timed out after 120 seconds") from error
    except OSError as error:
        raise ReleaseBuildError(f"could not start package build: {error}") from error

    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise ReleaseBuildError(
            f"package build exited {completed.returncode}: {detail}"
        )


def _example_files() -> list[Path]:
    files: list[Path] = []
    for source in EXAMPLE_INPUTS:
        if source.is_file():
            files.append(source)
        else:
            files.extend(path for path in source.rglob("*") if path.is_file())
    return sorted(files, key=lambda path: path.relative_to(EXAMPLE_ROOT).as_posix())


def create_examples_archive(destination: Path) -> None:
    """Write a deterministic archive containing the runnable example libraries."""

    prefix = Path(f"sidecarsafe-{__version__}-examples")
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source in _example_files():
            relative = source.relative_to(EXAMPLE_ROOT)
            info = zipfile.ZipInfo((prefix / relative).as_posix(), ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_checksums(payloads: Iterable[Path], destination: Path) -> None:
    """Write GNU-compatible SHA-256 lines ordered by payload filename."""

    checksum_text = "".join(
        f"{_sha256(path)}  {path.name}\n"
        for path in sorted(payloads, key=lambda path: path.name)
    )
    destination.write_text(checksum_text, encoding="utf-8")


def build_release(output: Path) -> None:
    """Build distributions, examples, and checksums into a new directory."""

    if output.exists() or output.is_symlink():
        raise ReleaseBuildError(f"output directory already exists: {output}")
    if not output.parent.is_dir():
        raise ReleaseBuildError(
            f"output parent directory does not exist: {output.parent}"
        )

    with tempfile.TemporaryDirectory(
        prefix=".sidecarsafe-release-", dir=output.parent
    ) as raw:
        staging = Path(raw) / "release"
        staging.mkdir()
        _build_distributions(staging)

        wheel = staging / f"sidecarsafe-{__version__}-py3-none-any.whl"
        source = staging / f"sidecarsafe-{__version__}.tar.gz"
        for distribution in (wheel, source):
            if not distribution.is_file():
                raise ReleaseBuildError(
                    f"package build did not produce expected asset: {distribution.name}"
                )

        examples = staging / f"sidecarsafe-{__version__}-examples.zip"
        create_examples_archive(examples)
        payloads = (wheel, source, examples)
        write_checksums(payloads, staging / "SHA256SUMS.txt")
        staging.replace(output)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    namespace = parser.parse_args(argv)
    try:
        build_release(namespace.output)
    except (ReleaseBuildError, OSError) as error:
        print(f"build_release: {error}", file=sys.stderr)
        return 2

    print(
        f"Built SidecarSafe {__version__} release assets in "
        f"{namespace.output.resolve()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
