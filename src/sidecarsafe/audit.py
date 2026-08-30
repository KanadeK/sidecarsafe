"""Inventory and pair loose photo sources with XMP and ACR sidecars."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from sidecarsafe.model import (
    AuditResult,
    FileGroup,
    Finding,
    GroupMember,
    Severity,
)
from sidecarsafe.xmp import XmpEvidence, XmpReadError, read_xmp_evidence

SCHEMA_VERSION = 1
SOURCE_EXTENSIONS = frozenset(
    {
        ".3fr",
        ".arw",
        ".avif",
        ".cr2",
        ".cr3",
        ".dng",
        ".erf",
        ".heic",
        ".heif",
        ".jpeg",
        ".jpg",
        ".kdc",
        ".mef",
        ".mos",
        ".mrw",
        ".nef",
        ".nrw",
        ".orf",
        ".pef",
        ".png",
        ".raf",
        ".raw",
        ".rw2",
        ".sr2",
        ".srf",
        ".srw",
        ".tif",
        ".tiff",
        ".webp",
    }
)
_DARKTABLE_DUPLICATE = re.compile(
    r"^(?P<stem>.+)_(?P<version>[0-9]+)(?P<extension>\.[^.]+)$"
)


def find_case_collisions(paths: Iterable[str]) -> tuple[tuple[str, ...], ...]:
    """Return path sets that collapse on a case-insensitive filesystem."""

    buckets: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        buckets[path.casefold()].append(path)
    return tuple(
        tuple(sorted(items)) for _, items in sorted(buckets.items()) if len(items) > 1
    )


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _stem_key(path: str) -> tuple[str, str]:
    parsed = Path(path)
    return parsed.parent.as_posix().casefold(), parsed.stem.casefold()


def _select_with_evidence(
    sidecar: str,
    candidates: tuple[str, ...],
    evidence: XmpEvidence | None,
) -> tuple[str | None, Finding | None]:
    if not candidates:
        return None, Finding(
            "SS001",
            Severity.ERROR,
            sidecar,
            "sidecar has no source photo under a documented naming rule",
        )

    selected = set(candidates)
    used_evidence = False
    if evidence is not None and evidence.extension_hint is not None:
        used_evidence = True
        selected = {
            item
            for item in selected
            if Path(item).suffix.lstrip(".").casefold() == evidence.extension_hint
        }
        if not selected:
            return None, Finding(
                "SS004",
                Severity.ERROR,
                sidecar,
                "XMP SidecarForExtension contradicts the available source files",
                candidates,
            )

    if evidence is not None and evidence.filename_hints:
        used_evidence = True
        filename_matches = {
            item
            for item in candidates
            if Path(item).name.casefold()
            in {hint.casefold() for hint in evidence.filename_hints}
        }
        if not filename_matches:
            return None, Finding(
                "SS004",
                Severity.ERROR,
                sidecar,
                "XMP RawFileName contradicts the available source files",
                candidates,
            )
        selected &= filename_matches
        if not selected:
            return None, Finding(
                "SS004",
                Severity.ERROR,
                sidecar,
                "XMP filename and extension evidence select different sources",
                candidates,
            )

    if len(selected) == 1:
        return next(iter(selected)), None
    if len(candidates) == 1 and not used_evidence:
        return candidates[0], None
    return None, Finding(
        "SS002",
        Severity.ERROR,
        sidecar,
        "sidecar matches multiple source photos and has no decisive XMP evidence",
        tuple(sorted(selected or candidates)),
    )


def audit_tree(root: Path, *, require_sidecar: bool = False) -> AuditResult:
    """Audit one directory without following or modifying user files."""

    if not root.is_dir():
        raise ValueError(f"audit root is not a directory: {root}")

    recognized: list[tuple[str, Path]] = []
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        relative = _relative(path, root)
        suffix = path.suffix.casefold()
        if suffix in SOURCE_EXTENSIONS or suffix in {".xmp", ".acr"}:
            recognized.append((relative, path))
    recognized.sort(key=lambda item: (item[0].casefold(), item[0]))

    sources = tuple(
        relative
        for relative, path in recognized
        if path.suffix.casefold() in SOURCE_EXTENSIONS
    )
    source_lookup: dict[str, list[str]] = defaultdict(list)
    stem_lookup: dict[tuple[str, str], list[str]] = defaultdict(list)
    for source in sources:
        source_lookup[source.casefold()].append(source)
        stem_lookup[_stem_key(source)].append(source)

    xmp_files = tuple(
        (relative, path)
        for relative, path in recognized
        if path.suffix.casefold() == ".xmp"
    )
    acr_files = tuple(
        relative for relative, path in recognized if path.suffix.casefold() == ".acr"
    )

    findings: list[Finding] = []
    members: dict[str, list[GroupMember]] = {source: [] for source in sources}
    unresolved: set[str] = set()

    for collision in find_case_collisions(relative for relative, _ in recognized):
        findings.append(
            Finding(
                "SS005",
                Severity.ERROR,
                collision[0],
                "paths collide on a case-insensitive destination filesystem",
                collision,
            )
        )

    for sidecar, absolute in xmp_files:
        evidence: XmpEvidence | None
        try:
            evidence = read_xmp_evidence(absolute)
        except XmpReadError as error:
            evidence = None
            findings.append(Finding("SS003", Severity.ERROR, sidecar, str(error)))

        target_without_xmp = sidecar[:-4]
        direct = tuple(source_lookup.get(target_without_xmp.casefold(), ()))
        relation = "darktable-primary"
        version: int | None = None
        candidates = direct
        if not candidates:
            target_name = Path(target_without_xmp).name
            duplicate = _DARKTABLE_DUPLICATE.match(target_name)
            if duplicate:
                source_name = duplicate.group("stem") + duplicate.group("extension")
                source_path = (Path(sidecar).parent / source_name).as_posix()
                candidates = tuple(source_lookup.get(source_path.casefold(), ()))
                if candidates:
                    relation = "darktable-duplicate"
                    version = int(duplicate.group("version"))

        if not candidates:
            candidates = tuple(stem_lookup.get(_stem_key(sidecar), ()))
            relation = "lightroom-xmp"

        selected, finding = _select_with_evidence(sidecar, candidates, evidence)
        if finding is not None:
            findings.append(finding)
        if selected is None:
            unresolved.add(sidecar)
            continue
        members[selected].append(GroupMember(sidecar, "xmp", relation, version))

    for sidecar in acr_files:
        target_without_acr = sidecar[:-4]
        candidates = tuple(source_lookup.get(target_without_acr.casefold(), ()))
        if not candidates:
            candidates = tuple(stem_lookup.get(_stem_key(sidecar), ()))

        with_xmp = tuple(
            source
            for source in candidates
            if any(member.role == "xmp" for member in members[source])
        )
        if len(with_xmp) == 1:
            candidates = with_xmp

        selected, finding = _select_with_evidence(sidecar, candidates, None)
        if finding is not None:
            findings.append(finding)
        if selected is None:
            unresolved.add(sidecar)
            continue
        members[selected].append(GroupMember(sidecar, "acr", "lightroom-acr"))

    for source in sources:
        source_members = members[source]
        primary_xmp = sorted(
            item.path
            for item in source_members
            if item.relation in {"darktable-primary", "lightroom-xmp"}
        )
        if len(primary_xmp) > 1:
            findings.append(
                Finding(
                    "SS006",
                    Severity.WARNING,
                    source,
                    "source has multiple primary XMP sidecars "
                    "from competing conventions",
                    tuple(primary_xmp),
                )
            )

        has_acr = any(item.role == "acr" for item in source_members)
        has_xmp = any(item.role == "xmp" for item in source_members)
        if has_acr and not has_xmp:
            findings.append(
                Finding(
                    "SS007",
                    Severity.WARNING,
                    source,
                    "ACR companion is present without a paired XMP sidecar",
                    tuple(item.path for item in source_members if item.role == "acr"),
                )
            )
        if require_sidecar and not source_members:
            findings.append(
                Finding(
                    "SS008",
                    Severity.ERROR,
                    source,
                    "source photo has no recognized sidecar",
                )
            )

    groups = tuple(
        FileGroup(
            source,
            tuple(
                sorted(
                    source_members,
                    key=lambda item: (item.path.casefold(), item.path),
                )
            ),
        )
        for source, source_members in sorted(
            members.items(), key=lambda item: (item[0].casefold(), item[0])
        )
    )
    ordered_findings = tuple(
        sorted(
            findings,
            key=lambda item: (
                item.subject.casefold(),
                item.code,
                item.related,
            ),
        )
    )
    return AuditResult(
        schema_version=SCHEMA_VERSION,
        scanned_file_count=len(recognized),
        groups=groups,
        unresolved_sidecars=tuple(sorted(unresolved)),
        findings=ordered_findings,
    )
