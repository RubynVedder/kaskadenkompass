#!/usr/bin/env python3
"""Hilfsskript (NICHT Teil des Pakets): Ausfallintervalle aus einer Ereignis-
liste in eine Kaskadenkompass-Eingabe einspielen.

Grundsaetze (Arbeitsanweisung, Punkt 4):
- Nur Standardbibliothek, KEIN Netzwerkzugriff. Das Skript laedt nichts selbst
  herunter; die Ereignisliste muss lokal vorliegen (vom Nutzer heruntergeladen,
  z. B. aus den BNetzA-Einzelstoerungsdaten, vorher aus XLSX nach CSV
  exportiert).
- Die Eingabe bleibt mit "synthetic": true markiert, solange Puffer und Dienste
  synthetisch sind. Das Skript verweigert eine Basis mit "synthetic": false.
- Die Ausgabedatei liegt ausserhalb des Repositorys (wird geprueft).
- Es werden nur Zeitpunkt und Dauer der Ausfaelle uebernommen, keine betreiber-
  oder anlagenbezogenen Felder.

CSV-Format (Kopfzeile Pflicht), Spaltennamen ueber Optionen einstellbar:
    factor,start,end
    usv,0,360
    raum_temp,0,120

Aufruf (aus dem Repository-Wurzelverzeichnis, damit das Paket importierbar ist):
    python3 tools/outage_import.py --base BASIS.json --events EREIGNISSE.csv \
        --out /pfad/ausserhalb/repo/eingabe.json

Exit-Codes: 0 ok, 1 Fehler (Datei/CSV/Validierung/Pfad).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Repo-Wurzel in den Importpfad legen, damit das Skript auch bei direktem Aufruf
# (python3 tools/outage_import.py) das Paket findet.
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# Das Paket ist selbst reine Standardbibliothek; Import zur Validierung erlaubt.
from kaskadenkompass.model import ValidationError, parse_model  # noqa: E402


def _fail(message: str) -> None:
    print(f"Fehler: {message}", file=sys.stderr)
    raise SystemExit(1)


def _read_number(value: str, where: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        _fail(f"{where}: '{value}' ist keine Zahl.")
    return number


def read_events(path: str, factor_col: str, start_col: str,
                end_col: str) -> list[dict]:
    try:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                _fail(f"Ereignisdatei '{path}': leer oder ohne Kopfzeile.")
            for needed in (factor_col, start_col, end_col):
                if needed not in reader.fieldnames:
                    _fail(f"Ereignisdatei '{path}': Spalte '{needed}' fehlt. "
                          f"Vorhanden: {reader.fieldnames}.")
            events = []
            for i, row in enumerate(reader, start=2):  # Zeile 1 = Kopfzeile
                where = f"{path}:Zeile {i}"
                factor = (row.get(factor_col) or "").strip()
                if not factor:
                    _fail(f"{where}: leere Faktor-Spalte '{factor_col}'.")
                start = _read_number(row.get(start_col, ""), where)
                end = _read_number(row.get(end_col, ""), where)
                if start > end:
                    _fail(f"{where}: start ({start}) > end ({end}).")
                events.append({"factor": factor, "start": start, "end": end})
    except OSError as exc:
        _fail(f"Ereignisdatei '{path}' nicht lesbar: {exc}")
    if not events:
        _fail(f"Ereignisdatei '{path}': keine Zeilen.")
    return events


def merge_outages(base_outages: list, events: list[dict]) -> list[dict]:
    # Modellregel: hoechstens ein Ausfallintervall je Faktor. Mehrere Ereignisse
    # fuer denselben Faktor werden konservativ zu einem Intervall
    # [min(start), max(end)] zusammengefasst.
    #
    # Vorhandene Ausfaelle der Basis werden je Faktor aktualisiert (ihre IDs
    # bleiben erhalten, damit Szenario-Verweise gueltig bleiben). Fuer Faktoren
    # ohne vorhandenen Ausfall wird ein neuer Eintrag "ereignis_<factor>"
    # angelegt. Ausfaelle fuer Faktoren ohne Ereignis bleiben unveraendert.
    by_factor: dict[str, list[dict]] = {}
    for event in events:
        by_factor.setdefault(event["factor"], []).append(event)
    window = {f: (min(e["start"] for e in rows), max(e["end"] for e in rows))
              for f, rows in by_factor.items()}

    result = []
    updated: set[str] = set()
    for outage in base_outages:
        if not isinstance(outage, dict):
            result.append(outage)
            continue
        factor = outage.get("factor")
        if factor in window:
            new = dict(outage)
            new["start"], new["end"] = window[factor]
            result.append(new)
            updated.add(factor)
        else:
            result.append(outage)
    for factor in sorted(set(window) - updated):
        start, end = window[factor]
        result.append({"id": f"ereignis_{factor}", "factor": factor,
                       "start": start, "end": end})
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ausfallintervalle aus einer CSV-Ereignisliste in eine "
                    "Kaskadenkompass-Eingabe einspielen (synthetische Basis).")
    parser.add_argument("--base", required=True,
                        help="Basis-Eingabe (JSON, schema_version 2, synthetic)")
    parser.add_argument("--events", required=True,
                        help="Lokale CSV-Ereignisliste")
    parser.add_argument("--out", required=True,
                        help="Ausgabepfad (muss ausserhalb des Repos liegen)")
    parser.add_argument("--factor-col", default="factor")
    parser.add_argument("--start-col", default="start")
    parser.add_argument("--end-col", default="end")
    parser.add_argument("--force", action="store_true",
                        help="vorhandene Ausgabedatei ueberschreiben")
    args = parser.parse_args(argv)

    out_abs = os.path.abspath(args.out)
    if out_abs == REPO_ROOT or out_abs.startswith(REPO_ROOT + os.sep):
        _fail("Ausgabedatei muss ausserhalb des Repositorys liegen "
              "(keine echten/importierten Daten ins Repo).")
    if os.path.exists(out_abs) and not args.force:
        _fail(f"Ausgabedatei '{out_abs}' existiert bereits (--force nutzen).")

    try:
        with open(args.base, "r", encoding="utf-8") as handle:
            base = json.load(handle)
    except OSError as exc:
        _fail(f"Basis '{args.base}' nicht lesbar: {exc}")
    except json.JSONDecodeError as exc:
        _fail(f"Basis '{args.base}' ist kein gueltiges JSON: {exc}")

    if not isinstance(base, dict):
        _fail("Basis-Eingabe muss ein JSON-Objekt sein.")
    meta = base.get("meta")
    if not isinstance(meta, dict) or meta.get("synthetic") is not True:
        _fail("Basis muss meta.synthetic = true tragen (Puffer/Dienste bleiben "
              "synthetisch).")

    events = read_events(args.events, args.factor_col, args.start_col,
                         args.end_col)

    factor_ids = {f.get("id") for f in base.get("factors", [])
                  if isinstance(f, dict)}
    unknown = sorted({e["factor"] for e in events} - factor_ids)
    if unknown:
        _fail(f"Ereignisse verweisen auf unbekannte Faktoren: {unknown}. "
              f"In der Basis vorhanden: {sorted(factor_ids)}.")

    base_outages = base.get("outages", [])
    if not isinstance(base_outages, list):
        base_outages = []
    result = dict(base)
    result["outages"] = merge_outages(base_outages, events)

    # Gegen das Modell validieren, bevor geschrieben wird.
    try:
        warnings: list[str] = []
        parse_model(result, warnings)
        for message in warnings:
            print(f"Warnung: {message}", file=sys.stderr)
    except ValidationError as exc:
        print("Fehler: erzeugte Eingabe ist ungueltig:", file=sys.stderr)
        for message in exc.errors:
            print(f"  - {message}", file=sys.stderr)
        return 1

    try:
        with open(out_abs, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    except OSError as exc:
        _fail(f"Ausgabepfad '{out_abs}' nicht schreibbar: {exc}")

    n_factors = len({e["factor"] for e in events})
    print(f"OK: Ausfallintervalle fuer {n_factors} Faktor(en) aus "
          f"{len(events)} Ereignis(sen) nach '{out_abs}' geschrieben "
          f"(synthetic bleibt true).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
