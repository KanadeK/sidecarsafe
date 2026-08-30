import hashlib
import zipfile
from importlib.metadata import requires
from pathlib import Path

from scripts.build_release import create_examples_archive, write_checksums
from sidecarsafe import __version__


def test_package_contract_has_no_runtime_dependencies() -> None:
    assert requires("sidecarsafe") is None


def test_example_archive_is_portable_and_contains_only_runnable_fixtures(
    tmp_path: Path,
) -> None:
    destination = tmp_path / "examples.zip"

    create_examples_archive(destination)

    prefix = f"sidecarsafe-{__version__}-examples/"
    with zipfile.ZipFile(destination) as archive:
        members = archive.infolist()

    names = [member.filename for member in members]
    assert names == sorted(names)
    assert f"{prefix}README.md" in names
    assert f"{prefix}clean-library/lightroom/PORTRAIT.ARW" in names
    assert f"{prefix}blocked-library/LOST.xmp" in names
    assert all("reference-" not in name for name in names)
    assert all("\\" not in name for name in names)
    assert all(member.date_time == (1980, 1, 1, 0, 0, 0) for member in members)


def test_checksum_manifest_matches_payloads_in_filename_order(tmp_path: Path) -> None:
    alpha = tmp_path / "alpha.txt"
    beta = tmp_path / "beta.txt"
    alpha.write_bytes(b"alpha")
    beta.write_bytes(b"beta")
    manifest = tmp_path / "SHA256SUMS.txt"

    write_checksums((beta, alpha), manifest)

    assert manifest.read_text(encoding="utf-8") == (
        f"{hashlib.sha256(b'alpha').hexdigest()}  alpha.txt\n"
        f"{hashlib.sha256(b'beta').hexdigest()}  beta.txt\n"
    )
