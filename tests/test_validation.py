"""Validierungs-Tests (Abschnitt 4 der Arbeitsanweisung).

Geprueft werden NaN/Infinity, Bool-Werte in Zahlenfeldern, unbekannte Felder
(nur Warnung), kaputte Verweise, Zyklen, falsche Enum-Schreibweise und
Nicht-UTF-8. Fehler werden gesammelt und gemeinsam gemeldet.
"""

import json
import os
import tempfile
import unittest

from kaskadenkompass.model import ValidationError, parse_model

BASE_META = {"name": "T", "synthetic": True, "unit_time": "minutes"}


def model_dict(**sections):
    data = {"schema_version": 2, "meta": dict(BASE_META)}
    for key in ("factors", "outages", "services", "processes", "scenarios",
                "measures"):
        data[key] = sections.get(key, [])
    return data


class TestNumericValidation(unittest.TestCase):
    def test_nan_rejected(self):
        # NaN ist nicht endlich -> Validierungsfehler.
        data = model_dict(factors=[{"id": "f", "kind": "buffer",
                                    "initial": float("nan"), "burn_rate": 1.0}])
        # json would not round-trip NaN with allow_nan=False, so test parse_model
        # directly with a Python float('nan').
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("initial" in e for e in ctx.exception.errors))

    def test_infinity_rejected(self):
        data = model_dict(factors=[{"id": "f", "kind": "buffer",
                                    "initial": float("inf"), "burn_rate": 1.0}])
        with self.assertRaises(ValidationError):
            parse_model(data)

    def test_bool_in_numeric_field_rejected(self):
        # Bool wird in Zahlenfeldern abgelehnt, auch wenn Python es als Zahl sieht.
        data = model_dict(factors=[{"id": "f", "kind": "buffer",
                                    "initial": True, "burn_rate": 1.0}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("initial" in e for e in ctx.exception.errors))


class TestStructuralValidation(unittest.TestCase):
    def test_top_level_must_be_object(self):
        with self.assertRaises(ValidationError):
            parse_model([1, 2, 3])

    def test_unknown_field_is_warning_only(self):
        # Unbekannte Felder: Warnung auf stderr, keine Ablehnung.
        warnings = []
        data = model_dict(factors=[{"id": "f", "kind": "buffer",
                                    "initial": 1.0, "burn_rate": 1.0,
                                    "farbe": "blau"}])
        parse_model(data, warnings)  # darf NICHT werfen
        self.assertTrue(any("farbe" in w for w in warnings))

    def test_bad_enum_spelling(self):
        # Enum-Werte muessen exakt geschrieben sein.
        data = model_dict(services=[{"id": "s", "criticality": "high",
                                     "depends_on_factors": []}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("criticality" in e for e in ctx.exception.errors))

    def test_broken_reference(self):
        # Verweis auf nicht existierenden Faktor -> Fehler.
        data = model_dict(services=[{"id": "s", "criticality": "HIGH",
                                     "depends_on_factors": ["gibtsnicht"]}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("gibtsnicht" in e for e in ctx.exception.errors))

    def test_service_cycle(self):
        # Zyklus in Dienstabhaengigkeiten -> Fehler.
        data = model_dict(services=[
            {"id": "a", "criticality": "HIGH", "depends_on_services": ["b"]},
            {"id": "b", "criticality": "HIGH", "depends_on_services": ["a"]}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("Zyklus" in e for e in ctx.exception.errors))

    def test_outage_start_after_end(self):
        data = model_dict(
            factors=[{"id": "f", "kind": "buffer", "initial": 1.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 10.0, "end": 5.0}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("start" in e for e in ctx.exception.errors))

    def test_two_outages_one_factor(self):
        # Abschnitt 3: Jeder Faktor hat hoechstens ein Ausfallintervall.
        data = model_dict(
            factors=[{"id": "f", "kind": "buffer", "initial": 1.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o1", "factor": "f", "start": 0.0, "end": 5.0},
                     {"id": "o2", "factor": "f", "start": 6.0, "end": 9.0}])
        with self.assertRaises(ValidationError):
            parse_model(data)

    def test_errors_are_collected(self):
        # Mehrere Fehler werden gemeinsam gemeldet, nicht beim ersten Abbruch.
        data = model_dict(
            services=[{"id": "s", "criticality": "falsch",
                       "depends_on_factors": ["fehlt"]}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertGreaterEqual(len(ctx.exception.errors), 2)

    def test_synthetic_is_required(self):
        data = {"schema_version": 2,
                "meta": {"name": "T", "unit_time": "minutes"}}
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("synthetic" in e for e in ctx.exception.errors))

    def test_schema_version_1_rejected_clearly(self):
        # Punkt 4: Version 1 wird abgelehnt, nicht still uebernommen.
        data = model_dict()
        data["schema_version"] = 1
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("schema_version 1" in e
                            for e in ctx.exception.errors))

    def test_process_unknown_factor_is_error(self):
        # Punkt 4: Prozess.depends_on_factors mit unbekannter ID ist ein Fehler.
        data = model_dict(processes=[{"id": "p", "criticality": "HIGH",
                                      "sla_minutes": 10.0,
                                      "depends_on_factors": ["gibtsnicht"]}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("gibtsnicht" in e for e in ctx.exception.errors))

    def test_min_physical_ratio_out_of_range(self):
        # Abschnitt 4: min_physical_ratio liegt zwischen 0 und 1 (einschliesslich).
        # 1.5 bei einem Puffer ist ein Fehler.
        data = model_dict(factors=[{"id": "f", "kind": "buffer", "initial": 10.0,
                                    "burn_rate": 1.0, "min_physical_ratio": 1.5}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("min_physical_ratio" in e
                            for e in ctx.exception.errors))

    def test_min_physical_ratio_on_thermal_is_error(self):
        # Abschnitt 3/5.4: min_physical_ratio ist bei thermischen Faktoren Fehler.
        data = model_dict(factors=[{"id": "t", "kind": "thermal",
                                    "max_rise": 10.0, "rise_rate": 1.0,
                                    "min_physical_ratio": 0.2}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("min_physical_ratio" in e
                            for e in ctx.exception.errors))

    def test_value_out_of_bounds(self):
        # Abschnitt 4: initial > 0 ist Pflicht; 0 ist ein Fehler.
        data = model_dict(factors=[{"id": "f", "kind": "buffer",
                                    "initial": 0.0, "burn_rate": 1.0}])
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("initial" in e for e in ctx.exception.errors))

    def test_value_bounds_all_fields(self):
        # Abschnitt 4: initial>0, burn_rate>0, max_rise>0, rise_rate>0,
        # sla_minutes>0, effective_at>=0, failover_delay>=0.
        def expect_error(sections, needle):
            with self.assertRaises(ValidationError) as ctx:
                parse_model(model_dict(**sections))
            self.assertTrue(any(needle in e for e in ctx.exception.errors),
                            f"{needle}: {ctx.exception.errors}")

        expect_error({"factors": [{"id": "f", "kind": "buffer",
                                   "initial": 1.0, "burn_rate": 0.0}]},
                     "burn_rate")
        expect_error({"factors": [{"id": "t", "kind": "thermal",
                                   "max_rise": 0.0, "rise_rate": 1.0}]},
                     "max_rise")
        expect_error({"factors": [{"id": "t", "kind": "thermal",
                                   "max_rise": 5.0, "rise_rate": 0.0}]},
                     "rise_rate")
        expect_error({"processes": [{"id": "p", "criticality": "LOW",
                                     "sla_minutes": 0.0}]}, "sla_minutes")
        expect_error({"scenarios": [{"id": "sz", "title": "x",
                                     "outage_ids": []}],
                      "measures": [{"id": "m", "title": "M",
                                    "addresses_scenarios": ["sz"],
                                    "effective_at": -1.0}]}, "effective_at")
        expect_error({"factors": [{"id": "f", "kind": "buffer", "initial": 1.0,
                                   "burn_rate": 1.0}],
                      "services": [{"id": "s", "criticality": "LOW",
                                    "depends_on_factors": ["f"],
                                    "failover_delay": -1.0}]}, "failover_delay")

    def test_sources_required_when_not_synthetic(self):
        # Abschnitt 3: meta.sources ist Pflicht, wenn synthetic false ist.
        data = model_dict()
        data["meta"] = {"name": "T", "unit_time": "minutes", "synthetic": False}
        with self.assertRaises(ValidationError) as ctx:
            parse_model(data)
        self.assertTrue(any("sources" in e for e in ctx.exception.errors))

    def test_bad_id_characters(self):
        data = model_dict(factors=[{"id": "Gross-Buchstabe", "kind": "buffer",
                                    "initial": 1.0, "burn_rate": 1.0}])
        with self.assertRaises(ValidationError):
            parse_model(data)


class TestEncoding(unittest.TestCase):
    def test_non_utf8_file_rejected(self):
        # Abschnitt 4 + 8: Nicht-UTF-8-Datei fuehrt zu einem Fehler.
        # Wir schreiben Latin-1-Bytes (0xFF) und lesen sie als UTF-8.
        from kaskadenkompass.__main__ import _load_input
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as handle:
            handle.write(b'{"schema_version": 1, "x": "\xff\xfe"}')
            path = handle.name
        try:
            with self.assertRaises(SystemExit) as ctx:
                _load_input(path)
            self.assertEqual(ctx.exception.code, 1)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
