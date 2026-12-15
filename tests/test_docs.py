"""Verbesserung 5c: Doku wird gegen die Regel-Konstanten gegengeprueft.

docs/rechenregeln.md muss jede Regelformulierung aus kaskadenkompass/rules.py
woertlich enthalten. So koennen Code und Doku nicht auseinanderlaufen.
"""

import os
import unittest

from kaskadenkompass import rules

HERE = os.path.dirname(__file__)
ROOT = os.path.dirname(HERE)
RECHENREGELN = os.path.join(ROOT, "docs", "rechenregeln.md")


class TestDocInvariants(unittest.TestCase):
    def setUp(self):
        with open(RECHENREGELN, "r", encoding="utf-8") as handle:
            self.text = handle.read()

    def test_all_rule_phrases_present(self):
        missing = [phrase for phrase in rules.DOC_INVARIANTS
                   if phrase not in self.text]
        self.assertEqual(missing, [],
                         f"Fehlende Regelformulierungen in rechenregeln.md: "
                         f"{missing}")

    def test_schema_version_is_two(self):
        self.assertEqual(rules.SCHEMA_VERSION, 2)


if __name__ == "__main__":
    unittest.main()
