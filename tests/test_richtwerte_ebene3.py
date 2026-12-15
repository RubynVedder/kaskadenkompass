"""Ebene 3: Plausibilitaet mit Richtwerten (Abschnitt 13a).

Die Richtwerte dienen nur der Plausibilitaet, nicht als Auslegungsgrundlage.
Alle Werte sind synthetisch gekennzeichnet. Quellen mit der Einschaetzung
"Schwach" werden nur hier in Testfaellen mit Beispielcharakter verwendet, nie
als Begruendung in Ausgaben des Werkzeugs. Jeder Fall verweist im Kommentar auf
die Tabellenzeile aus Abschnitt 13a.
"""

import unittest

from kaskadenkompass.engine import compute
from kaskadenkompass.model import parse_model

BASE_META = {"name": "Richtwert-Plausibilitaet", "synthetic": True,
             "unit_time": "minutes"}


def build(**sections):
    data = {"schema_version": 2, "meta": dict(BASE_META)}
    for key in ("factors", "outages", "services", "processes", "scenarios",
                "measures"):
        data[key] = sections.get(key, [])
    return compute(parse_model(data))


class TestRichtwerte(unittest.TestCase):
    def test_usv_bridging_time_large_site(self):
        # Tabellenzeile: "Ueberbrueckungszeit USV (grosser Standort)
        #   5 bis 10 Minuten, Herstellerfallstudie (Hoppecke), Mittel".
        # Plausibilitaet: USV mit 10 Minuten Kapazitaet, Last 1/Minute.
        # Rechenweg: t_buf = 0 + 10/1 = 10 (am oberen Rand des Richtwerts).
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 10.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 60.0}])
        self.assertEqual(r.factor_by_id["usv"].tip_time, 10.0)
        self.assertTrue(5.0 <= r.factor_by_id["usv"].tip_time <= 10.0)

    def test_small_generator_runtime(self):
        # Tabellenzeile: "Laufzeit kleiner Aggregate 3 bis 6 Stunden,
        #   ADAC-Ratgeber, Mittel". Zeiteinheit hier Minuten.
        # Plausibilitaet: Tank reicht fuer 180 Minuten (= 3 Stunden, unterer Rand).
        # Rechenweg: Diesel 180 Einheiten, Verbrauch 1/Minute -> t_buf = 180.
        r = build(
            factors=[{"id": "diesel", "kind": "buffer", "initial": 180.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "diesel", "start": 0.0,
                      "end": 600.0}])
        self.assertEqual(r.factor_by_id["diesel"].tip_time, 180.0)

    def test_server_room_overheating_window(self):
        # Tabellenzeile: "Kritische Temperatur fuer CPUs - Ueberhitzung moeglich
        #   nach einigen Minuten bei 30 bis 35 Grad, Herstellerblog (Vertiv),
        #   SCHWACH". Nur Beispielcharakter, nie Begruendung in Ausgaben.
        # Plausibilitaet: zulaessiger Anstieg 35 Grad, 5 Grad/Minute ab Ausfall.
        # Rechenweg: t_rise = 0 + 35/5 = 7 Minuten ("einige Minuten").
        r = build(
            factors=[{"id": "cpu_raum", "kind": "thermal", "max_rise": 35.0,
                      "rise_rate": 5.0}],
            outages=[{"id": "o", "factor": "cpu_raum", "start": 0.0,
                      "end": 60.0}])
        self.assertEqual(r.factor_by_id["cpu_raum"].tip_time, 7.0)


if __name__ == "__main__":
    unittest.main()
