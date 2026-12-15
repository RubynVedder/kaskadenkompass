"""Command line interface for Kaskadenkompass (section 8).

    kaskadenkompass run EINGABE.json [--format text|json|svg|nachweis]
                                     [--out PFAD] [--ascii]
                                     [--template NAME_ODER_PFAD] [--force]
    kaskadenkompass validate EINGABE.json
    kaskadenkompass --version

Exit codes:
    0  success
    1  file not readable, invalid JSON, validation failed, output not writable
    2  wrong command line arguments (argparse default)

Error messages go to stderr and name file, field and reason.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .engine import compute
from .gaps import detect_gaps
from .model import ValidationError, parse_model
from . import render_json, render_nachweis, render_svg, render_text

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def _load_input(path: str) -> dict:
    """Read and JSON-decode the input file. Raises SystemExit(1) with a clear
    stderr message on any problem. UTF-8 is required (section 4)."""
    try:
        with open(path, "rb") as handle:
            raw_bytes = handle.read()
    except OSError as exc:
        print(f"Fehler: Datei '{path}' nicht lesbar: {exc}", file=sys.stderr)
        raise SystemExit(EXIT_ERROR)
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        print(f"Fehler: Datei '{path}' ist nicht UTF-8-kodiert: {exc}",
              file=sys.stderr)
        raise SystemExit(EXIT_ERROR)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"Fehler: Datei '{path}' enthaelt kein gueltiges JSON "
              f"(Zeile {exc.lineno}, Spalte {exc.colno}): {exc.msg}",
              file=sys.stderr)
        raise SystemExit(EXIT_ERROR)


def _parse_or_exit(data, path: str):
    warnings: list[str] = []
    try:
        model = parse_model(data, warnings)
    except ValidationError as exc:
        print(f"Fehler: Validierung von '{path}' fehlgeschlagen:", file=sys.stderr)
        for message in exc.errors:
            print(f"  - {message}", file=sys.stderr)
        raise SystemExit(EXIT_ERROR)
    for message in warnings:
        print(f"Warnung ({path}): {message}", file=sys.stderr)
    return model


def _write_output(text: str, out_path: str | None, force: bool) -> None:
    if out_path is None:
        sys.stdout.write(text)
        return
    if os.path.exists(out_path) and not force:
        print(f"Fehler: Ausgabedatei '{out_path}' existiert bereits. "
              f"Mit --force ueberschreiben.", file=sys.stderr)
        raise SystemExit(EXIT_ERROR)
    try:
        with open(out_path, "w", encoding="utf-8") as handle:
            handle.write(text)
    except OSError as exc:
        print(f"Fehler: Ausgabepfad '{out_path}' nicht schreibbar: {exc}",
              file=sys.stderr)
        raise SystemExit(EXIT_ERROR)


def cmd_validate(args) -> int:
    data = _load_input(args.input)
    _parse_or_exit(data, args.input)
    print(f"OK: '{args.input}' ist gueltig.")
    return EXIT_OK


def cmd_run(args) -> int:
    data = _load_input(args.input)
    model = _parse_or_exit(data, args.input)
    result = compute(model)
    gaps = detect_gaps(model, result)

    if args.format == "json":
        text = render_json.render(result, gaps)
    elif args.format == "svg":
        text = render_svg.render(result, gaps)
    elif args.format == "nachweis":
        template_name = args.template or model.template or "default"
        try:
            template = render_nachweis.load_template(template_name)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"Fehler: Vorlage '{template_name}' nicht ladbar: {exc}",
                  file=sys.stderr)
            raise SystemExit(EXIT_ERROR)
        text = render_nachweis.render(result, template)
    else:  # text
        text = render_text.render(result, gaps, ascii_mode=args.ascii)

    _write_output(text, args.out, args.force)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kaskadenkompass",
        description="Kaskaden- und Resilienz-Modellrechnung (Modellrechnung, "
                    "keine Risikoanalyse).")
    parser.add_argument("--version", action="version",
                        version=f"kaskadenkompass {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Modell rechnen und ausgeben")
    p_run.add_argument("input", help="Eingabe-JSON-Datei")
    p_run.add_argument("--format", choices=["text", "json", "svg", "nachweis"],
                       default="text", help="Ausgabeformat (Standard: text)")
    p_run.add_argument("--out", default=None, help="Ausgabepfad (sonst stdout)")
    p_run.add_argument("--ascii", action="store_true",
                       help="Sonderzeichen durch ASCII ersetzen")
    p_run.add_argument("--template", default=None,
                       help="Vorlagenname oder -pfad fuer das Nachweis-Format")
    p_run.add_argument("--force", action="store_true",
                       help="Vorhandene Ausgabedatei ueberschreiben")
    p_run.set_defaults(func=cmd_run)

    p_val = sub.add_parser("validate", help="Eingabe nur pruefen")
    p_val.add_argument("input", help="Eingabe-JSON-Datei")
    p_val.set_defaults(func=cmd_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:
        return int(exc.code) if exc.code is not None else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
