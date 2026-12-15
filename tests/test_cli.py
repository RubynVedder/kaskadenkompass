"""CLI- und Exit-Code-Tests (Abschnitt 8 + 11)."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from kaskadenkompass.__main__ import main

HERE = os.path.dirname(__file__)
ROOT = os.path.dirname(HERE)
EXAMPLE = os.path.join(ROOT, "examples", "synthetic_standort.json")


class TestExitCodes(unittest.TestCase):
    def test_success_exit_zero(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["run", EXAMPLE, "--format", "json"])
        self.assertEqual(code, 0)
        json.loads(out.getvalue())  # stdout ist gueltiges JSON

    def test_validate_exit_zero(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["validate", EXAMPLE])
        self.assertEqual(code, 0)

    def test_warning_still_exits_zero(self):
        # Abschnitt 4/8: unbekannte Felder sind nur Warnungen (stderr) und
        # fuehren NICHT zu Exit-Code 1. Ein Lauf mit Warnung endet mit 0.
        data = {
            "schema_version": 2,
            "meta": {"name": "x", "synthetic": True, "unit_time": "minutes",
                     "farbe": "blau"},  # unbekanntes Feld -> Warnung
            "factors": [{"id": "f", "kind": "buffer", "initial": 10.0,
                         "burn_rate": 1.0}],
            "outages": [{"id": "o", "factor": "f", "start": 0.0, "end": 20.0}],
            "services": [], "processes": [], "scenarios": [], "measures": [],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as handle:
            json.dump(data, handle)
            path = handle.name
        try:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(["run", path, "--format", "json"])
            self.assertEqual(code, 0)                 # Exit 0 trotz Warnung
            self.assertIn("Warnung", err.getvalue())  # Warnung auf stderr
            json.loads(out.getvalue())                # gueltige Ausgabe
        finally:
            os.unlink(path)

    def test_missing_file_exit_one(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["run", "/kein/pfad/datei.json"])
        self.assertEqual(code, 1)
        self.assertIn("nicht lesbar", err.getvalue())

    def test_invalid_json_exit_one(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as handle:
            handle.write("{ kaputt ")
            path = handle.name
        try:
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["run", path])
            self.assertEqual(code, 1)
        finally:
            os.unlink(path)

    def test_validation_failure_exit_one(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as handle:
            json.dump({"schema_version": 2,
                       "meta": {"name": "x", "unit_time": "minutes"}}, handle)
            path = handle.name
        try:
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["run", path])
            self.assertEqual(code, 1)
            self.assertIn("Validierung", err.getvalue())
        finally:
            os.unlink(path)

    def test_bad_arguments_exit_two(self):
        # argparse beendet mit Code 2 bei falschen Argumenten.
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            main(["run", EXAMPLE, "--format", "unsinn"])
        self.assertEqual(ctx.exception.code, 2)


class TestOutputFile(unittest.TestCase):
    def test_no_overwrite_without_force(self):
        # Abschnitt 10: vorhandene Dateien nicht ohne --force ueberschreiben.
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "a.json")
            with open(out_path, "w", encoding="utf-8") as handle:
                handle.write("alt")
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["run", EXAMPLE, "--format", "json",
                             "--out", out_path])
            self.assertEqual(code, 1)
            self.assertIn("existiert bereits", err.getvalue())
            with open(out_path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "alt")  # unveraendert

    def test_force_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "a.json")
            with open(out_path, "w", encoding="utf-8") as handle:
                handle.write("alt")
            code = main(["run", EXAMPLE, "--format", "json", "--out", out_path,
                         "--force"])
            self.assertEqual(code, 0)
            with open(out_path, encoding="utf-8") as handle:
                json.loads(handle.read())


if __name__ == "__main__":
    unittest.main()
