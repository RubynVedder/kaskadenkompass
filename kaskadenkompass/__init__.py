"""Kaskadenkompass - lokales Kommandozeilenwerkzeug fuer Kaskaden- und
Resilienz-Modellrechnungen nach der Arbeitsanweisung (Stand 2026-12-15).

Dies ist ein eigenstaendiges Werkzeug ohne Netzwerkzugriff. Es ist eine
Modellrechnung und keine Risikoanalyse im Sinne von Paragraf 12 KRITISDachG.
"""

__version__ = "0.2.0"

# Woertlich festgelegter Disclaimer-Text (Abschnitt 6.2). Einzige Quelle:
# kaskadenkompass/rules.py. Wird wortgleich in der JSON-Ausgabe verwendet.
from .rules import DISCLAIMER_TEXT as DISCLAIMER  # noqa: E402

__all__ = ["__version__", "DISCLAIMER"]
