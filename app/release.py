"""Release domain: validation, reference normalization and calendar math.

Public seam: pure functions returning plain dicts/lists so they can be
tested without HTTP or storage.
"""

from __future__ import annotations

import datetime as _dt
import re
from urllib.parse import urlparse

JIRA_HOSTS = ("jira.svc.redhat.com", "redhat.atlassian.net")

_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")

# Supported Jira reference prefixes. Only these are interpreted as Jira
# sources; anything else is rejected as an unknown source.
JIRA_PREFIXES = ("OCPSTRAT", "OCPBUGS", "OSDID", "OSDOCS", "CNTRLPLANE", "OSPRM", "OSPS")

# Milestones, in display order. Branch Cut is the initial deadline.
MILESTONES = ("branch_cut", "feature_freeze", "code_freeze")


def _parse_date(value: str, field: str, errors: list) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        parsed = _dt.date.fromisoformat(value)
    except ValueError:
        errors.append({"field": field, "message": "Fecha no válida (formato AAAA-MM-DD)"})
        return None
    return parsed.isoformat()


def normalize_reference(raw: str) -> tuple[str | None, str | None]:
    """Normalize a raw Jira reference to (key, canonical_url).

    Returns (None, error_message) when the reference is not from a supported
    source or has an invalid format.
    """
    text = (raw or "").strip()
    if not text:
        return None, "Referencia vacía"
    if "://" in text:
        parsed = urlparse(text if "://" in text else "http://" + text)
        host = (parsed.hostname or "").lower()
        if not any(host == h or host.endswith("." + h) for h in JIRA_HOSTS):
            return None, "Fuente no admitida: solo se aceptan referencias de Jira admitidas"
        # /browse/<KEY>
        match = re.search(r"/browse/([A-Z][A-Z0-9]+-\d+)$", parsed.path.rstrip("/"))
        if not match:
            return None, "Formato de URL no reconocido (se espera /browse/CLAVE)"
        key = match.group(1)
    else:
        key = text.upper()
        if not _KEY_RE.match(key):
            return None, "Formato de clave no válido (se espera PREFIJO-NÚMERO)"
        if not any(key.startswith(p + "-") for p in JIRA_PREFIXES):
            return None, "Fuente no admitida: el prefijo de la clave no es un proyecto Jira reconocido"
    return key, f"https://{JIRA_HOSTS[0]}/browse/{key}"


def validate_release(name: str, branch_cut: str, feature_freeze: str,
                     code_freeze: str, references: list[str]) -> dict:
    """Validate form fields.

    Returns {"errors": [...], "value": {...} | None}. Errors carry a `field`
    so the UI can render them next to the corresponding control.
    """
    errors: list[dict] = []
    name = (name or "").strip()
    if not name:
        errors.append({"field": "name", "message": "El nombre o la versión de la release es obligatorio"})

    bc = _parse_date(branch_cut, "branch_cut", errors)
    if bc is None and (branch_cut or "").strip() == "":
        errors.append({"field": "branch_cut",
                       "message": "La fecha de Branch Cut es obligatoria"})
    ff = _parse_date(feature_freeze, "feature_freeze", errors)
    cf = _parse_date(code_freeze, "code_freeze", errors)

    refs: dict[str, str] = {}
    for raw in references or []:
        key, url = normalize_reference(raw)
        if key is None:
            errors.append({"field": "references", "message": url or "Referencia no válida"})
            continue
        if key not in refs:
            refs[key] = url  # equivalent references normalize to one entry

    if not refs and not errors:
        errors.append({"field": "references",
                       "message": "Añade al menos una referencia OCPSTRAT"})

    if errors:
        return {"errors": errors, "value": None}
    return {
        "errors": [],
        "value": {
            "name": name,
            "branch_cut": bc,
            "feature_freeze": ff,
            "code_freeze": cf,
            "references": [{"key": k, "url": u} for k, u in refs.items()],
        },
    }


def _milestone_rows(release: dict) -> list[dict]:
    rows = []
    for field, label in (("branch_cut", "Branch Cut"),
                         ("feature_freeze", "Feature Freeze"),
                         ("code_freeze", "Code Freeze")):
        value = release.get(field)
        if value:
            rows.append({"field": field, "label": label, "date": value, "source": "manual"})
    rows.sort(key=lambda r: r["date"])
    return rows


def project_header(release: dict, today: str | None = None) -> dict:
    """Compute header data: deadline, next milestone, days, overdue flags.

    No future milestones are invented; only configured dates are used.
    """
    today = today or _dt.date.today().isoformat()
    rows = _milestone_rows(release)
    deadline = release.get("branch_cut")
    next_milestone = None
    if rows:
        for row in rows:
            if row["date"] >= today:
                next_milestone = row
                break
        if next_milestone is None:
            next_milestone = rows[0]  # all overdue: nearest still shown
    header = {
        "release": release.get("name"),
        "branch_cut": deadline,
        "deadline": deadline,
        "next_milestone": next_milestone,
        "milestones": rows,
        "days_remaining": None,
        "overdue": False,
        "source": "manual",
    }
    if deadline:
        days = (_dt.date.fromisoformat(deadline) - _dt.date.fromisoformat(today)).days
        header["days_remaining"] = days
        header["overdue"] = days < 0
    return header
