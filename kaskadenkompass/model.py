"""Data classes and input validation for Kaskadenkompass.

Parsing and validation follow sections 3 and 4 of the Arbeitsanweisung.
All validation errors are collected and reported together (not fail-fast).
User-facing messages are German; identifiers and comments are English.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from .rules import SCHEMA_VERSION

ID_PATTERN = re.compile(r"^[a-z0-9_]+$")

CRITICALITY_VALUES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
CRITICALITY_ORDER = {name: index for index, name in enumerate(CRITICALITY_VALUES)}
FACTOR_KINDS = ("buffer", "thermal")

# Known field names per object type. Unknown fields trigger a warning, not an
# error (section 4).
KNOWN_TOP_LEVEL = {"schema_version", "meta", "factors", "outages", "services",
                   "processes", "scenarios", "measures", "template"}
KNOWN_META = {"name", "synthetic", "unit_time", "note", "sources"}
KNOWN_FACTOR = {"id", "kind", "initial", "burn_rate", "max_rise", "rise_rate",
                "min_physical_ratio"}
KNOWN_OUTAGE = {"id", "factor", "start", "end"}
KNOWN_SERVICE = {"id", "criticality", "depends_on_factors",
                 "depends_on_services", "failover_delay"}
KNOWN_PROCESS = {"id", "criticality", "sla_minutes", "depends_on_services",
                 "depends_on_factors"}
KNOWN_SCENARIO = {"id", "title", "outage_ids"}
KNOWN_MEASURE = {"id", "title", "addresses_scenarios", "effective_at",
                 "rationale", "risk_analysis_ref"}


class ValidationError(Exception):
    """Raised when input validation fails. Carries all collected messages."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass
class Meta:
    name: str
    synthetic: bool
    unit_time: str
    note: str = ""
    sources: list[str] = field(default_factory=list)


@dataclass
class Factor:
    id: str
    kind: str
    min_physical_ratio: float = 0.0
    # buffer fields
    initial: float | None = None
    burn_rate: float | None = None
    # thermal fields
    max_rise: float | None = None
    rise_rate: float | None = None


@dataclass
class Outage:
    id: str
    factor: str
    start: float
    end: float


@dataclass
class Service:
    id: str
    criticality: str
    depends_on_factors: list[str] = field(default_factory=list)
    depends_on_services: list[str] = field(default_factory=list)
    failover_delay: float = 0.0


@dataclass
class Process:
    id: str
    criticality: str
    sla_minutes: float
    depends_on_services: list[str] = field(default_factory=list)
    depends_on_factors: list[str] = field(default_factory=list)


@dataclass
class Scenario:
    id: str
    title: str
    outage_ids: list[str] = field(default_factory=list)


@dataclass
class Measure:
    id: str
    title: str
    addresses_scenarios: list[str] = field(default_factory=list)
    effective_at: float = 0.0
    rationale: str = ""
    risk_analysis_ref: str = ""


@dataclass
class Model:
    schema_version: int
    meta: Meta
    factors: list[Factor]
    outages: list[Outage]
    services: list[Service]
    processes: list[Process]
    scenarios: list[Scenario]
    measures: list[Measure]
    template: str = "default"


# --- helpers for validation -------------------------------------------------

def _is_real_number(value: Any) -> bool:
    """True only for a finite, non-bool int/float. Booleans are rejected even
    though Python treats them as numbers (section 4)."""
    if isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _warn(warnings: list[str], message: str) -> None:
    warnings.append(message)


def _check_unknown(obj: dict, known: set[str], where: str,
                   warnings: list[str]) -> None:
    for key in obj:
        if key not in known:
            _warn(warnings, f"Unbekanntes Feld '{key}' in {where} (ignoriert).")


def _require_number(obj: dict, key: str, where: str,
                    errors: list[str]) -> float | None:
    if key not in obj:
        errors.append(f"{where}: Pflichtfeld '{key}' fehlt.")
        return None
    value = obj[key]
    if not _is_real_number(value):
        errors.append(
            f"{where}: Feld '{key}' muss eine endliche Zahl sein "
            f"(kein NaN, Unendlich oder Bool), gefunden: {value!r}.")
        return None
    return float(value)


def _require_str(obj: dict, key: str, where: str,
                 errors: list[str]) -> str | None:
    if key not in obj:
        errors.append(f"{where}: Pflichtfeld '{key}' fehlt.")
        return None
    value = obj[key]
    if not isinstance(value, str):
        errors.append(f"{where}: Feld '{key}' muss Text sein, gefunden: {value!r}.")
        return None
    return value


def _check_id(value: str | None, where: str, errors: list[str]) -> None:
    if value is None:
        return
    if not ID_PATTERN.match(value):
        errors.append(
            f"{where}: ID '{value}' ist ungueltig. Erlaubt sind nur "
            f"Kleinbuchstaben, Ziffern und Unterstrich.")


def _str_list(obj: dict, key: str, where: str, errors: list[str]) -> list[str]:
    value = obj.get(key, [])
    if value is None:
        return []
    if not isinstance(value, list):
        errors.append(f"{where}: Feld '{key}' muss eine Liste sein.")
        return []
    result = []
    for item in value:
        if not isinstance(item, str):
            errors.append(f"{where}: Eintrag in '{key}' muss Text sein, "
                          f"gefunden: {item!r}.")
            continue
        result.append(item)
    return result


# --- top-level parse/validate ------------------------------------------------

def parse_model(data: Any, warnings: list[str] | None = None) -> Model:
    """Validate and parse a decoded JSON object into a Model.

    Raises ValidationError with the full list of problems if anything is wrong.
    Non-fatal issues (unknown fields) are appended to *warnings*.
    """
    if warnings is None:
        warnings = []
    errors: list[str] = []

    if not isinstance(data, dict):
        raise ValidationError(["Top-Level der Eingabe muss ein JSON-Objekt sein."])

    _check_unknown(data, KNOWN_TOP_LEVEL, "Top-Level", warnings)

    # schema_version
    schema_version = data.get("schema_version")
    if schema_version != SCHEMA_VERSION:
        if schema_version == 1:
            errors.append(
                "schema_version 1 wird nicht mehr unterstuetzt. Dieses Werkzeug "
                f"erwartet schema_version {SCHEMA_VERSION} (Prozesse koennen jetzt "
                "'depends_on_factors' tragen; Dienste 'failover_delay' statt "
                "'grace').")
        else:
            errors.append(
                f"schema_version muss {SCHEMA_VERSION} sein, gefunden: "
                f"{schema_version!r}.")

    meta = _parse_meta(data.get("meta"), errors, warnings)
    factors = _parse_factors(data.get("factors"), errors, warnings)
    outages = _parse_outages(data.get("outages"), errors, warnings)
    services = _parse_services(data.get("services"), errors, warnings)
    processes = _parse_processes(data.get("processes"), errors, warnings)
    scenarios = _parse_scenarios(data.get("scenarios"), errors, warnings)
    measures = _parse_measures(data.get("measures"), errors, warnings)

    template = data.get("template", "default")
    if not isinstance(template, str):
        errors.append("Feld 'template' muss Text sein.")
        template = "default"

    # cross references and structural checks require parsed objects
    _check_cross_references(factors, outages, services, processes, scenarios,
                            measures, errors)
    _check_service_cycles(services, errors)

    if errors:
        raise ValidationError(errors)

    return Model(
        schema_version=SCHEMA_VERSION,
        meta=meta,
        factors=factors,
        outages=outages,
        services=services,
        processes=processes,
        scenarios=scenarios,
        measures=measures,
        template=template,
    )


def _parse_meta(raw: Any, errors: list[str], warnings: list[str]) -> Meta:
    if not isinstance(raw, dict):
        errors.append("Abschnitt 'meta' fehlt oder ist kein Objekt.")
        return Meta(name="", synthetic=False, unit_time="")
    _check_unknown(raw, KNOWN_META, "meta", warnings)
    name = raw.get("name", "")
    if not isinstance(name, str):
        errors.append("meta.name muss Text sein.")
        name = ""
    unit_time = raw.get("unit_time", "")
    if not isinstance(unit_time, str) or not unit_time:
        errors.append("meta.unit_time ist Pflicht und muss nicht-leerer Text sein.")
        unit_time = ""
    if "synthetic" not in raw:
        errors.append("meta.synthetic ist Pflicht (true oder false).")
        synthetic = False
    elif not isinstance(raw["synthetic"], bool):
        errors.append("meta.synthetic muss true oder false sein.")
        synthetic = False
    else:
        synthetic = raw["synthetic"]
    note = raw.get("note", "")
    if not isinstance(note, str):
        errors.append("meta.note muss Text sein.")
        note = ""
    sources: list[str] = []
    if "sources" in raw:
        if not isinstance(raw["sources"], list) or not all(
                isinstance(s, str) for s in raw["sources"]):
            errors.append("meta.sources muss eine Liste von Texten sein.")
        else:
            sources = list(raw["sources"])
    # Pflicht, wenn die Daten nicht synthetisch sind (Abschnitt 3).
    if synthetic is False and not sources:
        errors.append("meta.sources ist Pflicht, wenn meta.synthetic false ist "
                      "(Quelle und Lizenz je Parameter, Abschnitt 13a/13b).")
    return Meta(name=name, synthetic=synthetic, unit_time=unit_time, note=note,
                sources=sources)


def _parse_factors(raw: Any, errors: list[str],
                   warnings: list[str]) -> list[Factor]:
    result: list[Factor] = []
    if raw is None:
        return result
    if not isinstance(raw, list):
        errors.append("Abschnitt 'factors' muss eine Liste sein.")
        return result
    seen: set[str] = set()
    for index, item in enumerate(raw):
        where = f"factors[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} muss ein Objekt sein.")
            continue
        _check_unknown(item, KNOWN_FACTOR, where, warnings)
        fid = _require_str(item, "id", where, errors)
        _check_id(fid, where, errors)
        if fid is not None:
            if fid in seen:
                errors.append(f"{where}: doppelte Faktor-ID '{fid}'.")
            seen.add(fid)
        kind = item.get("kind")
        if kind not in FACTOR_KINDS:
            errors.append(
                f"{where}: 'kind' muss genau einer von {FACTOR_KINDS} sein, "
                f"gefunden: {kind!r}.")
        mpr = 0.0
        initial = burn_rate = max_rise = rise_rate = None
        if kind == "buffer":
            initial = _require_number(item, "initial", where, errors)
            burn_rate = _require_number(item, "burn_rate", where, errors)
            if initial is not None and initial <= 0:
                errors.append(f"{where}: 'initial' muss groesser als 0 sein.")
            if burn_rate is not None and burn_rate <= 0:
                errors.append(f"{where}: 'burn_rate' muss groesser als 0 sein.")
            # min_physical_ratio nur bei Puffern (Abschnitt 3 + 5.4)
            if "min_physical_ratio" in item:
                value = _require_number(item, "min_physical_ratio", where, errors)
                if value is not None:
                    if not (0.0 <= value <= 1.0):
                        errors.append(
                            f"{where}: min_physical_ratio muss zwischen 0 und 1 "
                            f"liegen, gefunden: {value}.")
                    mpr = value
        elif kind == "thermal":
            max_rise = _require_number(item, "max_rise", where, errors)
            rise_rate = _require_number(item, "rise_rate", where, errors)
            if max_rise is not None and max_rise <= 0:
                errors.append(f"{where}: 'max_rise' muss groesser als 0 sein.")
            if rise_rate is not None and rise_rate <= 0:
                errors.append(f"{where}: 'rise_rate' muss groesser als 0 sein.")
            # min_physical_ratio ist bei thermischen Faktoren nicht erlaubt
            if "min_physical_ratio" in item:
                errors.append(
                    f"{where}: 'min_physical_ratio' ist nur bei Puffern erlaubt, "
                    f"nicht bei thermischen Faktoren.")
        result.append(Factor(id=fid or "", kind=kind or "", min_physical_ratio=mpr,
                             initial=initial, burn_rate=burn_rate,
                             max_rise=max_rise, rise_rate=rise_rate))
    return result


def _parse_outages(raw: Any, errors: list[str],
                   warnings: list[str]) -> list[Outage]:
    result: list[Outage] = []
    if raw is None:
        return result
    if not isinstance(raw, list):
        errors.append("Abschnitt 'outages' muss eine Liste sein.")
        return result
    seen: set[str] = set()
    factors_used: dict[str, str] = {}
    for index, item in enumerate(raw):
        where = f"outages[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} muss ein Objekt sein.")
            continue
        _check_unknown(item, KNOWN_OUTAGE, where, warnings)
        oid = _require_str(item, "id", where, errors)
        _check_id(oid, where, errors)
        if oid is not None:
            if oid in seen:
                errors.append(f"{where}: doppelte Ausfall-ID '{oid}'.")
            seen.add(oid)
        factor = _require_str(item, "factor", where, errors)
        start = _require_number(item, "start", where, errors)
        end = _require_number(item, "end", where, errors)
        if start is not None and end is not None and start > end:
            errors.append(f"{where}: 'start' ({start}) muss kleiner oder gleich "
                          f"'end' ({end}) sein.")
        # at most one outage per factor (section 3)
        if factor is not None:
            if factor in factors_used:
                errors.append(
                    f"{where}: Faktor '{factor}' hat mehr als ein Ausfallintervall "
                    f"(bereits in {factors_used[factor]}).")
            else:
                factors_used[factor] = where
        result.append(Outage(id=oid or "", factor=factor or "",
                             start=start if start is not None else 0.0,
                             end=end if end is not None else 0.0))
    return result


def _parse_services(raw: Any, errors: list[str],
                    warnings: list[str]) -> list[Service]:
    result: list[Service] = []
    if raw is None:
        return result
    if not isinstance(raw, list):
        errors.append("Abschnitt 'services' muss eine Liste sein.")
        return result
    seen: set[str] = set()
    for index, item in enumerate(raw):
        where = f"services[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} muss ein Objekt sein.")
            continue
        _check_unknown(item, KNOWN_SERVICE, where, warnings)
        sid = _require_str(item, "id", where, errors)
        _check_id(sid, where, errors)
        if sid is not None:
            if sid in seen:
                errors.append(f"{where}: doppelte Dienst-ID '{sid}'.")
            seen.add(sid)
        crit = item.get("criticality")
        if crit not in CRITICALITY_VALUES:
            errors.append(
                f"{where}: 'criticality' muss genau einer von "
                f"{CRITICALITY_VALUES} sein, gefunden: {crit!r}.")
        dof = _str_list(item, "depends_on_factors", where, errors)
        dos = _str_list(item, "depends_on_services", where, errors)
        failover_delay = 0.0
        if "failover_delay" in item:
            value = _require_number(item, "failover_delay", where, errors)
            if value is not None:
                if value < 0:
                    errors.append(
                        f"{where}: 'failover_delay' darf nicht negativ sein.")
                failover_delay = value
        result.append(Service(id=sid or "", criticality=crit or "LOW",
                             depends_on_factors=dof, depends_on_services=dos,
                             failover_delay=failover_delay))
    return result


def _parse_processes(raw: Any, errors: list[str],
                     warnings: list[str]) -> list[Process]:
    result: list[Process] = []
    if raw is None:
        return result
    if not isinstance(raw, list):
        errors.append("Abschnitt 'processes' muss eine Liste sein.")
        return result
    seen: set[str] = set()
    for index, item in enumerate(raw):
        where = f"processes[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} muss ein Objekt sein.")
            continue
        _check_unknown(item, KNOWN_PROCESS, where, warnings)
        pid = _require_str(item, "id", where, errors)
        _check_id(pid, where, errors)
        if pid is not None:
            if pid in seen:
                errors.append(f"{where}: doppelte Prozess-ID '{pid}'.")
            seen.add(pid)
        crit = item.get("criticality")
        if crit not in CRITICALITY_VALUES:
            errors.append(
                f"{where}: 'criticality' muss genau einer von "
                f"{CRITICALITY_VALUES} sein, gefunden: {crit!r}.")
        sla = _require_number(item, "sla_minutes", where, errors)
        if sla is not None and sla <= 0:
            errors.append(f"{where}: 'sla_minutes' muss groesser als 0 sein.")
        dos = _str_list(item, "depends_on_services", where, errors)
        dof = _str_list(item, "depends_on_factors", where, errors)
        result.append(Process(id=pid or "", criticality=crit or "LOW",
                             sla_minutes=sla if sla is not None else 0.0,
                             depends_on_services=dos, depends_on_factors=dof))
    return result


def _parse_scenarios(raw: Any, errors: list[str],
                     warnings: list[str]) -> list[Scenario]:
    result: list[Scenario] = []
    if raw is None:
        return result
    if not isinstance(raw, list):
        errors.append("Abschnitt 'scenarios' muss eine Liste sein.")
        return result
    seen: set[str] = set()
    for index, item in enumerate(raw):
        where = f"scenarios[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} muss ein Objekt sein.")
            continue
        _check_unknown(item, KNOWN_SCENARIO, where, warnings)
        scid = _require_str(item, "id", where, errors)
        _check_id(scid, where, errors)
        if scid is not None:
            if scid in seen:
                errors.append(f"{where}: doppelte Szenario-ID '{scid}'.")
            seen.add(scid)
        title = item.get("title", "")
        if not isinstance(title, str):
            errors.append(f"{where}: 'title' muss Text sein.")
            title = ""
        outage_ids = _str_list(item, "outage_ids", where, errors)
        result.append(Scenario(id=scid or "", title=title,
                              outage_ids=outage_ids))
    return result


def _parse_measures(raw: Any, errors: list[str],
                    warnings: list[str]) -> list[Measure]:
    result: list[Measure] = []
    if raw is None:
        return result
    if not isinstance(raw, list):
        errors.append("Abschnitt 'measures' muss eine Liste sein.")
        return result
    seen: set[str] = set()
    for index, item in enumerate(raw):
        where = f"measures[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where} muss ein Objekt sein.")
            continue
        _check_unknown(item, KNOWN_MEASURE, where, warnings)
        mid = _require_str(item, "id", where, errors)
        _check_id(mid, where, errors)
        if mid is not None:
            if mid in seen:
                errors.append(f"{where}: doppelte Massnahmen-ID '{mid}'.")
            seen.add(mid)
        title = item.get("title", "")
        if not isinstance(title, str):
            errors.append(f"{where}: 'title' muss Text sein.")
            title = ""
        addresses = _str_list(item, "addresses_scenarios", where, errors)
        effective_at = _require_number(item, "effective_at", where, errors)
        if effective_at is not None and effective_at < 0:
            errors.append(f"{where}: 'effective_at' darf nicht negativ sein.")
        # rationale and risk_analysis_ref are optional: their absence is a gap
        # (section 6.5), not a validation error.
        rationale = item.get("rationale", "")
        if not isinstance(rationale, str):
            errors.append(f"{where}: 'rationale' muss Text sein.")
            rationale = ""
        ref = item.get("risk_analysis_ref", "")
        if not isinstance(ref, str):
            errors.append(f"{where}: 'risk_analysis_ref' muss Text sein.")
            ref = ""
        result.append(Measure(
            id=mid or "", title=title, addresses_scenarios=addresses,
            effective_at=effective_at if effective_at is not None else 0.0,
            rationale=rationale, risk_analysis_ref=ref))
    return result


def _check_cross_references(factors, outages, services, processes, scenarios,
                            measures, errors: list[str]) -> None:
    factor_ids = {f.id for f in factors}
    service_ids = {s.id for s in services}
    outage_ids = {o.id for o in outages}
    scenario_ids = {s.id for s in scenarios}

    seen_factor: dict[str, str] = {}
    for o in outages:
        if o.factor and o.factor in seen_factor:
            errors.append(f"Ausfall '{o.id}': Faktor '{o.factor}' hat bereits den "
                          f"Ausfall '{seen_factor[o.factor]}'. Pro Faktor ist nur ein "
                          f"Ausfallintervall erlaubt (sonst wuerde einer still ignoriert).")
        elif o.factor:
            seen_factor[o.factor] = o.id
        if o.factor and o.factor not in factor_ids:
            errors.append(f"Ausfall '{o.id}' verweist auf unbekannten Faktor "
                          f"'{o.factor}'.")
    for s in services:
        for f in s.depends_on_factors:
            if f not in factor_ids:
                errors.append(f"Dienst '{s.id}' verweist auf unbekannten Faktor "
                              f"'{f}'.")
        for dep in s.depends_on_services:
            if dep not in service_ids:
                errors.append(f"Dienst '{s.id}' verweist auf unbekannten Dienst "
                              f"'{dep}'.")
    for p in processes:
        for dep in p.depends_on_services:
            if dep not in service_ids:
                errors.append(f"Prozess '{p.id}' verweist auf unbekannten Dienst "
                              f"'{dep}'.")
        for f in p.depends_on_factors:
            if f not in factor_ids:
                errors.append(f"Prozess '{p.id}' verweist auf unbekannten Faktor "
                              f"'{f}'.")
    for sc in scenarios:
        for oid in sc.outage_ids:
            if oid not in outage_ids:
                errors.append(f"Szenario '{sc.id}' verweist auf unbekannten "
                              f"Ausfall '{oid}'.")
    for m in measures:
        for scid in m.addresses_scenarios:
            if scid not in scenario_ids:
                errors.append(f"Massnahme '{m.id}' verweist auf unbekanntes "
                              f"Szenario '{scid}'.")


def _check_service_cycles(services, errors: list[str]) -> None:
    """Detect cycles in service -> service dependencies (section 4)."""
    graph = {s.id: list(s.depends_on_services) for s in services}
    WHITE, GREY, BLACK = 0, 1, 2
    color = {sid: WHITE for sid in graph}

    def visit(node: str, stack: list[str]) -> None:
        color[node] = GREY
        stack.append(node)
        for nxt in graph.get(node, []):
            if nxt not in color:
                # unknown reference already reported elsewhere
                continue
            if color[nxt] == GREY:
                cycle = stack[stack.index(nxt):] + [nxt]
                errors.append("Zyklus in Dienstabhaengigkeiten: "
                              + " -> ".join(cycle) + ".")
            elif color[nxt] == WHITE:
                visit(nxt, stack)
        stack.pop()
        color[node] = BLACK

    for sid in graph:
        if color[sid] == WHITE:
            visit(sid, [])
