"""Text timeline renderer (section 6.1).

Line width is 60 characters. Symbols:
  intact (█), impaired (▒), failed-not-yet-critical (░), tipped (✖), warning (!)
With --ascii these become #, =, -, x, ! respectively.
Every text output begins with the modelling note and, for synthetic data, a
clear "SYNTHETISCHE DATEN" marker.
"""

from __future__ import annotations

from . import DISCLAIMER
from .engine import (EngineResult, criticality_sort_key, factor_state_at,
                     fmt_time, process_state_at, service_state_at)
from .gaps import Gap

WIDTH = 60

SYM_INTACT = "█"      # full block
SYM_IMPAIRED = "▒"    # medium shade
SYM_FAILED = "░"      # light shade
SYM_TIPPED = "✖"      # heavy multiplication x
SYM_WARN = "!"

# section 6.1: --ascii replacement map (#, =, -, x, !)
ASCII_MAP = {
    SYM_INTACT: "#",
    SYM_IMPAIRED: "=",
    SYM_FAILED: "-",
    SYM_TIPPED: "x",
    SYM_WARN: "!",
}

_FACTOR_SYMBOL = {"intact": SYM_INTACT, "impaired": SYM_IMPAIRED,
                  "tipped": SYM_TIPPED}
_SERVICE_SYMBOL = {"up": SYM_INTACT, "failed": SYM_FAILED}
_PROCESS_SYMBOL = {"ok": SYM_INTACT, "blocked": SYM_TIPPED}


def to_ascii(text: str) -> str:
    for src, dst in ASCII_MAP.items():
        text = text.replace(src, dst)
    return text


def _sample_times(horizon: float) -> list[float]:
    # WIDTH columns sampled across [0, horizon], left edge of each column
    if WIDTH <= 1:
        return [0.0]
    return [horizon * i / (WIDTH - 1) for i in range(WIDTH)]


def _row(label: str, cells: str) -> str:
    return f"{label:<16.16} {cells}"


def render(result: EngineResult, gaps: list[Gap], ascii_mode: bool = False) -> str:
    model = result.model
    times = _sample_times(result.horizon)
    lines: list[str] = []

    lines.append("Modellrechnung, keine Risikoanalyse")
    if model.meta.synthetic:
        lines.append("SYNTHETISCHE DATEN")
    lines.append("")
    lines.append(f"Standort: {model.meta.name}")
    lines.append(f"Zeiteinheit: {model.meta.unit_time}   Horizont: 0 .. "
                 f"{fmt_time(result.horizon)}")
    lines.append("")
    lines.append("Legende: " + SYM_INTACT + "=intakt " + SYM_IMPAIRED
                 + "=beeintraechtigt " + SYM_FAILED + "=ausgefallen "
                 + SYM_TIPPED + "=gekippt " + SYM_WARN + "=Warnung")
    lines.append("")

    lines.append("Faktoren:")
    for fr in result.factors:
        cells = "".join(_FACTOR_SYMBOL[factor_state_at(fr, t)] for t in times)
        lines.append(_row(fr.id, cells))
    lines.append("")

    lines.append("Dienste (nach Kritikalitaet):")
    for s in sorted(model.services,
                    key=lambda s: (criticality_sort_key(s.criticality), s.id)):
        cells = "".join(_SERVICE_SYMBOL[service_state_at(result, s.id, t)]
                        for t in times)
        lines.append(_row(s.id, cells))
    lines.append("")

    lines.append("Prozesse (nach Kritikalitaet):")
    for p in sorted(model.processes,
                    key=lambda p: (criticality_sort_key(p.criticality), p.id)):
        cells = "".join(_PROCESS_SYMBOL[process_state_at(result, p.id, t)]
                        for t in times)
        pr = result.process_by_id[p.id]
        suffix = ""
        if pr.first_tipping_point is not None:
            suffix = f"  {SYM_WARN} blockiert ab {fmt_time(pr.first_tipping_point)}"
        lines.append(_row(p.id, cells) + suffix)
    lines.append("")

    lines.append("Lueckenbericht:")
    if not gaps:
        lines.append("  keine Luecken erkannt.")
    else:
        for g in gaps:
            lines.append(f"  {SYM_WARN} [{g.severity}] {g.reason}")
    lines.append("")
    lines.append(DISCLAIMER)

    text = "\n".join(lines) + "\n"
    if ascii_mode:
        text = to_ascii(text)
    return text
