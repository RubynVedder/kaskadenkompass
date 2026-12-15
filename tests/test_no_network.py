"""Kein Netzwerkzugriff (Abschnitt 10 + 11).

Zwei Pruefungen:
1. Kein Quelltext des Pakets importiert eine Netzwerk-/Prozess-Bibliothek.
2. Ein kompletter Lauf oeffnet keine Socket-Verbindung (socket wird gesperrt).
"""

import json
import os
import socket
import unittest

PACKAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                           "kaskadenkompass")
EXAMPLE = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                       "examples", "synthetic_standort.json")

FORBIDDEN_IMPORTS = ("socket", "http", "urllib", "requests", "ftplib",
                     "telnetlib", "asyncio", "subprocess", "pickle",
                     "smtplib", "xmlrpc")


class TestNoForbiddenImports(unittest.TestCase):
    def test_sources_have_no_network_imports(self):
        offenders = []
        for name in os.listdir(PACKAGE_DIR):
            if not name.endswith(".py"):
                continue
            path = os.path.join(PACKAGE_DIR, name)
            with open(path, "r", encoding="utf-8") as handle:
                for lineno, line in enumerate(handle, 1):
                    stripped = line.strip()
                    if stripped.startswith(("import ", "from ")):
                        for mod in FORBIDDEN_IMPORTS:
                            if (stripped.startswith(f"import {mod}")
                                    or stripped.startswith(f"from {mod}")):
                                offenders.append(f"{name}:{lineno}: {stripped}")
        self.assertEqual(offenders, [], f"Verbotene Importe: {offenders}")


class TestNoSocketAtRuntime(unittest.TestCase):
    def test_full_run_opens_no_socket(self):
        from kaskadenkompass import (render_json, render_nachweis, render_svg,
                                      render_text)
        from kaskadenkompass.engine import compute
        from kaskadenkompass.gaps import detect_gaps
        from kaskadenkompass.model import parse_model

        original = socket.socket

        def forbidden(*args, **kwargs):
            raise AssertionError("Socket-Verbindung ist verboten (Abschnitt 10).")

        socket.socket = forbidden
        try:
            with open(EXAMPLE, "r", encoding="utf-8") as handle:
                model = parse_model(json.load(handle))
            result = compute(model)
            gaps = detect_gaps(model, result)
            render_text.render(result, gaps)
            render_json.render(result, gaps)
            render_svg.render(result, gaps)
            render_nachweis.render(result,
                                   render_nachweis.load_template("default"))
        finally:
            socket.socket = original


if __name__ == "__main__":
    unittest.main()
