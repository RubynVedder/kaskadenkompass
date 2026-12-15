"""Nachweis-Entwurf renderer (Markdown, section 6.4 + template layer 7).

This is the main deliverable for the resilience plan. The outline comes from an
exchangeable template file (section 7); the code must not hard-wire any outline
except the default. Each measure is rendered section by section in the order the
template defines.
"""

from __future__ import annotations

import json
import os

from .engine import EngineResult, fmt_time
from .model import Model

NACHWEIS_HINWEIS = ("Modellrechnung. Ergebnisse ersetzen keine Risikoanalyse. "
                    "Vor Verwendung durch den Betreiber fachlich pruefen.")

# Grenze (Arbeitsanweisung Punkt 5): das Werkzeug misst keine echten Kaskaden.
NACHWEIS_GRENZE = ("Das Werkzeug misst keine echten Kaskaden. Externe "
                   "Ausfallquellen validieren nur Zeitpunkt und Dauer der "
                   "Ausfaelle; Puffer, Dienste, Abhaengigkeiten und "
                   "Kipp-Schwellen bleiben synthetisch.")

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")

# How to fill the standard section keys. The template provides the ORDER and the
# HEADINGS; this map only says what content a known key gets. Unknown keys are
# rendered with their heading and a placeholder note, so a new template cannot
# silently drop content.
_KNOWN_KEYS = {"massnahme", "erwaegungen", "risikobezug", "szenarien"}


def load_template(name_or_path: str) -> dict:
    """Load a template by name ('default' -> bundled file) or by path."""
    if name_or_path == "default" or (not os.path.sep in name_or_path
                                     and not name_or_path.endswith(".json")):
        path = os.path.join(TEMPLATES_DIR, name_or_path + ".json")
    else:
        path = name_or_path
    with open(path, "r", encoding="utf-8") as handle:
        template = json.load(handle)
    if not isinstance(template, dict) or "sections" not in template:
        raise ValueError(f"Vorlage '{name_or_path}' hat kein Feld 'sections'.")
    return template


_fmt = fmt_time


def _section_body(key: str, measure, result: EngineResult, model: Model) -> str:
    if key == "massnahme":
        return (f"- Titel: {measure.title}\n"
                f"- ID: {measure.id}\n"
                f"- Wirkzeitpunkt (effective_at): {_fmt(measure.effective_at)}")
    if key == "erwaegungen":
        # rationale is taken over verbatim (section 6.4)
        return measure.rationale if measure.rationale.strip() \
            else "_(keine Erwaegungen angegeben)_"
    if key == "risikobezug":
        return (f"Bezug zur Risikoanalyse: {measure.risk_analysis_ref}"
                if measure.risk_analysis_ref.strip()
                else "_(kein Bezug zur Risikoanalyse angegeben)_")
    if key == "szenarien":
        lines = []
        mr = next((m for m in result.measures if m.id == measure.id), None)
        for scid in measure.addresses_scenarios:
            sc = next((s for s in model.scenarios if s.id == scid), None)
            title = sc.title if sc else "?"
            lines.append(f"- Szenario {scid}: {title}")
        if mr:
            if mr.affected_processes:
                for pid in mr.affected_processes:
                    pr = result.process_by_id.get(pid)
                    if pr:
                        lines.append(
                            f"  - Prozess {pid}: erster Blockierungszeitpunkt "
                            f"{_fmt(pr.first_tipping_point)}, erster physischer "
                            f"Kipppunkt {_fmt(pr.first_physical_tipping)}")
            status = "rechtzeitig" if mr.timely else "verspaetet"
            lines.append(f"- Bewertung: {status} "
                         f"(Frist {_fmt(mr.deadline)}).")
        return "\n".join(lines) if lines else "_(keine Szenarien zugeordnet)_"
    return "_(Abschnitt durch Vorlage definiert, kein Standardinhalt)_"


def render(result: EngineResult, template: dict) -> str:
    model = result.model
    lines: list[str] = []
    title = template.get("title", "Resilienzplan-Entwurf")
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"> {NACHWEIS_HINWEIS}")
    lines.append("")
    lines.append(f"> {NACHWEIS_GRENZE}")
    lines.append("")
    if model.meta.synthetic:
        lines.append("**SYNTHETISCHE DATEN**")
        lines.append("")
    lines.append(f"Standort: {model.meta.name}  ")
    lines.append(f"Zeiteinheit: {model.meta.unit_time}  ")
    lines.append(f"Vorlage: {template.get('name', 'default')} (Entwurf, nicht "
                 f"juristisch geprueft)")
    lines.append("")

    sections = template.get("sections", [])
    if not model.measures:
        lines.append("_Keine Massnahmen vorhanden._")

    for measure in model.measures:
        lines.append(f"## Massnahme {measure.id}")
        lines.append("")
        for section in sections:
            key = section.get("key", "")
            heading = section.get("heading", key)
            lines.append(f"### {heading}")
            lines.append("")
            lines.append(_section_body(key, measure, result, model))
            lines.append("")
        lines.append(f"> {NACHWEIS_HINWEIS}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
