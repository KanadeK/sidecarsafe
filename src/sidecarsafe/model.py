"""Domain records for one SidecarSafe audit."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Severity(StrEnum):
    """Finding severity and default gate behavior."""

    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    """One stable, evidence-backed relationship problem."""

    code: str
    severity: Severity
    subject: str
    message: str
    related: tuple[str, ...] = ()


@dataclass(frozen=True)
class GroupMember:
    """One sidecar attached to a source photo."""

    path: str
    role: str
    relation: str
    version: int | None = None


@dataclass(frozen=True)
class FileGroup:
    """A source photo and every sidecar that must travel with it."""

    source: str
    members: tuple[GroupMember, ...]


@dataclass(frozen=True)
class AuditResult:
    """Complete deterministic result for one scanned tree."""

    schema_version: int
    scanned_file_count: int
    groups: tuple[FileGroup, ...]
    unresolved_sidecars: tuple[str, ...]
    findings: tuple[Finding, ...]

    @property
    def error_count(self) -> int:
        return sum(item.severity is Severity.ERROR for item in self.findings)

    @property
    def warning_count(self) -> int:
        return sum(item.severity is Severity.WARNING for item in self.findings)


def is_blocked(result: AuditResult, fail_on: Severity) -> bool:
    """Return the single authoritative gate state for an audit and policy."""

    return result.error_count > 0 or (
        fail_on is Severity.WARNING and result.warning_count > 0
    )
