"""Gap report (Lueckenbericht, section 6.5).

Detected gaps and their severities:
  - measure without rationale or risk_analysis_ref        -> "fehlt"
  - measure acting after a referred process's block time  -> "verspaetet"
  - process with no measure before first_tipping_point    -> "ungedeckt"
  - scenario without any measure                          -> "Hinweis"
  - service depending on a factor without a measure       -> "Hinweis"
"""

from __future__ import annotations

from dataclasses import dataclass

from .engine import EngineResult, fmt_time
from .model import Model

SEVERITY_FEHLT = "fehlt"
SEVERITY_VERSPAETET = "verspaetet"
SEVERITY_UNGEDECKT = "ungedeckt"
SEVERITY_HINWEIS = "Hinweis"

# stable ordering for the report
_SEVERITY_ORDER = {
    SEVERITY_UNGEDECKT: 0,
    SEVERITY_VERSPAETET: 1,
    SEVERITY_FEHLT: 2,
    SEVERITY_HINWEIS: 3,
}


@dataclass
class Gap:
    id: str          # id of the offending measure / process / scenario / service
    severity: str
    reason: str


_fmt = fmt_time


def detect_gaps(model: Model, result: EngineResult) -> list[Gap]:
    gaps: list[Gap] = []

    scenario_by_id = {sc.id: sc for sc in model.scenarios}
    outage_by_id = {o.id: o for o in model.outages}
    process_by_id = result.process_by_id

    # which factors are covered by at least one measure?
    covered_factors: set[str] = set()
    scenarios_with_measure: set[str] = set()
    for m in model.measures:
        for scid in m.addresses_scenarios:
            scenarios_with_measure.add(scid)
            sc = scenario_by_id.get(scid)
            if not sc:
                continue
            for oid in sc.outage_ids:
                o = outage_by_id.get(oid)
                if o:
                    covered_factors.add(o.factor)

    # 1) measure completeness -> "fehlt"
    for m in model.measures:
        missing = []
        if not m.rationale.strip():
            missing.append("rationale")
        if not m.risk_analysis_ref.strip():
            missing.append("risk_analysis_ref")
        if missing:
            gaps.append(Gap(
                id=m.id, severity=SEVERITY_FEHLT,
                reason=("Massnahme '" + m.id + "' ohne "
                        + " und ohne ".join(missing) + ".")))

    # 2) measures acting too late -> "verspaetet"
    for mr in result.measures:
        if not mr.timely and mr.deadline is not None:
            gaps.append(Gap(
                id=mr.id, severity=SEVERITY_VERSPAETET,
                reason=("Massnahme '" + mr.id + "' wirkt bei "
                        + _fmt(mr.effective_at)
                        + ", aber ein betroffener Prozess ist bereits bei "
                        + _fmt(mr.deadline) + " blockiert.")))

    # 2b) measures without any affected process -> "Hinweis" (5.9)
    for mr in result.measures:
        if not mr.affected_processes:
            gaps.append(Gap(
                id=mr.id, severity=SEVERITY_HINWEIS,
                reason=("Massnahme '" + mr.id + "' bezieht sich auf keinen "
                        "betroffenen Prozess.")))

    # 3) processes without a timely covering measure -> "ungedeckt"
    #    A process is covered if some measure addresses a scenario affecting it
    #    and acts no later than its first_tipping_point.
    covered_processes: set[str] = set()
    for mr in result.measures:
        if mr.deadline is None:
            # no affected process blocks -> nothing to cover
            continue
        for pid in mr.affected_processes:
            pr = process_by_id.get(pid)
            if pr and pr.first_tipping_point is not None \
                    and mr.effective_at <= pr.first_tipping_point:
                covered_processes.add(pid)
    for pr in result.processes:
        if pr.first_tipping_point is None:
            continue  # never blocked -> no deadline to miss
        if pr.id not in covered_processes:
            gaps.append(Gap(
                id=pr.id, severity=SEVERITY_UNGEDECKT,
                reason=("Prozess '" + pr.id
                        + "' ist bei " + _fmt(pr.first_tipping_point)
                        + " blockiert, aber keine Massnahme wirkt rechtzeitig.")))

    # 4) scenarios without any measure -> "Hinweis"
    for sc in model.scenarios:
        if sc.id not in scenarios_with_measure:
            gaps.append(Gap(
                id=sc.id, severity=SEVERITY_HINWEIS,
                reason=("Szenario '" + sc.id
                        + "' hat keine zugeordnete Massnahme.")))

    # 5) services depending on an uncovered factor -> "Hinweis"
    for s in model.services:
        uncovered = [f for f in s.depends_on_factors if f not in covered_factors]
        if uncovered:
            gaps.append(Gap(
                id=s.id, severity=SEVERITY_HINWEIS,
                reason=("Dienst '" + s.id + "' haengt von Faktor(en) "
                        + ", ".join(sorted(uncovered))
                        + " ohne Massnahme ab.")))

    gaps.sort(key=lambda g: (_SEVERITY_ORDER.get(g.severity, 9), g.id))
    return gaps
