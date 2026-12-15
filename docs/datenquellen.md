# Datenquellen fuer Simulation und Tests (Kurzfassung aus 13a und 13b)

Grundsatz: Keine echten Betreiberangaben im Repository, auch nicht indirekt
abgeleitet. Alle Parameter sind entweder synthetisch (`"synthetic": true`) oder
stammen aus oeffentlichen Quellen, und die Herkunft steht im Datensatz.

Stand dieser Datei: **noch keine externen Daten uebernommen.** Lizenzen sind vor
jeder Uebernahme zu klaeren; Originaldateien werden nicht ins Repository kopiert
(per Skript laden oder mit Quellenangabe beilegen). Abrufdaten sind beim
tatsaechlichen Abruf einzutragen (unten "Abrufdatum: _noch nachzutragen_").

## 13a Ebene 3: Richtwerte (nur Plausibilitaet)

Richtwerte und ihre Einstufung stehen in Abschnitt 13a der Arbeitsanweisung und
werden in `tests/test_richtwerte_ebene3.py` mit Verweis auf die Tabellenzeile
genutzt. Quellen der Einschaetzung **"Schwach"** (z. B. Dieselverbrauch aus einem
einzelnen Gebrauchtangebot, CPU-Ueberhitzung aus einem Herstellerblog) duerfen
nur in Testfaellen mit Beispielcharakter vorkommen, **nie als Begruendung in
Ausgaben**. Normen (ASHRAE, DIN EN 50600) sind im Originaltext nicht geprueft.

## 13b.1 Netztopologie

| Quelle | Inhalt | Lizenz | Status fuer Tests |
| --- | --- | --- | --- |
| **SimBench** | Deutsche Benchmark-Netze, Niederspannung bis Hoechstspannung, mit Jahresprofilen | Daten: **ODbL**, Inhalte zusaetzlich **DbCL**; Code (`simbench`): **BSD-3-Clause** | Verwendbar. Namensnennung im Repository ausweisen (README). |
| **open-MaStR** (Marktstammdatenregister) | Anlagen- und Einheitendaten der Bundesnetzagentur | **DL-DE-BY-2.0**, Quellenangabe Bundesnetzagentur | Verwendbar. Nicht vollstaendig; Teile unter Betriebs-/Geschaeftsgeheimnis. |
| **SciGRID** (Strommodell, Uebertragungsnetz ab 220 kV) | Modell aus OpenStreetMap | Code laut Wiki **Apache-2.0**, LICENSE-Datei nicht gefunden; Datenlizenz auf der Projektseite nicht genannt | **Nicht verwenden**, bis die LICENSE-Datei auf git.scigrid.de oder power.scigrid.de gefunden und bestaetigt ist. |

Hinweis: Der Zenodo-Eintrag mit CC BY 4.0 gehoert zu **SciGRID_gas** (Gasnetz)
und gilt nicht fuer das Strommodell.

Grenze: Mittel- und Niederspannungsnetze fehlen flaechendeckend (ueber 880
Verteilnetzbetreiber, keine einheitliche digitale Datengrundlage).

Abrufdatum (je Quelle): _noch nachzutragen_.

## 13b.2 Ausfallereignisse und Kennzahlen

| Quelle | Inhalt | Lizenz | Nutzung |
| --- | --- | --- | --- |
| **Bundesnetzagentur, Einzelstoerungsdaten (SAIDI Strom)** | Versorgungsunterbrechungen ueber drei Minuten in Nieder-/Mittelspannung, XLSX je Berichtsjahr (2013-2024), Stand 09.10.2025. 2024: 164.645 Meldungen von 830 Netzbetreibern. | **DL-DE-BY-2.0** (laut Impressum fuer XLSX-Dateien) | Kalibrierung von Haeufigkeit und Dauer (Nieder-/Mittelspannung). Spalten aus der XLSX-Kopfzeile uebernehmen. |
| **VDE FNN** | Eigene Auswertung der Versorgungsqualitaet | Nicht geprueft | Vergleichswert. Definition weicht von der BNetzA ab, Quelle immer nennen. |
| **US DOE, OE-417** | Stoerungsberichte, Anlage 1 nicht vertraulich, Archiv ab 2000 | US-Bundesquelle | Vergleich der Ereignistypen. Keine deutschen Netze. |
| **EAGLE-I (ORNL, USA)** | County-Stromausfaelle, 15-Minuten-Raster, ab 2014 | **Nicht belegt** (Stand 2026-12-15: ORNL-DOI- und OSTI-Eintraege nennen kein Lizenzfeld; die Datensatz-/Globus-Seite mit dem Lizenzfeld war nicht erreichbar) | **Nicht verwenden**, bis die Lizenz auf der Datensatzseite oder im Globus-Eintrag des jeweiligen Jahres belegt ist. Ergebnis mit Datum hier nachtragen. |

Referenzwert: Die BNetzA meldet fuer 2024 eine Unterbrechungsdauer unter dem
zehnjaehrigen Mittel von 12,7 Minuten je Letztverbraucher. Ein exakter Jahreswert
wird erst uebernommen, wenn er aus der XLSX-Datei selbst belegt ist. Der frueher
genannte Wert 11,7 Minuten ist **nicht belegt und wird nicht verwendet**.

Hoch- und Hoechstspannung haben keine vergleichbare Einzelstoerungsliste; diese
Ebenen bleiben synthetisch.

### 13b.2a BNetzA-Spalten (Ableitung noch offen)

Die Spalten sollen aus der Kopfzeile der Datei `VersUnterbr2024.xlsx` (und der
Vorjahre) abgeleitet und mit der FNN-Erfassungssystematik abgeglichen werden
(VDE-Dokument "Erfassungsschema A und B, 2020").

Status 2026-12-15: **offen.** Weder die XLSX-Datei noch das FNN-Dokument liegen
im Arbeitsbereich vor. Die Spalten werden **nicht geraten**. Vorgehen, sobald die
Datei lokal bereitsteht (vom Nutzer heruntergeladen, nicht von der Software):

1. Kopfzeile der XLSX auslesen und hier woertlich eintragen.
2. Jede Spalte dem FNN-Erfassungsschema A bzw. B (2020) zuordnen.
3. Nur Zeitpunkt und Dauer der Unterbrechungen uebernehmen; keine betreiber-
   oder anlagenbezogenen Felder.

Die Rohdatei wird nicht ins Repository kopiert. Lizenz der XLSX:
Datenlizenz Deutschland - Namensnennung - 2.0, "Quelle: Bundesnetzagentur"
(Namensnennung im README).

## 13b.3 Telekommunikation und Wasser

| Bereich | Quelle und Lizenz | Status fuer Tests |
| --- | --- | --- |
| Wetter | DWD CDC-OpenData, **CC BY 4.0**, Quellenvermerk "Source: Deutscher Wetterdienst" | Verwendbar. Geodatenbereich nicht geprueft. |
| Wasser | Lizenz pro Versorger verschieden: Hamburg DL-DE-BY-2.0, Saarland CC BY 4.0, Winsen ohne Bedingungen, Duesseldorf nicht offen | Verwendbar nur pro Versorger nach Pruefung der Lizenz. **Duesseldorf ausgeschlossen.** |
| Telekommunikation, Mobilfunkkarte | Bundesnetzagentur, ohne Lizenzangabe auf der Seite; Download-Bereich nicht geprueft | **Ausgeschlossen**, bis Bedingungen geprueft sind. |
| Telekommunikation, Stoerungsdaten | Keine offene Datenbank gefunden | **Synthetisch.** |

## 13b.4 Multi-Domain-Datensatz

- Titel: *Community-Focused Resilience: A Multi-Domain Infrastructure Network
  Dataset* (DOI 10.21227/2m92-9f70, Autorin Okeukwu-Ogbonnaya, IEEE DataPort).
- Lizenz: **CC BY 4.0** (laut Lizenzfeld auf der Seite).
- Status: Verwendbar mit Namensnennung. Lizenz vor Uebernahme auf der Seite
  bestaetigen.

## 13b.5 Was synthetisch bleibt

In keiner oeffentlichen Quelle belegt, daher `"synthetic": true`:

- Puffergroessen (USV, Batterien, Tanks),
- Verbrauchs- und Abbrauchsraten,
- Abhaengigkeiten zwischen Diensten und Prozessen,
- Kipp-Schwellen fuer Dienste,
- Failover-Verzoegerungen,
- Ausfaelle in Hoch- und Hoechstspannung,
- Ausfaelle der Telekommunikation.

## 13b.6 Regeln fuer Testdaten

1. Keine nicht oeffentlichen Betreiberdaten, auch nicht indirekt abgeleitet, im
   Repository.
2. Jeder synthetische Wert traegt `"synthetic": true`.
3. Jede Quelle wird mit **Lizenz und Abrufdatum** in dieser Datei dokumentiert.
4. Daten aus SciGRID oder einer Quelle ohne geklaerte Lizenz werden nicht
   uebernommen.
5. Die Namensnennung fuer SimBench, open-MaStR, die Bundesnetzagentur und den
   Multi-Domain-Datensatz steht im README.

Siehe auch `docs/ebene2_topologie.md`.
