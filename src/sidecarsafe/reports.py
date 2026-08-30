"""Deterministic machine and human reports for SidecarSafe audits."""

from __future__ import annotations

import csv
import html
import io
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from sidecarsafe.model import AuditResult, FileGroup, Finding, Severity, is_blocked

REPORT_FILENAMES = (
    "inventory.json",
    "groups.csv",
    "copy-together.txt",
    "report.html",
)


def _finding_dict(finding: Finding) -> dict[str, Any]:
    return {
        "code": finding.code,
        "severity": finding.severity.value,
        "subject": finding.subject,
        "message": finding.message,
        "related": list(finding.related),
    }


def _group_dict(index: int, group: FileGroup) -> dict[str, Any]:
    return {
        "id": f"group-{index:03d}",
        "source": group.source,
        "members": [
            {
                "path": member.path,
                "role": member.role,
                "relation": member.relation,
                "version": member.version,
            }
            for member in group.members
        ],
    }


def result_document(
    result: AuditResult, *, fail_on: Severity = Severity.ERROR
) -> dict[str, Any]:
    """Create the versioned JSON-compatible report document."""

    return {
        "schema": "sidecarsafe-audit",
        "schema_version": result.schema_version,
        "policy": {
            "fail_on": fail_on.value,
            "blocked": is_blocked(result, fail_on),
        },
        "summary": {
            "recognized_files": result.scanned_file_count,
            "groups": len(result.groups),
            "unresolved_sidecars": len(result.unresolved_sidecars),
            "errors": result.error_count,
            "warnings": result.warning_count,
        },
        "groups": [
            _group_dict(index, group)
            for index, group in enumerate(result.groups, start=1)
        ],
        "unresolved_sidecars": list(result.unresolved_sidecars),
        "findings": [_finding_dict(finding) for finding in result.findings],
    }


def _inventory_text(result: AuditResult, fail_on: Severity) -> str:
    return (
        json.dumps(
            result_document(result, fail_on=fail_on),
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


def _spreadsheet_safe_path(value: str) -> str:
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _groups_csv(result: AuditResult) -> str:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["group_id", "source", "path", "role", "relation", "version"])
    for index, group in enumerate(result.groups, start=1):
        group_id = f"group-{index:03d}"
        safe_source = _spreadsheet_safe_path(group.source)
        writer.writerow([group_id, safe_source, safe_source, "source", "source", ""])
        for member in group.members:
            writer.writerow(
                [
                    group_id,
                    safe_source,
                    _spreadsheet_safe_path(member.path),
                    member.role,
                    member.relation,
                    "" if member.version is None else member.version,
                ]
            )
    return stream.getvalue()


def _copy_together_text(result: AuditResult) -> str:
    lines = ["SidecarSafe copy-together groups", ""]
    for index, group in enumerate(result.groups, start=1):
        lines.append(f"group-{index:03d}")
        lines.append(f"  {'source':<7} {group.source}")
        for member in group.members:
            lines.append(f"  {member.role:<7} {member.path}")
        lines.append("")
    if result.unresolved_sidecars:
        lines.append("Unresolved sidecars (do not migrate as a trusted family)")
        lines.extend(f"  unresolved {path}" for path in result.unresolved_sidecars)
        lines.append("")
    return "\n".join(lines)


def _finding_html(finding: Finding) -> str:
    related = ""
    if finding.related:
        items = "".join(f"<li>{html.escape(path)}</li>" for path in finding.related)
        related = f"<ul>{items}</ul>"
    return (
        f'<article class="finding {finding.severity.value}">'
        f"<h3>{html.escape(finding.code)} · {html.escape(finding.subject)}</h3>"
        f"<p>{html.escape(finding.message)}</p>{related}</article>"
    )


def _group_html(index: int, group: FileGroup) -> str:
    rows = [
        f"<tr><td>source</td><td>source</td><td>{html.escape(group.source)}</td></tr>"
    ]
    rows.extend(
        "<tr>"
        f"<td>{html.escape(member.role)}</td>"
        f"<td>{html.escape(member.relation)}</td>"
        f"<td>{html.escape(member.path)}</td>"
        "</tr>"
        for member in group.members
    )
    return (
        f"<section><h3>group-{index:03d}</h3>"
        "<table><thead><tr><th>Role</th><th>Relation</th><th>Path</th></tr>"
        f"</thead><tbody>{''.join(rows)}</tbody></table></section>"
    )


def _report_html(result: AuditResult, fail_on: Severity) -> str:
    state = "BLOCKED" if is_blocked(result, fail_on) else "PASS"
    findings = "".join(_finding_html(item) for item in result.findings)
    if not findings:
        findings = "<p>No findings.</p>"
    groups = "".join(
        _group_html(index, group) for index, group in enumerate(result.groups, start=1)
    )
    unresolved = "".join(
        f"<li>{html.escape(path)}</li>" for path in result.unresolved_sidecars
    )
    unresolved_section = (
        f"<h2>Unresolved sidecars</h2><ul>{unresolved}</ul>" if unresolved else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SidecarSafe audit</title>
<style>
:root {{ color-scheme: light dark; font-family: ui-sans-serif, system-ui, sans-serif; }}
body {{ max-width: 72rem; margin: 0 auto; padding: 2rem; line-height: 1.5; }}
.summary {{ display: flex; gap: 1rem; flex-wrap: wrap; padding: 1rem;
  border: 2px solid; }}
table {{ width: 100%; border-collapse: collapse; margin-bottom: 1.5rem; }}
th, td {{ text-align: left; vertical-align: top; padding: .45rem;
  border-bottom: 1px solid #8886; }}
.finding {{ border-left: .35rem solid #d97706; padding: .2rem 1rem; margin: 1rem 0; }}
.finding.error {{ border-color: #dc2626; }}
code {{ overflow-wrap: anywhere; }}
</style>
</head>
<body>
<header><p>Read-only XMP/ACR migration evidence</p><h1>{state}</h1></header>
<div class="summary">
<span>{len(result.groups)} group(s)</span><span>{result.error_count} error(s)</span>
<span>{result.warning_count} warning(s)</span>
<span>{len(result.unresolved_sidecars)} unresolved sidecar(s)</span>
</div>
<h2>Findings</h2>{findings}
{unresolved_section}
<h2>Copy-together groups</h2>{groups}
</body>
</html>
"""


def write_report_bundle(
    result: AuditResult,
    output: Path,
    *,
    fail_on: Severity = Severity.ERROR,
) -> None:
    """Publish all reports together and refuse an existing destination."""

    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))
    published = False
    try:
        (temporary / "inventory.json").write_text(
            _inventory_text(result, fail_on), encoding="utf-8", newline=""
        )
        (temporary / "groups.csv").write_text(
            _groups_csv(result), encoding="utf-8", newline=""
        )
        (temporary / "copy-together.txt").write_text(
            _copy_together_text(result), encoding="utf-8", newline=""
        )
        (temporary / "report.html").write_text(
            _report_html(result, fail_on), encoding="utf-8", newline=""
        )
        temporary.replace(output)
        published = True
    finally:
        if not published and temporary.exists():
            shutil.rmtree(temporary)
