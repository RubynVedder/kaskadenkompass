# Datenquellen fuer Simulation und Tests (Kurzfassung aus 13a und 13b)

Grundsatz: Keine echten Betreiberangaben im Repository, auch nicht indirekt
abgeleitet. Alle Parameter sind entweder synthetisch (`"synthetic": true`) oder
stammen aus oeffentlichen Quellen, und die Herkunft steht im Datensatz.

Stand dieser Datei: **noch keine externen Daten uebernommen.** Lizenzen sind vor
jeder Uebernahme zu klaeren; Originaldateien werden nicht ins Repository kopiert
(per Skript laden oder mit Quellenangabe beilegen). Abrufdaten sind beim
tatsaechlichen Abruf einzutragen (unten "Abrufdatum: _noch nachzutragen_").

## Netztopologien: keine Fremdquelle
Für Kaskadenkompass werden keine Netzdaten Dritter verwendet. Geprüft und verworfen wurden: Kentucky-Datenbank (Anytown, Net 3, Hanoi: CC BY-NC 4.0; KY1–KY24: keine Lizenz pro Netz), DiTEC-WDN (CC BY 4.0 auf Datensatz-Ebene, Quell-Topologien ungeklärt), Zenodo 11353195 und 10458196 (CC BY 4.0 auf Datensatz-Ebene, enthalten dieselben ungeklärten bzw. NC-Quellen). Eine Ableitung darf nicht freier lizenziert sein als ihre Quelle.
Stattdessen: eigener Generator für synthetische Netze im Code, mit festem Seed. Jedes Netz trägt "synthetic": true und den Vermerk "Eigenentwurf, keine Fremdquelle".

Weitere geprüfte und ausgeschlossene Netz-Datensätze (keine Lizenz verifiziert):
C-Town, D-Town, L-Town, Modena, Balerma, EXN, Richmond, Rome, Jilin, New York,
Battle-of-Water-Netze. Irische Netzdaten sind gesetzlich nicht offen (Art. 2 e
RL 2019/1024); offen sind nur Versorgungszonen, und diese sind kein Leitungsnetz.

Der Generator liegt in `kaskadenkompass/netgen.py` (Ring-, Maschen- und
Baumnetze; Knoten, Leitungen, Puffer). Tests laufen gegen die generierten Netze
(`tests/test_netgen.py`). Es liegen keine `.inp`-Dateien aus Fremdquellen im Repo.

**Offene Punkte (Topologie):** keine lizenzgeprüfte Fremd-Topologie vorhanden;
Kentucky-Lizenz pro Netz (KY1–KY24) offen; Irland nur Zonen, kein Leitungsnetz.

Die frueher als moegliche Topologiequellen notierten Datensaetze (13b.1
SimBench/open-MaStR/SciGRID, 13b.4 Multi-Domain) werden durch diese Entscheidung
**nicht** als Topologiequelle verwendet; sie bleiben nur als gepruefte, nicht
genutzte Referenz dokumentiert. Die BNetzA-Ausfalldaten (13b.2) bleiben als
reine Kalibrierung von Zeitpunkt und Dauer erlaubt.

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
| **EAGLE-I (ORNL, USA)** | County-Stromausfaelle, 15-Minuten-Raster, ab 2014 | **Nicht belegt** (siehe Pruefprotokoll unten) | **Nicht verwenden.** **Wird ganz entfernt, falls keine Lizenz belegt werden kann.** |

**EAGLE-I Lizenz-Pruefprotokoll (Stand 2026-12-15):**

- OSTI 1975202 (EAGLE-I 2014-2022) und OSTI 1975203 (Information/Metadaten-DOI):
  HTTP 200, **kein** Feld "Access & Use" / "Rights" / "License" / "Terms of use".
- ORNL-DOI-Seiten `doi.ccs.ornl.gov/ui/doi/435` und `/436`: HTTP 200, aber
  Wartungsseite ("Constellation ... unplanned downtime") - kein Lizenzfeld
  lesbar. **Spaeter erneut pruefen.**
- data.gov (`catalog.data.gov/dataset?q=EAGLE-I`): kein EAGLE-I-Treffer; das
  gemeldete **CC BY 4.0** fuer die **korrelierte** Version (aggregiert mit
  DOE-417 + Bevoelkerung) ist damit **unbestaetigt**. Selbst wenn bestaetigt,
  gilt es fuer den korrelierten Datensatz, nicht zwingend fuer die Rohdaten.
- Metadaten-DOI 10.13139/ORNLNCCS/1975203 bzw. Globus-Download: Lizenzfeld noch
  nicht eingesehen.

Fazit: Fuer die **Rohdaten** ist keine Lizenz belegt. Ergebnis mit Datum hier
nachtragen, sobald eine Quelle (ORNL-DOI-Seite nach Wartung, Globus oder die
bestaetigte data.gov-Version) eine Lizenz zeigt. Bleibt der Nachweis aus, wird
der EAGLE-I-Eintrag entfernt.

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
  Dataset* (DOI 10.21227/2m92-9f70, Autoren Okeukwu-Ogbonnaya, Enderami, Sutley,
  Amariucai, IEEE DataPort).
- Lizenz: **CC BY 4.0** — auf der Datensatzseite selbst geprueft am **2026-12-15**;
  das Lizenzfeld zeigt "Creative Commons Attribution" mit Link auf
  creativecommons.org/licenses/by/4.0/. Die DOI auf der Seite ist 10.21227/2m92-9f70.
- **Warnung:** Der DOI-Resolver `dx.doi.org/10.21227/2m92-9f70` leitete am
  2026-12-15 auf einen **anderen** Datensatz um (Slug
  "hetero-functional-graph-interconnected-systems-within-3-communities"). Vor
  einer Zitierung die DOI-Aufloesung pruefen; die Lizenz wurde ueber die
  direkte Seite (nicht ueber den Resolver) bestaetigt.
- Status: Verwendbar mit Namensnennung (README). Dateien liegen hinter
  IEEE-DataPort-Login; auf Dateiebene nicht geprueft.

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

## 13b.7 Nicht uebernehmbare Kataloge

- **O-Kat (OpenKRITIS): nicht uebernehmbar und keine Quelle.** Keine Lizenz, nur
  Copyright-Vermerk. Es werden **keine IDs und keine Texte** daraus in das
  Repository uebernommen.

Siehe auch `docs/ebene2_topologie.md`.
