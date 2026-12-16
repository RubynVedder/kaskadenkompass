"""Ebene 1: Golden-Tests mit Handrechnung (Abschnitt 13a, wichtigster Teil).

Jede Regel aus Abschnitt 5 der Arbeitsanweisung hat mindestens einen Fall,
Grenzfaelle eingeschlossen (Ende des Intervalls, Gleichstand beim Wurzelfaktor,
Unterbrechung der Karenzzeit). Der Rechenweg steht jeweils als Kommentar; die
Erwartungswerte sind von Hand nachgerechnet.
"""

import unittest

from kaskadenkompass.engine import (compute, criticality_sort_key,
                                     factor_state_at, process_state_at,
                                     service_state_at)
from kaskadenkompass.model import parse_model

BASE_META = {"name": "T", "synthetic": True, "unit_time": "minutes"}


def build(**sections):
    data = {"schema_version": 2, "meta": dict(BASE_META)}
    for key in ("factors", "outages", "services", "processes", "scenarios",
                "measures"):
        data[key] = sections.get(key, [])
    return compute(parse_model(data))


class TestBuffer(unittest.TestCase):
    def test_depletion_time(self):
        # 5.1: Puffer 120, Verbrauch 1/Zeit, Ausfall 0..360.
        # Rechenweg: t_buf = start + initial/burn_rate = 0 + 120/1 = 120.
        # Erwartet (13a, Ebene 1 Beispiel): Faktor gekippt bei 120.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 120.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 360.0}])
        self.assertEqual(r.factor_by_id["usv"].tip_time, 120.0)

    def test_buffer_outlasts_outage(self):
        # 5.1 Grenzfall: Puffer nicht aufgebraucht vor Intervallende.
        # Rechenweg: t_buf = 0 + 120/1 = 120, aber Intervall endet bei 100.
        # Versorgung ist vorher zurueck -> Faktor kippt nie.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 120.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 100.0}])
        fr = r.factor_by_id["usv"]
        self.assertIsNone(fr.tip_time)
        self.assertEqual(factor_state_at(fr, 50.0), "impaired")
        self.assertEqual(factor_state_at(fr, 150.0), "intact")

    def test_depletion_equals_end(self):
        # 5.1 Grenzfall: t_buf faellt genau auf das Intervallende.
        # Rechenweg: t_buf = 0 + 100/1 = 100 = end -> gekippt bei 100.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 100.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 100.0}])
        self.assertEqual(r.factor_by_id["usv"].tip_time, 100.0)

    def test_no_outage_never_tips(self):
        # 5.1: Ohne Ausfallintervall kein Aufbrauchen -> Faktor kippt nie.
        r = build(factors=[{"id": "usv", "kind": "buffer", "initial": 120.0,
                            "burn_rate": 1.0}])
        self.assertIsNone(r.factor_by_id["usv"].tip_time)

    def test_no_recharge_during_outage(self):
        # 5.1: Der Puffer laedt sich waehrend des Ausfalls nicht auf.
        # Rechenweg: tip bei 120. Bei t=60 (vor tip) ist der Faktor
        # beeintraechtigt, nie wieder intakt; bei t=200 bleibt er gekippt.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 120.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 360.0}])
        fr = r.factor_by_id["usv"]
        self.assertEqual(factor_state_at(fr, 60.0), "impaired")
        self.assertEqual(factor_state_at(fr, 120.0), "tipped")
        self.assertEqual(factor_state_at(fr, 200.0), "tipped")


class TestDuplicateOutage(unittest.TestCase):
    def test_two_outages_same_factor_rejected(self):
        with self.assertRaises(Exception) as cm:
            build(factors=[{"id": "usv", "kind": "buffer", "initial": 120.0,
                            "burn_rate": 1.0}],
                  outages=[{"id": "o1", "factor": "usv", "start": 0.0, "end": 50.0},
                           {"id": "o2", "factor": "usv", "start": 200.0, "end": 400.0}])
        self.assertIn("nur ein", str(cm.exception.__dict__) + str(cm.exception))


class TestThermal(unittest.TestCase):
    def test_reached_within_interval(self):
        # 5.2: max_rise 35, rise 0.5, Ausfall 0..360.
        # Rechenweg: t_rise = 0 + 35/0.5 = 70 (<= 360) -> gekippt bei 70.
        r = build(
            factors=[{"id": "temp", "kind": "thermal", "max_rise": 35.0,
                      "rise_rate": 0.5}],
            outages=[{"id": "o", "factor": "temp", "start": 0.0, "end": 360.0}])
        self.assertEqual(r.factor_by_id["temp"].tip_time, 70.0)

    def test_not_reached_outside_interval(self):
        # 5.2 Grenzfall: Erreichen ausserhalb des Intervalls.
        # Rechenweg: t_rise = 0 + 35/0.05 = 700 > 360.
        # Versorgung vorher zurueck -> kippt nicht.
        r = build(
            factors=[{"id": "temp", "kind": "thermal", "max_rise": 35.0,
                      "rise_rate": 0.05}],
            outages=[{"id": "o", "factor": "temp", "start": 0.0, "end": 360.0}])
        self.assertIsNone(r.factor_by_id["temp"].tip_time)


class TestPhysicalRatio(unittest.TestCase):
    def test_min_physical_ratio_tips_earlier(self):
        # 5.4: Faktor kippt, wenn das Ausgangsverhaeltnis min_physical_ratio
        # erreicht. Puffer 100, Verbrauch 1, mpr 0.2, Ausfall 0..1000.
        # Rechenweg: tip = start + initial*(1-mpr)/burn = 0 + 100*0.8/1 = 80.
        # (Depletion waere erst bei 100; die Schwelle 0.2 kippt frueher.)
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 100.0,
                      "burn_rate": 1.0, "min_physical_ratio": 0.2}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 1000.0}])
        self.assertEqual(r.factor_by_id["usv"].tip_time, 80.0)

    def test_threshold_reached_exactly_tips(self):
        # 5.4 Grenze (Punkt 1): erreicht man min_physical_ratio exakt, ist der
        # Faktor gekippt. Puffer 100, Verbrauch 1, mpr 0.5, Ausfall 0..1000.
        # Rechenweg: tip = 0 + 100*(1-0.5)/1 = 50. Bei t=50 ist ratio = 0.5 =
        # min_physical_ratio -> gekippt.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 100.0,
                      "burn_rate": 1.0, "min_physical_ratio": 0.5}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 1000.0}])
        fr = r.factor_by_id["usv"]
        self.assertEqual(fr.tip_time, 50.0)
        self.assertEqual(factor_state_at(fr, 50.0), "tipped")

    def test_threshold_just_above_not_tipped(self):
        # 5.4 Grenze (Punkt 1): knapp oberhalb der Schwelle noch nicht gekippt.
        # Gleicher Faktor, tip = 50. Bei t = 49.9 ist ratio ~0.501 > 0.5 ->
        # nur beeintraechtigt, nicht gekippt.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 100.0,
                      "burn_rate": 1.0, "min_physical_ratio": 0.5}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 1000.0}])
        fr = r.factor_by_id["usv"]
        self.assertEqual(factor_state_at(fr, 49.9), "impaired")

    def test_zero_ratio_matches_5_1(self):
        # 5.4 + 5.1: mpr = 0 muss identisch zu 5.1 sein.
        # Rechenweg: tip = 0 + 120*(1-0)/1 = 120 = t_buf.
        r = build(
            factors=[{"id": "usv", "kind": "buffer", "initial": 120.0,
                      "burn_rate": 1.0, "min_physical_ratio": 0.0}],
            outages=[{"id": "o", "factor": "usv", "start": 0.0, "end": 360.0}])
        self.assertEqual(r.factor_by_id["usv"].tip_time, 120.0)


class TestFailoverDelay(unittest.TestCase):
    def test_without_delay(self):
        # 5.5 (neu): ohne Verzoegerung. Faktor kippt 50 -> Dienst faellt 50.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 50.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["f"]}])
        self.assertEqual(r.service_by_id["s"].fail_time, 50.0)

    def test_with_delay(self):
        # 5.5 (neu): mit Verzoegerung. Faktor kippt 50, failover_delay 10.
        # Rechenweg: max(50) + 10 = 60.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 50.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["f"], "failover_delay": 10.0}])
        self.assertEqual(r.service_by_id["s"].fail_time, 60.0)

    def test_chain_of_two_services_with_delay(self):
        # 5.5 (neu): Kette von zwei Diensten mit Verzoegerung.
        # Faktor f kippt 40. s1 (delay 5) faellt max(40)+5 = 45.
        # s2 haengt an s1 (delay 5) -> max(45)+5 = 50.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            services=[{"id": "s1", "criticality": "HIGH",
                       "depends_on_factors": ["f"], "failover_delay": 5.0},
                      {"id": "s2", "criticality": "HIGH",
                       "depends_on_services": ["s1"], "failover_delay": 5.0}])
        self.assertEqual(r.service_by_id["s1"].fail_time, 45.0)
        self.assertEqual(r.service_by_id["s2"].fail_time, 50.0)

    def test_minimum_over_multiple_dependencies(self):
        # 5.5: bei mehreren Abhaengigkeiten zaehlt die FRUEHESTE (min).
        # a kippt 30, b kippt 70 -> Dienst faellt min(30,70) = 30, Wurzel a.
        r = build(
            factors=[{"id": "a", "kind": "buffer", "initial": 30.0,
                      "burn_rate": 1.0},
                     {"id": "b", "kind": "buffer", "initial": 70.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "oa", "factor": "a", "start": 0.0, "end": 360.0},
                     {"id": "ob", "factor": "b", "start": 0.0, "end": 360.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["a", "b"]}])
        self.assertEqual(r.service_by_id["s"].fail_time, 30.0)
        self.assertEqual(r.service_by_id["s"].root_factor, "a")

    def test_dependency_without_outage_is_ignored(self):
        # 5.5: eine Abhaengigkeit ohne Ausfall kippt nie und wird im Minimum
        # ignoriert; schon der gekippte Faktor laesst den Dienst ausfallen.
        # f_down kippt 40, f_up (kein Ausfall) nie -> Dienst faellt bei 40.
        r = build(
            factors=[{"id": "f_down", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0},
                     {"id": "f_up", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f_down", "start": 0.0,
                      "end": 360.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["f_down", "f_up"]}])
        self.assertEqual(r.service_by_id["s"].fail_time, 40.0)
        self.assertEqual(r.service_by_id["s"].root_factor, "f_down")

    def test_service_without_dependencies_never_fails(self):
        # 5.5: Dienst ohne Abhaengigkeiten faellt nie aus.
        r = build(services=[{"id": "s", "criticality": "LOW"}])
        self.assertIsNone(r.service_by_id["s"].fail_time)

    def test_no_reset_function_remains(self):
        # Aenderung 1: die Ruecksetzfunktion (sustained_failure_time) ist
        # entfernt und existiert nirgends mehr.
        import kaskadenkompass.engine as engine
        import kaskadenkompass.rules as rules
        self.assertFalse(hasattr(engine, "sustained_failure_time"))
        self.assertFalse(hasattr(rules, "sustained_failure_time"))


class TestServiceAndProcess(unittest.TestCase):
    def test_blocked_by_service(self):
        # 5.6: Prozess blockiert, weil ein Dienst ausfaellt.
        # Rechenweg: Faktor f kippt bei 40 -> Dienst s faellt bei 40 ->
        # Prozess p blockiert bei 40.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["f"]}],
            processes=[{"id": "p", "criticality": "CRITICAL",
                        "sla_minutes": 10.0, "depends_on_services": ["s"]}])
        self.assertEqual(r.process_by_id["p"].first_tipping_point, 40.0)

    def test_blocked_by_factor_directly(self):
        # 5.6: Prozess blockiert durch direkten Faktor.
        # Rechenweg: Faktor f kippt bei 30 -> Prozess p (direkt) blockiert 30.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 30.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            processes=[{"id": "p", "criticality": "CRITICAL",
                        "sla_minutes": 10.0, "depends_on_factors": ["f"]}])
        self.assertEqual(r.process_by_id["p"].first_tipping_point, 30.0)

    def test_not_blocked_by_mere_impairment(self):
        # 5.6: Blosse Beeintraechtigung blockiert keinen Prozess.
        # Rechenweg: Puffer 120/1, Ausfall 0..100 -> Puffer reicht, kippt nie.
        # Bei t=50 ist der Faktor nur beeintraechtigt (remaining 70, ratio 0.58),
        # der Dienst noch nicht ausgefallen, der Prozess nicht blockiert.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 120.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 100.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["f"]}],
            processes=[{"id": "p", "criticality": "CRITICAL",
                        "sla_minutes": 10.0, "depends_on_services": ["s"]}])
        self.assertEqual(factor_state_at(r.factor_by_id["f"], 50.0), "impaired")
        self.assertEqual(service_state_at(r, "s", 50.0), "up")
        self.assertEqual(process_state_at(r, "p", 50.0), "ok")
        # ...und auch nach dem Ende (100) nicht: der Puffer hat gereicht.
        self.assertEqual(process_state_at(r, "p", 100.0), "ok")
        self.assertEqual(factor_state_at(r.factor_by_id["f"], 100.0), "intact")

    def test_first_tipping_vs_first_physical_separate(self):
        # 5.6: first_tipping_point und first_physical_tipping getrennt.
        # Dienst s haengt an temp (kippt 70) mit failover_delay 30 -> F(s)=100.
        # Prozess p haengt an s und direkt an usv (kippt 120).
        # first_tipping_point = B(p) = min(F(s)=100, usv 120) = 100.
        # first_physical_tipping = fruehester Kipp-Zeitpunkt aller erreichenden
        #   Faktoren (temp ueber s = 70, usv direkt = 120) = 70.
        r = build(
            factors=[{"id": "temp", "kind": "thermal", "max_rise": 35.0,
                      "rise_rate": 0.5},
                     {"id": "usv", "kind": "buffer", "initial": 120.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o1", "factor": "temp", "start": 0.0, "end": 360.0},
                     {"id": "o2", "factor": "usv", "start": 0.0, "end": 360.0}],
            services=[{"id": "s", "criticality": "MEDIUM",
                       "depends_on_factors": ["temp"], "failover_delay": 30.0}],
            processes=[{"id": "p", "criticality": "HIGH", "sla_minutes": 10.0,
                        "depends_on_services": ["s"],
                        "depends_on_factors": ["usv"]}])
        pr = r.process_by_id["p"]
        self.assertEqual(pr.first_tipping_point, 100.0)
        self.assertEqual(pr.first_physical_tipping, 70.0)

    def test_chained_service_dependency(self):
        # 5.6: Dienst faellt, weil ein Dienst, von dem er abhaengt, faellt.
        # Rechenweg: f kippt 40 -> vpn faellt 40 -> kasse (haengt an vpn) 40.
        r = build(
            factors=[{"id": "f", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            services=[{"id": "vpn", "criticality": "MEDIUM",
                       "depends_on_factors": ["f"]},
                      {"id": "kasse", "criticality": "HIGH",
                       "depends_on_services": ["vpn"]}])
        self.assertEqual(r.service_by_id["kasse"].fail_time, 40.0)
        self.assertEqual(r.service_by_id["kasse"].root_factor, "f")


class TestRootFactor(unittest.TestCase):
    def test_tie_broken_by_outage_start(self):
        # 5.7 Gleichstand: zwei Faktoren kippen zur selben Zeit (60).
        # a: initial 50, start 10 -> tip 10+50 = 60.
        # b: initial 40, start 20 -> tip 20+40 = 60.
        # Gleichstand bei 60 -> frueherer Ausfallbeginn gewinnt: a (start 10).
        r = build(
            factors=[{"id": "a", "kind": "buffer", "initial": 50.0,
                      "burn_rate": 1.0},
                     {"id": "b", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "oa", "factor": "a", "start": 10.0, "end": 500.0},
                     {"id": "ob", "factor": "b", "start": 20.0, "end": 500.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["a", "b"]}])
        self.assertEqual(r.service_by_id["s"].fail_time, 60.0)
        self.assertEqual(r.service_by_id["s"].root_factor, "a")

    def test_tie_broken_by_id(self):
        # 5.7 weiterer Gleichstand: gleiche Zeit UND gleicher Ausfallbeginn.
        # alpha: start 0, initial 60 -> tip 60. omega: start 0, initial 60 -> 60.
        # Gleichstand bei 60 und Beginn 0 -> kleinere ID gewinnt: 'alpha'.
        r = build(
            factors=[{"id": "omega", "kind": "buffer", "initial": 60.0,
                      "burn_rate": 1.0},
                     {"id": "alpha", "kind": "buffer", "initial": 60.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o1", "factor": "omega", "start": 0.0, "end": 500.0},
                     {"id": "o2", "factor": "alpha", "start": 0.0, "end": 500.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["omega", "alpha"]}])
        self.assertEqual(r.service_by_id["s"].fail_time, 60.0)
        self.assertEqual(r.service_by_id["s"].root_factor, "alpha")


class TestCriticalityOrder(unittest.TestCase):
    def test_sort_key_order(self):
        # 5.8: CRITICAL vor HIGH vor MEDIUM vor LOW.
        order = ["LOW", "CRITICAL", "MEDIUM", "HIGH"]
        order.sort(key=criticality_sort_key)
        self.assertEqual(order, ["CRITICAL", "HIGH", "MEDIUM", "LOW"])


class TestMeasures(unittest.TestCase):
    def _model_with_measure(self, effective_at):
        # Faktor f kippt 40 -> Dienst s faellt 40 -> Prozess p blockiert 40.
        # Szenario sz deckt den Ausfall von f ab; Massnahme m bezieht sich auf sz.
        return build(
            factors=[{"id": "f", "kind": "buffer", "initial": 40.0,
                      "burn_rate": 1.0}],
            outages=[{"id": "o", "factor": "f", "start": 0.0, "end": 360.0}],
            services=[{"id": "s", "criticality": "HIGH",
                       "depends_on_factors": ["f"]}],
            processes=[{"id": "p", "criticality": "CRITICAL",
                        "sla_minutes": 10.0, "depends_on_services": ["s"]}],
            scenarios=[{"id": "sz", "title": "X", "outage_ids": ["o"]}],
            measures=[{"id": "m", "title": "M", "addresses_scenarios": ["sz"],
                       "effective_at": effective_at, "rationale": "r",
                       "risk_analysis_ref": "RA"}])

    def test_timely_measure(self):
        # 5.9: effective_at 30 <= erster Blockierungszeitpunkt 40 -> rechtzeitig.
        r = self._model_with_measure(30.0)
        m = r.measures[0]
        self.assertEqual(m.deadline, 40.0)
        self.assertTrue(m.timely)

    def test_late_measure(self):
        # 5.9: effective_at 50 > Blockierungszeitpunkt 40 -> verspaetet.
        r = self._model_with_measure(50.0)
        self.assertFalse(r.measures[0].timely)


if __name__ == "__main__":
    unittest.main()
