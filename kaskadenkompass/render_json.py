"""JSON renderer (section 6.2).

The JSON output is the versioned interface for a later, optional connection to
KRITIS-CRS (section 9). It carries a fixed schema and the disclaimer text from
section 1 verbatim.
"""

from __future__ import annotations

import json

from . import DISCLAIMER
from .engine import EngineResult, criticality_sort_key
from .gaps import Gap
from .rules import SCHEMA_VERSION


def _num(value):
    """5.10: finite numbers are rounded to two decimals; an infinite/None value
    (never reached) is rendered as the string 'nie'."""
    if value is None:
        return "nie"
    return round(value, 2)


def build_json_object(result: EngineResult, gaps: list[Gap]) -> dict:
    model = result.model
    meta = model.meta

    factors = [
        {
            "id": fr.id,
            "kind": fr.kind,
            "has_outage": fr.has_outage,
            "tip_time": _num(fr.tip_time),
            "outage_start": _num(fr.outage_start),
            "outage_end": _num(fr.outage_end),
        }
        for fr in result.factors
    ]

    services = [
        {
            "id": sr.id,
            "criticality": sr.criticality,
            "fail_time": _num(sr.fail_time),
            "root_factor": sr.root_factor,
        }
        for sr in sorted(result.services,
                         key=lambda s: (criticality_sort_key(s.criticality), s.id))
    ]

    processes = [
        {
            "id": pr.id,
            "criticality": pr.criticality,
            "sla_minutes": _num(pr.sla_minutes),
            "first_tipping_point": _num(pr.first_tipping_point),
            "first_physical_tipping": _num(pr.first_physical_tipping),
            "root_factor": pr.root_factor,
        }
        for pr in sorted(result.processes,
                         key=lambda p: (criticality_sort_key(p.criticality), p.id))
    ]

    measures = [
        {
            "id": mr.id,
            "title": mr.title,
            "effective_at": _num(mr.effective_at),
            "timely": mr.timely,
            "deadline": _num(mr.deadline),
            "affected_processes": mr.affected_processes,
        }
        for mr in sorted(result.measures, key=lambda m: m.id)
    ]

    gaps_out = [
        {"id": g.id, "severity": g.severity, "reason": g.reason}
        for g in gaps
    ]

    return {
        "schema_version": SCHEMA_VERSION,
        "disclaimer": DISCLAIMER,
        "meta": {
            "name": meta.name,
            "synthetic": meta.synthetic,
            "unit_time": meta.unit_time,
            "note": meta.note,
            "sources": meta.sources,
        },
        "horizon": _num(result.horizon),
        "factors": factors,
        "services": services,
        "processes": processes,
        "measures": measures,
        "gaps": gaps_out,
    }


def render(result: EngineResult, gaps: list[Gap]) -> str:
    obj = build_json_object(result, gaps)
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
