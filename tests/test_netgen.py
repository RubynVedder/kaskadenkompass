"""Tests fuer den synthetischen Netzgenerator (Eigenentwurf, keine Fremdquelle).

Die Testbasis sind generierte Netze (Ring, Masche, Baum), keine Fremd-Topologien
und keine .inp-Dateien. Geprueft werden Gueltigkeit, Rechenbarkeit, Determinismus
und die Pflicht-Kennzeichnung.
"""

import json
import unittest

from kaskadenkompass import netgen
from kaskadenkompass.engine import compute
from kaskadenkompass.model import parse_model


class TestNetgen(unittest.TestCase):
    def test_all_topologies_valid_and_computable(self):
        for topology in netgen.TOPOLOGIES:
            with self.subTest(topology=topology):
                data = netgen.generate(topology=topology, nodes=9, seed=1)
                model = parse_model(data)          # darf nicht werfen
                result = compute(model)            # muss rechenbar sein
                self.assertTrue(model.meta.synthetic)
                self.assertEqual(model.meta.note,
                                 "Eigenentwurf, keine Fremdquelle")
                self.assertEqual(data["schema_version"], 2)
                # der Kernprozess wird im Netzausfall blockiert
                self.assertIsNotNone(
                    result.process_by_id["prozess_kern"].first_tipping_point)

    def test_deterministic_same_seed(self):
        # fester Seed -> byte-identische Ausgabe
        a = json.dumps(netgen.generate("mesh", nodes=12, seed=7), sort_keys=True)
        b = json.dumps(netgen.generate("mesh", nodes=12, seed=7), sort_keys=True)
        self.assertEqual(a, b)

    def test_no_foreign_source_marker(self):
        for topology in netgen.TOPOLOGIES:
            data = netgen.generate(topology=topology, nodes=5, seed=3)
            self.assertIn("Eigenentwurf, keine Fremdquelle", data["meta"]["note"])
            self.assertTrue(data["meta"]["synthetic"])

    def test_rejects_unknown_topology(self):
        with self.assertRaises(ValueError):
            netgen.generate(topology="kentucky", nodes=5, seed=0)

    def test_service_dependencies_are_acyclic(self):
        # Leitungen sind als DAG orientiert (Validierung verbietet Zyklen).
        for topology in netgen.TOPOLOGIES:
            data = netgen.generate(topology=topology, nodes=15, seed=2)
            parse_model(data)  # wuerfe ValidationError bei einem Zyklus


if __name__ == "__main__":
    unittest.main()
