"""Einzige Quelle der Rechenregel-Formulierungen (Abschnitt 5, Version 2).

docs/rechenregeln.md und die Tests pruefen gegen genau diese Konstanten, damit
Code und Dokumentation nicht auseinanderlaufen (Verbesserung 5c / 5.10). Wird
eine Regel geaendert, aendert sich die Konstante hier, und Doku-Test und
rechenregeln.md muessen nachziehen.
"""

SCHEMA_VERSION = 2

# 5.1 Puffer
BUFFER_FORMULA = (
    "T(f) = outage_start + (1 - min_physical_ratio) * initial / burn_rate")
# 5.2 Thermische Faktoren
THERMAL_FORMULA = "t_rise = outage_start + max_rise / rise_rate"
# 5.4 Kipp-Regel (nur Puffer)
TIP_THRESHOLD_RULE = (
    "Ein Puffer gilt als gekippt, sobald R(t) kleiner oder gleich "
    "min_physical_ratio ist.")
# 5.5 Dienstausfall (ersetzt die Karenzzeit): fruehester Ausfall + Verzoegerung
SERVICE_FAILURE_FORMULA = (
    "F(d) = min(T(f) fuer Faktorabhaengigkeiten, F(e) fuer "
    "Dienstabhaengigkeiten) + failover_delay(d)")
# 5.6 Prozessblockierung
PROCESS_FORMULA = (
    "B(p) = min(F(s) fuer Dienste, T(f) fuer direkte Faktoren)")
# 5.7 Wurzelfaktor
ROOT_FACTOR_RULE = (
    "Wurzelfaktor bei Gleichstand: fruehester Ausfallbeginn, dann kleinere ID.")
# 5.8 Kritikalitaet
CRITICALITY_RANKING = (
    "CRITICAL vor HIGH vor MEDIUM vor LOW, innerhalb einer Stufe nach ID")
# 5.9 Massnahmen
MEASURE_RULE = (
    "Eine Massnahme wirkt rechtzeitig, wenn effective_at kleiner oder gleich "
    "dem kleinsten B(p) aller betroffenen Prozesse ist.")
# 5.10 Determinismus
DETERMINISM_RULE = (
    "Gleiche Eingabe ergibt byte-identische Ausgabe; Zahlen auf zwei "
    "Nachkommastellen gerundet; unendliche Werte als 'nie'.")

# alle Formulierungen, die in docs/rechenregeln.md woertlich vorkommen muessen
DOC_INVARIANTS = (
    BUFFER_FORMULA,
    THERMAL_FORMULA,
    TIP_THRESHOLD_RULE,
    SERVICE_FAILURE_FORMULA,
    PROCESS_FORMULA,
    ROOT_FACTOR_RULE,
    CRITICALITY_RANKING,
    MEASURE_RULE,
    DETERMINISM_RULE,
)

# 6.2: woertlich festgelegter Disclaimer-Text (unveraenderlich).
DISCLAIMER_TEXT = (
    "Modellrechnung auf Basis der übergebenen Parameter. Ergebnisse "
    "ersetzen keine Risikoanalyse nach § 12 KRITISDachG und keine "
    "fachliche Prüfung durch den Betreiber.")
