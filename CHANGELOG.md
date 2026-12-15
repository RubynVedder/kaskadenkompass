# Changelog

## Version 2 (Schema 2) — Stand 2026-12-15

Name festgelegt (2026-12-15); Vorab-Check PyPI (JSON-API 404) und GitHub
(`gh search repos`, angemeldet) ohne Treffer. Code-Lizenz **Apache-2.0**
festgelegt (2026-12-15), `LICENSE` enthaelt den vollstaendigen Text.


Umsetzung der Arbeitsanweisung Version 2. Aenderungen gegenueber Version 1:

1. **Karenzzeit entfaellt.** Ersetzt durch `failover_delay` je Dienst (5.5). Die
   Ruecksetzfunktion `sustained_failure_time` wurde entfernt.
2. **Kipp-Regel Puffer:** gekippt, sobald das Ausgangsverhaeltnis
   `min_physical_ratio` erreicht *oder unterschreitet* (5.4).
3. **Prozesse** koennen optional `depends_on_factors` tragen (3, 5.6); unbekannte
   Faktor-IDs sind ein Validierungsfehler.
4. **`schema_version` ist 2.** Version 1 wird mit Migrationshinweis abgelehnt.
5. **SVG:** nur der SVG-Namensraum `xmlns` ist am Wurzelelement erlaubt; verboten
   sind `href`, `xlink:href`, `src`, `url(...)`, `@import`, `script`,
   `foreignObject`, `on*`-Attribute und externe Schriften. Ein Test prueft das.
6. **Thermische Faktoren:** `max_temp` -> `max_rise` (zulaessiger Anstieg);
   `min_physical_ratio` gilt nur fuer Puffer (sonst Validierungsfehler).
7. **Dienstausfall korrigiert:** `F(d) = min(Ausfall der Abhaengigkeiten) +
   failover_delay` (fruehester, nicht spaetester Ausfall). Grund: 5.6 verlangt,
   dass schon ein gekippter Faktor den Dienst ausfallen laesst. (Die in einer
   Zwischenstufe gebaute max-Variante wurde damit zurueckgenommen.)
8. **Determinismus:** keine Zeitstempel, feste Sortierung, Zahlen auf zwei
   Nachkommastellen gerundet, unendliche Werte als `nie`. Golden-Tests
   vergleichen byte-genau.
9. **Disclaimer** fuer die JSON-Ausgabe woertlich festgelegt (6.2).
10. **Datenquellen und Lizenzen** in `docs/datenquellen.md` (13a/13b). Der
    Multi-Domain-Datensatz ist CC BY 4.0; SciGRID wird nicht verwendet, bis seine
    Datenlizenz belegt ist.
11. **Namenspruefung** im README nur als "bestaetigt" oder "nicht bestaetigt",
    nie als "frei" (0).

### Golden-Dateien
Alle vier Golden-Dateien wurden mit Schema 2 neu erzeugt. Inhaltliche Gruende:
`first_physical_tipping` wird jetzt ueber den gesamten Abhaengigkeits-Abschluss
bestimmt; Zahlen sind auf zwei Nachkommastellen gerundet; das Beispiel nutzt
`failover_delay` und `max_rise`; `meta.sources` kam hinzu.

## Version 1
Erste Umsetzung (nicht veroeffentlicht).
