"""SVG timeline renderer (section 6.3).

- Dark colour scheme, colour-blind-friendly palette.
- States are distinguishable by shape/pattern, not by colour alone.
- All user text (ids, titles, rationales) is escaped with html.escape.
- No http references, no JavaScript, no external fonts; system fonts only.
"""

from __future__ import annotations

import html

from .engine import (EngineResult, criticality_sort_key, factor_state_at,
                     fmt_time, process_state_at, service_state_at)
from .gaps import Gap

# colour-blind-friendly (Okabe-Ito derived), on a dark background
BG = "#1b1b1f"
FG = "#e6e6e6"
C_INTACT = "#56b4e9"     # blue
C_IMPAIRED = "#e69f00"   # orange
C_FAILED = "#999999"     # grey
C_TIPPED = "#d55e00"     # vermillion

COL_W = 10
ROW_H = 22
LEFT = 160
TOP = 90


def _esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def _cell(x: int, y: int, state: str) -> str:
    """A cell is distinguished by both colour AND shape (section 6.3)."""
    if state in ("intact", "up", "ok"):
        return (f'<rect x="{x}" y="{y}" width="{COL_W - 1}" height="{ROW_H - 6}" '
                f'fill="{C_INTACT}" />')
    if state == "impaired":
        # hatched look: thinner bar + diagonal tick
        return (f'<rect x="{x}" y="{y + 4}" width="{COL_W - 1}" '
                f'height="{ROW_H - 14}" fill="{C_IMPAIRED}" />'
                f'<line x1="{x}" y1="{y + ROW_H - 6}" x2="{x + COL_W - 1}" '
                f'y2="{y}" stroke="{FG}" stroke-width="0.5" />')
    if state == "failed":
        # dotted / low bar
        return (f'<rect x="{x}" y="{y + ROW_H - 10}" width="{COL_W - 1}" '
                f'height="4" fill="{C_FAILED}" />')
    # tipped / blocked: full bar with an X marker
    return (f'<rect x="{x}" y="{y}" width="{COL_W - 1}" height="{ROW_H - 6}" '
            f'fill="{C_TIPPED}" />'
            f'<line x1="{x}" y1="{y}" x2="{x + COL_W - 1}" y2="{y + ROW_H - 6}" '
            f'stroke="{BG}" stroke-width="1" />'
            f'<line x1="{x}" y1="{y + ROW_H - 6}" x2="{x + COL_W - 1}" y2="{y}" '
            f'stroke="{BG}" stroke-width="1" />')


def _sample_times(horizon: float, columns: int) -> list[float]:
    if columns <= 1:
        return [0.0]
    return [horizon * i / (columns - 1) for i in range(columns)]


def render(result: EngineResult, gaps: list[Gap], columns: int = 48) -> str:
    model = result.model
    times = _sample_times(result.horizon, columns)
    width = LEFT + columns * COL_W + 20

    rows: list[tuple[str, str, object]] = []
    for fr in result.factors:
        rows.append(("factor", fr.id, fr))
    for s in sorted(model.services,
                    key=lambda s: (criticality_sort_key(s.criticality), s.id)):
        rows.append(("service", s.id, s))
    for p in sorted(model.processes,
                    key=lambda p: (criticality_sort_key(p.criticality), p.id)):
        rows.append(("process", p.id, p))

    height = TOP + len(rows) * ROW_H + 40
    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        f'font-family="monospace" font-size="12">')
    parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" '
                 f'fill="{BG}" />')
    title = "Kaskadenkompass - Modellrechnung, keine Risikoanalyse"
    parts.append(f'<text x="12" y="24" fill="{FG}" font-size="14">'
                 f'{_esc(title)}</text>')
    subtitle = _esc(model.meta.name)
    if model.meta.synthetic:
        subtitle += "  [SYNTHETISCHE DATEN]"
    parts.append(f'<text x="12" y="44" fill="{FG}">{subtitle}</text>')
    parts.append(f'<text x="12" y="62" fill="{FG}">Zeiteinheit: '
                 f'{_esc(model.meta.unit_time)}, Horizont 0..'
                 f'{_esc(fmt_time(result.horizon))}</text>')

    y = TOP
    for kind, rid, obj in rows:
        parts.append(f'<text x="12" y="{y + ROW_H - 10}" fill="{FG}">'
                     f'{_esc(rid)}</text>')
        for col, t in enumerate(times):
            x = LEFT + col * COL_W
            if kind == "factor":
                state = factor_state_at(obj, t)
            elif kind == "service":
                state = service_state_at(result, rid, t)
            else:
                state = process_state_at(result, rid, t)
            parts.append(_cell(x, y, state))
        y += ROW_H

    # legend (shape + colour)
    legend = [("intakt", "intact"), ("beeintraechtigt", "impaired"),
              ("ausgefallen", "failed"), ("gekippt", "tipped")]
    lx = 12
    ly = y + 24
    for label, state in legend:
        parts.append(_cell(lx, ly - ROW_H + 6, state))
        parts.append(f'<text x="{lx + COL_W + 4}" y="{ly - 6}" fill="{FG}">'
                     f'{_esc(label)}</text>')
        lx += 160

    parts.append('</svg>')
    return "\n".join(parts) + "\n"
