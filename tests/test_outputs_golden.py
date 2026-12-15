"""Golden-Datei-Tests fuer die vier Ausgabeformate (Abschnitt 6 + 11).

Die Referenzergebnisse in tests/golden/ stammen aus dem synthetischen Beispiel.
Aenderungen an Golden-Dateien sind bewusst zu begruenden (Abschnitt 11).
"""

import json
import os
import unittest

from kaskadenkompass import render_json, render_nachweis, render_svg, render_text
from kaskadenkompass.engine import compute
from kaskadenkompass.gaps import detect_gaps
from kaskadenkompass.model import parse_model

HERE = os.path.dirname(__file__)
ROOT = os.path.dirname(HERE)
EXAMPLE = os.path.join(ROOT, "examples", "synthetic_standort.json")
GOLDEN = os.path.join(HERE, "golden")


def _read(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _result_and_gaps():
    with open(EXAMPLE, "r", encoding="utf-8") as handle:
        model = parse_model(json.load(handle))
    result = compute(model)
    return model, result, detect_gaps(model, result)


class TestGoldenOutputs(unittest.TestCase):
    def setUp(self):
        self.model, self.result, self.gaps = _result_and_gaps()

    def test_text_golden(self):
        text = render_text.render(self.result, self.gaps, ascii_mode=False)
        self.assertEqual(text, _read(os.path.join(GOLDEN, "synthetic.txt")))

    def test_text_ascii_golden(self):
        text = render_text.render(self.result, self.gaps, ascii_mode=True)
        self.assertEqual(text, _read(os.path.join(GOLDEN, "synthetic.ascii.txt")))
        # section 6.1: --ascii ersetzt alle Sonderzeichen.
        for special in ("█", "▒", "░", "✖"):
            self.assertNotIn(special, text)

    def test_json_golden(self):
        text = render_json.render(self.result, self.gaps)
        self.assertEqual(text, _read(os.path.join(GOLDEN, "synthetic.json")))
        # JSON muss gueltig sein und den Disclaimer wortgleich enthalten.
        obj = json.loads(text)
        self.assertEqual(obj["schema_version"], 2)
        from kaskadenkompass import DISCLAIMER
        self.assertEqual(obj["disclaimer"], DISCLAIMER)

    def test_svg_golden(self):
        text = render_svg.render(self.result, self.gaps)
        self.assertEqual(text, _read(os.path.join(GOLDEN, "synthetic.svg")))

    def test_nachweis_golden(self):
        template = render_nachweis.load_template("default")
        text = render_nachweis.render(self.result, template)
        self.assertEqual(text,
                         _read(os.path.join(GOLDEN, "synthetic.nachweis.md")))


class TestGapReportCoverage(unittest.TestCase):
    def test_every_severity_present(self):
        # Definition of Done (Abschnitt 13): mindestens eine Luecke jeder Schwere.
        _, _, gaps = _result_and_gaps()
        severities = {g.severity for g in gaps}
        self.assertEqual(severities,
                         {"ungedeckt", "verspaetet", "fehlt", "Hinweis"})


class TestSvgSecurity(unittest.TestCase):
    """Punkt 3: SVG als XML parsen, alle Attribute/Referenzen pruefen.

    Erlaubt: nur der Namespace xmlns="http://www.w3.org/2000/svg".
    Verboten: href, src, xlink:href, url(...) auf externe Adressen, @import,
    externe Schriften, Script-Elemente, Event-Attribute (on*).
    """

    def _svg_with_hostile_title(self):
        data = {
            "schema_version": 2,
            "meta": {"name": '<script onload="evil()">x</script>',
                     "synthetic": True, "unit_time": "minutes"},
            "factors": [{"id": "f", "kind": "buffer", "initial": 10.0,
                         "burn_rate": 1.0}],
            "outages": [{"id": "o", "factor": "f", "start": 0.0, "end": 20.0}],
            "services": [], "processes": [], "scenarios": [], "measures": [],
        }
        model = parse_model(data)
        return render_svg.render(compute(model), [])

    def test_parses_as_xml(self):
        import xml.etree.ElementTree as ET
        ET.fromstring(self._svg_with_hostile_title())  # darf nicht werfen

    def test_no_script_no_events_no_external_refs(self):
        import re
        import xml.etree.ElementTree as ET
        svg = self._svg_with_hostile_title()
        root = ET.fromstring(svg)
        for elem in root.iter():
            local = elem.tag.split("}")[-1].lower()
            self.assertNotEqual(local, "script", "Script-Element verboten")
            self.assertNotEqual(local, "foreignObject".lower())
            for attr_name, attr_val in elem.attrib.items():
                name = attr_name.split("}")[-1].lower()
                self.assertFalse(name.startswith("on"),
                                 f"Event-Attribut verboten: {attr_name}")
                self.assertNotIn(name, ("href", "src", "xlink:href"),
                                 f"Referenz-Attribut verboten: {attr_name}")
                lowered = attr_val.lower()
                self.assertNotIn("javascript:", lowered)
                self.assertNotIn("@import", lowered)
                # url(...) auf externe Adressen verboten
                for match in re.findall(r"url\(([^)]*)\)", lowered):
                    self.assertFalse(match.strip().strip("'\"").startswith(
                        ("http://", "https://", "//")),
                        f"externe url()-Referenz verboten: {match}")
                # externe Adressen in Attributwerten generell verboten
                self.assertNotIn("http://", lowered.replace(
                    "http://www.w3.org/2000/svg", ""))
                self.assertNotIn("https://", lowered)

    def test_hostile_title_is_escaped(self):
        svg = self._svg_with_hostile_title()
        # Der boesartige Titel darf nicht als aktives Markup erscheinen.
        self.assertNotIn("<script", svg.replace("&lt;script", ""))
        self.assertNotIn('onload="evil', svg)
        self.assertIn("&lt;script", svg)


class TestDisclaimer(unittest.TestCase):
    def test_disclaimer_is_verbatim(self):
        # Aenderung 9 / 6.2: JSON-Disclaimer ist wortgleich festgelegt.
        from kaskadenkompass import DISCLAIMER
        expected = ("Modellrechnung auf Basis der übergebenen Parameter. "
                    "Ergebnisse ersetzen keine Risikoanalyse nach § 12 "
                    "KRITISDachG und keine fachliche Prüfung durch den "
                    "Betreiber.")
        self.assertEqual(DISCLAIMER, expected)
        model, result, gaps = _result_and_gaps()
        obj = json.loads(render_json.render(result, gaps))
        self.assertEqual(obj["disclaimer"], expected)


class TestNieAndGaps(unittest.TestCase):
    def _model(self):
        # Prozess haengt an einem Dienst ohne Abhaengigkeiten -> faellt nie aus.
        # Szenario/Massnahme ohne betroffene Prozesse.
        data = {
            "schema_version": 2,
            "meta": {"name": "x", "synthetic": True, "unit_time": "minutes"},
            "factors": [{"id": "f", "kind": "buffer", "initial": 10.0,
                         "burn_rate": 1.0}],
            "outages": [{"id": "o", "factor": "f", "start": 0.0, "end": 20.0}],
            "services": [{"id": "s", "criticality": "LOW"}],
            "processes": [{"id": "p", "criticality": "LOW", "sla_minutes": 5.0,
                           "depends_on_services": ["s"]}],
            "scenarios": [{"id": "sz", "title": "leer", "outage_ids": ["o"]}],
            "measures": [{"id": "m", "title": "M", "addresses_scenarios": ["sz"],
                          "effective_at": 1.0, "rationale": "r",
                          "risk_analysis_ref": "RA"}],
        }
        model = parse_model(data)
        result = compute(model)
        return model, result

    def test_infinite_rendered_as_nie(self):
        # 5.10: unendliche Werte werden als "nie" ausgegeben (auch in JSON).
        model, result = self._model()
        gaps = detect_gaps(model, result)
        obj = json.loads(render_json.render(result, gaps))
        proc = next(p for p in obj["processes"] if p["id"] == "p")
        self.assertEqual(proc["first_tipping_point"], "nie")
        self.assertEqual(proc["first_physical_tipping"], "nie")

    def test_measure_without_affected_process_is_hinweis(self):
        # 5.9: Massnahme ohne betroffenen Prozess -> Hinweis.
        model, result = self._model()
        gaps = detect_gaps(model, result)
        self.assertTrue(any(g.id == "m" and g.severity == "Hinweis"
                            for g in gaps))


class TestRounding(unittest.TestCase):
    def test_two_decimals(self):
        # 5.10: Zahlen auf zwei Nachkommastellen gerundet.
        # Puffer 10, burn 3 -> T(f) = 10/3 = 3.333... -> 3.33.
        data = {
            "schema_version": 2,
            "meta": {"name": "x", "synthetic": True, "unit_time": "minutes"},
            "factors": [{"id": "f", "kind": "buffer", "initial": 10.0,
                         "burn_rate": 3.0}],
            "outages": [{"id": "o", "factor": "f", "start": 0.0, "end": 100.0}],
            "services": [], "processes": [], "scenarios": [], "measures": [],
        }
        result = compute(parse_model(data))
        obj = json.loads(render_json.render(result, []))
        self.assertEqual(obj["factors"][0]["tip_time"], 3.33)


class TestDeterminism(unittest.TestCase):
    def test_same_input_same_bytes(self):
        # Verbesserung 5b: gleiche Eingabe -> byte-gleiche Ausgabe.
        m1, r1, g1 = _result_and_gaps()
        m2, r2, g2 = _result_and_gaps()
        tmpl = render_nachweis.load_template("default")
        self.assertEqual(render_text.render(r1, g1),
                         render_text.render(r2, g2))
        self.assertEqual(render_json.render(r1, g1).encode("utf-8"),
                         render_json.render(r2, g2).encode("utf-8"))
        self.assertEqual(render_svg.render(r1, g1), render_svg.render(r2, g2))
        self.assertEqual(render_nachweis.render(r1, tmpl),
                         render_nachweis.render(r2, tmpl))


if __name__ == "__main__":
    unittest.main()
