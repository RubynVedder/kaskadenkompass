"""Computation engine for Kaskadenkompass (section 5 of the Arbeitsanweisung).

The rules here are authoritative per section 15: if code and section 5 disagree,
section 5 wins. Each rule below names the sub-section it implements.

All times are in the unit given by meta.unit_time. Tipping is irreversible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .model import CRITICALITY_ORDER, Factor, Model, Outage

INF = math.inf


@dataclass
class FactorResult:
    id: str
    kind: str
    has_outage: bool
    tip_time: float | None          # None = never tips (no outage)
    outage_start: float | None
    outage_end: float | None


@dataclass
class ServiceResult:
    id: str
    criticality: str
    fail_time: float | None         # effective failure time incl. grace
    root_factor: str | None         # factor that triggered the failure (5.7)


@dataclass
class ProcessResult:
    id: str
    criticality: str
    sla_minutes: float
    first_tipping_point: float | None     # first time the process is blocked
    first_physical_tipping: float | None  # first time a direct factor tips
    root_factor: str | None


@dataclass
class MeasureResult:
    id: str
    title: str
    effective_at: float
    timely: bool
    deadline: float | None          # earliest block time of affected processes
    affected_processes: list[str] = field(default_factory=list)


@dataclass
class EngineResult:
    model: Model
    factors: list[FactorResult]
    services: list[ServiceResult]
    processes: list[ProcessResult]
    measures: list[MeasureResult]
    horizon: float
    factor_by_id: dict[str, FactorResult] = field(default_factory=dict)
    service_by_id: dict[str, ServiceResult] = field(default_factory=dict)
    process_by_id: dict[str, ProcessResult] = field(default_factory=dict)


# --- 5.1 / 5.2 / 5.4: factor tipping time -----------------------------------

def factor_tip_time(factor: Factor, outage: Outage | None) -> float | None:
    """Time at which a factor tips, or None if it never tips.

    5.1 buffer:  T(f) = start + (1 - min_physical_ratio) * initial / burn_rate
    5.2 thermal: t_rise = start + max_rise / rise_rate
    5.4 a buffer tips once the ratio R(t) reaches or falls below
        min_physical_ratio. With min_physical_ratio == 0 this is the moment of
        full depletion. min_physical_ratio applies to buffers only.
    5.1/5.2 interval end: if the threshold is not reached by the end of the
        outage interval, supply is restored first and the factor never tips
        (None). Rate 0 likewise never tips.
    5.3 irreversibility is a property of how the result is used downstream: a
        tip_time, once set, is never cleared.
    """
    if outage is None:
        return None
    start, end = outage.start, outage.end
    if factor.kind == "buffer":
        mpr = factor.min_physical_ratio
        capacity = factor.initial if factor.initial is not None else 0.0
        rate = factor.burn_rate if factor.burn_rate is not None else 0.0
    else:  # thermal: max_rise against rise_rate, no min_physical_ratio
        mpr = 0.0
        capacity = factor.max_rise if factor.max_rise is not None else 0.0
        rate = factor.rise_rate if factor.rise_rate is not None else 0.0

    if rate <= 0:
        return None  # never depletes / never heats up
    t_phys = max(start, start + capacity * (1.0 - mpr) / rate)
    if t_phys <= end:
        return t_phys
    return None  # outage ends before the threshold is reached: survives


# --- main computation --------------------------------------------------------

def compute(model: Model) -> EngineResult:
    outage_by_factor: dict[str, Outage] = {o.factor: o for o in model.outages}

    # 5.1-5.4: factor tipping times
    factor_results: list[FactorResult] = []
    factor_by_id: dict[str, FactorResult] = {}
    for f in model.factors:
        outage = outage_by_factor.get(f.id)
        tip = factor_tip_time(f, outage)
        fr = FactorResult(
            id=f.id, kind=f.kind, has_outage=outage is not None, tip_time=tip,
            outage_start=outage.start if outage else None,
            outage_end=outage.end if outage else None)
        factor_results.append(fr)
        factor_by_id[f.id] = fr

    # horizon for the timeline: latest outage end (fallback 1.0)
    horizon = max((o.end for o in model.outages), default=0.0)
    if horizon <= 0:
        horizon = 1.0

    # 5.5 / 5.6 / 5.7: service failure time and root factor, memoised recursion.
    # A service fails at the EARLIEST failure of any of its dependencies, plus
    # its own failover_delay (5.5): already one tipped factor lets the service
    # fail. A service without dependencies never fails. The delay is applied
    # once per service, not cumulatively beyond each service's own level.
    service_by_name = {s.id: s for s in model.services}
    memo: dict[str, tuple[float | None, str | None]] = {}
    in_progress: set[str] = set()

    def outage_start_of(factor_id: str | None) -> float:
        if factor_id is None:
            return INF
        fr = factor_by_id.get(factor_id)
        if fr is None or fr.outage_start is None:
            return INF
        return fr.outage_start

    def service_failure(sid: str) -> tuple[float | None, str | None]:
        if sid in memo:
            return memo[sid]
        if sid in in_progress:
            # validation forbids cycles; guard anyway
            return (None, None)
        in_progress.add(sid)
        svc = service_by_name[sid]
        # candidates that actually fail: (failure_time, outage_start, root)
        candidates: list[tuple[float, float, str]] = []
        for fid in svc.depends_on_factors:
            tip = factor_by_id[fid].tip_time if fid in factor_by_id else None
            if tip is not None:
                candidates.append((tip, outage_start_of(fid), fid))
        for dep in svc.depends_on_services:
            dep_time, dep_root = service_failure(dep)
            if dep_time is not None:
                candidates.append((dep_time, outage_start_of(dep_root),
                                   dep_root if dep_root is not None else "~"))
        in_progress.discard(sid)
        if not candidates:
            memo[sid] = (None, None)
            return memo[sid]
        # 5.5: earliest failing dependency determines the service failure.
        # 5.7 tie-break: earliest time, then earliest outage start, then id.
        best = min(candidates, key=lambda c: (c[0], c[1], c[2]))
        raw_time, _, root = best
        root_factor = None if root == "~" else root
        fail_time = raw_time + svc.failover_delay
        memo[sid] = (fail_time, root_factor)
        return memo[sid]

    service_results: list[ServiceResult] = []
    service_by_id: dict[str, ServiceResult] = {}
    for s in model.services:
        fail_time, root = service_failure(s.id)
        sr = ServiceResult(id=s.id, criticality=s.criticality,
                           fail_time=fail_time, root_factor=root)
        service_results.append(sr)
        service_by_id[s.id] = sr

    # factor closure of a service (all factors it transitively depends on)
    closure_cache: dict[str, set[str]] = {}

    def service_factor_closure(sid: str, seen: set[str] | None = None) -> set[str]:
        if sid in closure_cache:
            return closure_cache[sid]
        if seen is None:
            seen = set()
        if sid in seen:
            return set()
        seen.add(sid)
        svc = service_by_name[sid]
        result = set(svc.depends_on_factors)
        for dep in svc.depends_on_services:
            result |= service_factor_closure(dep, seen)
        closure_cache[sid] = result
        return result

    # 5.6: process blocking times
    process_results: list[ProcessResult] = []
    process_by_id: dict[str, ProcessResult] = {}
    for p in model.processes:
        block_candidates: list[tuple[float, float, str]] = []
        for dep in p.depends_on_services:
            sr = service_by_id.get(dep)
            if sr and sr.fail_time is not None:
                block_candidates.append((sr.fail_time,
                                         outage_start_of(sr.root_factor),
                                         sr.root_factor or "~"))
        for fid in p.depends_on_factors:
            tip = factor_by_id[fid].tip_time if fid in factor_by_id else None
            if tip is not None:
                block_candidates.append((tip, outage_start_of(fid), fid))
        first_tipping_point = None
        root_factor = None
        if block_candidates:
            best = min(block_candidates, key=lambda c: (c[0], c[1], c[2]))
            first_tipping_point = best[0]
            root_factor = None if best[2] == "~" else best[2]
        # 5.6 first_physical_tipping: earliest tip among ALL factors that reach
        # the process, directly or via its services.
        closure_factors = set(p.depends_on_factors)
        for dep in p.depends_on_services:
            if dep in service_by_name:
                closure_factors |= service_factor_closure(dep)
        physical_times = [factor_by_id[fid].tip_time for fid in closure_factors
                          if fid in factor_by_id
                          and factor_by_id[fid].tip_time is not None]
        first_physical_tipping = min(physical_times) if physical_times else None
        pr = ProcessResult(
            id=p.id, criticality=p.criticality, sla_minutes=p.sla_minutes,
            first_tipping_point=first_tipping_point,
            first_physical_tipping=first_physical_tipping,
            root_factor=root_factor)
        process_results.append(pr)
        process_by_id[p.id] = pr

    # 5.9: measure timeliness
    scenario_by_id = {sc.id: sc for sc in model.scenarios}
    outage_by_id = {o.id: o for o in model.outages}

    def process_factor_closure(p) -> set[str]:
        result = set(p.depends_on_factors)
        for dep in p.depends_on_services:
            if dep in service_by_name:
                result |= service_factor_closure(dep)
        return result

    process_closures = {p.id: process_factor_closure(p) for p in model.processes}

    def measure_affected_factors(measure) -> set[str]:
        factors: set[str] = set()
        for scid in measure.addresses_scenarios:
            sc = scenario_by_id.get(scid)
            if not sc:
                continue
            for oid in sc.outage_ids:
                o = outage_by_id.get(oid)
                if o:
                    factors.add(o.factor)
        return factors

    measure_results: list[MeasureResult] = []
    for m in model.measures:
        affected_factors = measure_affected_factors(m)
        affected = [p.id for p in model.processes
                    if process_closures[p.id] & affected_factors]
        # deadline = earliest first_tipping_point among affected processes
        block_times = [process_by_id[pid].first_tipping_point for pid in affected
                       if process_by_id[pid].first_tipping_point is not None]
        deadline = min(block_times) if block_times else None
        # timely if it acts no later than the first process to block (5.9)
        timely = deadline is None or m.effective_at <= deadline
        measure_results.append(MeasureResult(
            id=m.id, title=m.title, effective_at=m.effective_at,
            timely=timely, deadline=deadline, affected_processes=sorted(affected)))

    return EngineResult(
        model=model, factors=factor_results, services=service_results,
        processes=process_results, measures=measure_results, horizon=horizon,
        factor_by_id=factor_by_id, service_by_id=service_by_id,
        process_by_id=process_by_id)


# --- helpers used by renderers ----------------------------------------------

def criticality_sort_key(criticality: str) -> int:
    """5.8: CRITICAL before HIGH before MEDIUM before LOW."""
    return CRITICALITY_ORDER.get(criticality, len(CRITICALITY_ORDER))


def round_out(value: float | None) -> float | None:
    """5.10: round to two decimals for output; None means infinite/never."""
    return None if value is None else round(value, 2)


def fmt_time(value: float | None) -> str:
    """5.10: human-readable time. Infinite/None becomes 'nie', otherwise two
    decimals."""
    return "nie" if value is None else f"{round(value, 2):.2f}"


def factor_state_at(fr: FactorResult, t: float) -> str:
    """State of a factor at time t: 'intact', 'impaired' or 'tipped'.

    intact   : before the outage starts, or no outage at all
    impaired : within the outage but before the tip time (5.4 Beeintraechtigung)
    tipped   : at or after the tip time (irreversible, 5.3)
    """
    if fr.outage_start is None:
        return "intact"
    if t < fr.outage_start:
        return "intact"
    if fr.tip_time is None:  # survived the outage: impaired during, intact after
        return "impaired" if fr.outage_end is not None and t < fr.outage_end else "intact"
    if t >= fr.tip_time:
        return "tipped"
    return "impaired"


def service_state_at(result: EngineResult, sid: str, t: float) -> str:
    """'up' or 'failed' at time t (failures are monotonic)."""
    sr = result.service_by_id.get(sid)
    if sr is None or sr.fail_time is None:
        return "up"
    return "failed" if t >= sr.fail_time else "up"


def process_state_at(result: EngineResult, pid: str, t: float) -> str:
    """'ok' or 'blocked' at time t."""
    pr = result.process_by_id.get(pid)
    if pr is None or pr.first_tipping_point is None:
        return "ok"
    return "blocked" if t >= pr.first_tipping_point else "ok"
