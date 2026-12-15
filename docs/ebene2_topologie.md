# Ebene 2: Topologie aus offenen Quellen (Abschnitt 13a)

> **Überholt (Entscheidung 2026-12-15):** Es werden **keine** Netztopologien
> Dritter übernommen. Netze werden synthetisch generiert
> (`kaskadenkompass/netgen.py`). Siehe „Netztopologien: keine Fremdquelle" in
> `docs/datenquellen.md`. Die folgenden Quellen bleiben nur als geprüfte, nicht
> genutzte Referenz stehen.

> Erweiterte Datenquellen (SimBench, SciGRID, open-MaStR, BNetzA-SAIDI u. a.)
> und Testdaten-Regeln siehe `docs/datenquellen.md` (Abschnitt 13b).

Status: **vorbereitet, noch nicht uebernommen.** Vor einer Uebernahme ist die
Lizenz jeder Quelle zu pruefen. Originaldateien werden **nicht** in dieses
Repository kopiert, sondern per Skript geladen oder mit Quellenangabe beigelegt.

## Zulaessige Quellen

### Energieebene: Marktstammdatenregister (MaStR)
- Inhalt: Kraftwerke und Standorte.
- Lizenz: **DL-DE-BY-2.0**. Die **Namensnennung der Bundesnetzagentur ist
  Pflicht** bei jeder Verwendung.
- Zugang: open-MaStR.
- Hinweis: Nur fuer eine synthetische Testtopologie. Keine Zuordnung zu einem
  realen Betreiber in Ausgaben des Werkzeugs.

### Interdependenz-Benchmark: Extended Shelby County
- Inhalt: gekoppelte Netze power, water, gas, telecommunication.
- Eigenschaft: synthetisch, US-bezogen, nur als Testtopologie.
- Lizenz: **vor Uebernahme pruefen.**

### Multi-Domain-Netzwerk mit Kritikalitaetsattributen
- Lizenz und Zugang **vor Uebernahme pruefen.**

## Vorgehen bei Uebernahme
1. Lizenz pruefen und dokumentieren (Datei, Datum, Lizenztext-Fundstelle).
2. Quelle per Skript laden (nicht Teil des netzfreien Hauptwerkzeugs) oder mit
   Quellenangabe beilegen.
3. In das Eingabeformat aus Abschnitt 3 uebersetzen; `synthetic: true` setzen,
   wenn die Topologie synthetisch ist, und die Herkunft in `meta.note` angeben.
4. Pflicht-Namensnennung (MaStR: Bundesnetzagentur) in `meta.note` und in der
   Dokumentation aufnehmen.

## Verbote (Abschnitt 13a)
- Keine Angaben aus nicht oeffentlichen Quellen (Auslegungsunterlagen,
  Lastplaene, Schaltplaene, Ausschreibungen).
- Keine Parameter, die sich einem Betreiber, Standort oder einer Anlage
  eindeutig zuordnen lassen.
- Keine Screenshots oder Auszuege aus Betreiberdokumenten als Testdaten.
