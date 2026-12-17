# Kaskadenkompass by Rubyn AI

🇬🇧 [English version](README.en.md)

**Wann kippt Ihr Standort – und hält Ihr Resilienzplan?**
Kaskadenkompass rechnet minutengenau durch, wann bei einem Ausfall Puffer (USV, Wasser, Raumtemperatur) aufgebraucht sind, welche Dienste dadurch ausfallen, welche Prozesse blockieren – und ob Ihre Maßnahmen **rechtzeitig** wirken. Daraus entsteht ein **Entwurf** für den Resilienzplan nach § 13 Abs. 4 KRITISDachG samt Lückenbericht.
Läuft komplett lokal: offline, ohne Konto, ohne Cloud, ohne Telemetrie, nur Python-Standardbibliothek. Apache-2.0.

⬇️ **Download:** https://github.com/RubynVedder/kaskadenkompass/releases/latest (ZIP, Python 3.10+ auf Windows/Linux/Mac)
🎬 **Erklärvideo:** [https://youtu.be/f3IMbRhpmBg](https://youtu.be/f3IMbRhpmBg)

[![Kaskadenkompass Erklärvideo](docs/thumb.png)](https://youtu.be/f3IMbRhpmBg)

🌐 **Projektseite:** https://rubynvedder.github.io/kaskadenkompass/

> ⚠️ Modellrechnung, keine Risikoanalyse nach § 12 KRITISDachG und keine Rechtsberatung. Alle Beispieldaten sind synthetisch.

Schwester-Werkzeug zu [KRITIS-CRS](https://github.com/RubynVedder/kritis-crs) (Kaskaden-/Notbetriebs-Simulator im Browser).

## Welches Problem es löst

Ausfälle laufen als **Kaskade**: Der Strom fällt aus, die USV hält 120 Minuten, dann fällt das VPN, dann die Kasse, dann steht der Verkauf. Das Wasser ist nach 50 Minuten weg – damit die Sprinkleranlage und der Brandschutz. Solche Ketten rechnet im Alltag kaum jemand durch, und Maßnahmen wie eine mobile Notkühlung wirken oft erst, **nachdem** der Prozess schon gekippt ist.

## Was Kaskadenkompass macht

1. **Eingabe:** eine JSON-Datei mit Faktoren (Puffer, thermisch), Diensten, Prozessen (Kritikalität, SLA), Szenarien und Maßnahmen.
2. **Rechnung:** Kipppunkt je Faktor, Ausfall je Dienst (frühester Ausfall der Abhängigkeiten + Failover-Verzögerung), Blockade je Prozess – deterministisch, Byte für Byte reproduzierbar.
3. **Maßnahmen-Check:** wirkt jede Maßnahme vor dem frühesten Kipppunkt der betroffenen Prozesse? → rechtzeitig / verspätet / ohne Nachweis.
4. **Lückenbericht** in vier Schweregraden: ungedeckt · verspätet · fehlt · Hinweis.
5. **Ausgaben:** Terminal (`text`), Schnittstelle (`json`), Diagramm (`svg`), Resilienzplan-Entwurf (`nachweis`, Markdown).

## Schnellstart

```
# ZIP entpacken, im Ordner:
python3 -m kaskadenkompass run examples/synthetic_standort.json --format text
python3 -m kaskadenkompass run examples/synthetic_standort.json --format nachweis --out plan.md
```

## Grenzen und Status (bitte zuerst lesen)

- Kaskadenkompass ist eine **Modellrechnung**, **keine Risikoanalyse** im Sinne
  von § 12 KRITISDachG.
- Es bewertet **nicht**, ob ein Betreiber rechtskonform ist, und klassifiziert
  **keine** Anlage als kritisch.
- Es erzeugt **keine Rechtsberatung**.
- Der Nachweis-Entwurf und die Standardvorlage sind ein **Entwurf** und
  **nicht juristisch geprüft**.
- Es läuft **ohne Netzwerkzugriff, ohne Telemetrie, ohne Cloud-Anbindung** und
  **ohne Abhängigkeiten ausser der Python-Standardbibliothek**.
- **Keine echten Betreiberdaten** im Repository. Alle Beispiele tragen
  `"synthetic": true`.
- **Das Werkzeug misst keine echten Kaskaden.** Externe Ausfallquellen (z. B.
  BNetzA-Störungsdaten) validieren ausschliesslich **Zeitpunkt und Dauer** der
  Ausfälle. Puffer, Dienste, Abhängigkeiten und Kipp-Schwellen bleiben
  synthetisch; das Modell leitet daraus keine real gemessenen Kaskaden ab.

## Installation

Keine Installation nötig. Python 3.10 oder neuer:

```
python3 -m kaskadenkompass --version
```

Optional als Kommando installierbar:

```
pip install .
kaskadenkompass --version
```

## Verwendung

```
kaskadenkompass run EINGABE.json [--format text|json|svg|nachweis] [--out PFAD] [--ascii] [--template NAME_ODER_PFAD] [--force]
kaskadenkompass validate EINGABE.json
kaskadenkompass --version
```

Beispiel:

```
python3 -m kaskadenkompass run examples/synthetic_standort.json --format text
python3 -m kaskadenkompass run examples/synthetic_standort.json --format nachweis --out plan.md
```

Exit-Codes: `0` erfolgreich, `1` Datei-/JSON-/Validierungs-/Schreibfehler,
`2` falsche Kommandozeilenargumente.

## Modell: Dienstausfall mit Failover (Schema-Version 2)

Ein Dienst fällt zum **frühesten** Ausfall einer seiner Abhängigkeiten aus,
zuzüglich seiner eigenen Failover-Verzögerung:

```
F(d) = min(T(f) für Faktorabhängigkeiten, F(e) für Dienstabhängigkeiten) + failover_delay(d)
```

`failover_delay` (je Dienst optional, >= 0, Standard 0) ist die Zeit bis zum
Ausfall nach dem Wegfall einer Abhängigkeit, nicht die Zeit bis zur
Wiederherstellung. Hat ein Dienst keine Abhängigkeiten, fällt er nie aus. Ein
Prozess ist beim frühesten Ereignis blockiert (Dienstausfall oder direkt
gekippter Faktor).

Die Eingabe nutzt **`schema_version: 2`**. Version 1 wird mit einer klaren
Meldung abgelehnt. Thermische Faktoren nutzen `max_rise` (nicht `max_temp`);
`min_physical_ratio` gilt nur für Puffer; Prozesse können `depends_on_factors`
tragen. Zahlen werden auf zwei Nachkommastellen gerundet, nie erreichte Werte als
`nie` ausgegeben. Details in `docs/rechenregeln.md`.

## Ausgaben

- **text**: Zeitleiste, 60 Zeichen breit, mit `--ascii` ohne Sonderzeichen.
- **json**: versioniertes Schema, Schnittstelle für eine spätere, optionale
  Anbindung an KRITIS-CRS. Enthält den Haftungstext wortgleich.
- **svg**: dunkles, farbenblind-freundliches Zeitdiagramm; Zustände zusätzlich
  durch Form unterscheidbar; kein JavaScript, keine externen Referenzen.
- **nachweis**: Markdown-Entwurf des Resilienzplans nach austauschbarer Vorlage.

## Projektstruktur

```
kaskadenkompass/
  kaskadenkompass/      Quellcode (model, engine, Renderer, gaps, templates)
  examples/             synthetisches Beispiel (synthetic: true)
  tests/                unittest, Golden-Dateien
  docs/                 rechenregeln.md (Kurzfassung Abschnitt 5), ebene2_topologie.md
```

## Tests

```
python3 -m unittest discover -s tests -p "test_*.py"
```

Die Golden-Tests mit Handrechnung (Ebene 1, Abschnitt 13a) sind der wichtigste
Teil: jede Regel aus Abschnitt 5 hat mindestens einen Fall, der Rechenweg steht
als Kommentar im Testcode.

## Testdaten

- **Ebene 1**: synthetische, von Hand nachrechenbare Szenarien (siehe
  `tests/test_engine_golden.py`).
- **Ebene 2 (Netztopologie): keine Fremdquelle.** Es werden keine Netzdaten
  Dritter verwendet; Netze werden synthetisch generiert (`kaskadenkompass/netgen.py`,
  Ring/Masche/Baum, fester Seed, Vermerk "Eigenentwurf, keine Fremdquelle").
  Keine `.inp`-Dateien aus Fremdquellen im Repo. Geprüfte und verworfene Quellen
  sowie Ausfallkennzahlen: `docs/datenquellen.md`.
  - Offen: keine lizenzgeprüfte Fremd-Topologie vorhanden; Kentucky-Lizenz pro
    Netz (KY1–KY24) ungeklärt; irische Daten nur Versorgungszonen (kein
    Leitungsnetz).
- **Ebene 3**: Richtwerte nur zur Plausibilität (siehe
  `tests/test_richtwerte_ebene3.py`). Quellen der Einschätzung "Schwach" werden
  nur in Testfällen mit Beispielcharakter verwendet, nie als Begründung in
  Ausgaben.

## Offene Punkte

Noch nicht abgeschlossen:

1. Verhältnis zu KRITIS-CRS: eigenständig, mit späterer optionaler Anbindung.
2. BBK-Vorlage: laut BBK-FAQ (Stand 3. Dezember 2026) noch nicht veröffentlicht;
   bis dahin gilt die Standardvorlage.
3. Ohne Betreiberdaten bleibt das Werkzeug ein Demonstrator; die Rechenregeln
   sind nicht gegen echte Anlagen geprüft.
4. Rechtliche Einordnung des Nachweis-Entwurfs ist nicht geprüft.
5. Spalten der BNetzA-XLSX-Datei: aus der Kopfzeile ableiten und abgleichen.
6. SciGRID: Datenlizenz klären, bis dahin ausgeschlossen.

## Offene Rechtsfragen (ungeklärt)

Diese Punkte sind rechtlich noch **ungeklärt**:

- **Registrierungsfrist:** Quellen nennen unterschiedliche Startpunkte.
- **§ 13 Abs. 5 KRITISDachG:** Textfassungen widersprechen sich.
- **BBK-Vorlage:** laut FAQ vom 3. Dezember 2026 nicht veröffentlicht; seither
  nicht neu geprüft. Bis dahin gilt die Standardvorlage.
- **Nachweis-Entwurf:** juristisch nicht geprüft.

## Namensnennung

Sobald Daten aus den folgenden offenen Quellen tatsächlich übernommen werden,
ist die Namensnennung hier Pflicht (derzeit ist **keine** externe Quelle
übernommen, siehe `docs/datenquellen.md`):

- **SimBench** — Daten unter ODbL (zusätzlich DbCL), Code BSD-3-Clause.
- **open-MaStR / Marktstammdatenregister** — DL-DE-BY-2.0, "Quelle:
  Bundesnetzagentur".
- **Bundesnetzagentur, Einzelstörungsdaten (SAIDI)** — DL-DE-BY-2.0, "Quelle:
  Bundesnetzagentur".
- **Multi-Domain-Datensatz** (DOI 10.21227/2m92-9f70, Okeukwu-Ogbonnaya, IEEE
  DataPort) — CC BY 4.0 (vor Übernahme auf der Seite bestätigen).
- **DWD CDC-OpenData** — CC BY 4.0, Quellenvermerk "Source: Deutscher
  Wetterdienst".

## Lizenz

**Apache-2.0**. Vollständiger Text in
`LICENSE`. Keine Rechtsberatung, keine Gewähr.

---
Ideen, Konzeptionen und Umsetzungen in Zusammenarbeit mit Richel Vedder.

Apache-2.0 · © 2026 Rubyn AI
