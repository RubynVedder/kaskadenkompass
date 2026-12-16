# Rechenregeln (Kurzfassung aus Abschnitt 5, Version 2)

Diese Datei fasst Abschnitt 5 der Arbeitsanweisung (Version 2) zusammen. Bei
Widerspruch zwischen Code und Abschnitt 5 gilt Abschnitt 5 (Abschnitt 15). Alle
Zeiten sind in der Einheit aus `meta.unit_time`. Ein Faktor ohne Ausfallintervall
kippt nie. T(f) ist der Kipp-Zeitpunkt eines Faktors f, F(d) der Ausfallzeitpunkt
eines Dienstes d, B(p) der Blockierungszeitpunkt eines Prozesses p. Nie erreichte
Werte sind unendlich.

Die kursiven Regelsaetze stammen woertlich aus `kaskadenkompass/rules.py` und
werden durch `tests/test_docs.py` gegengeprueft.

## 5.1 Puffer
- Ausgangsverhaeltnis: `R(t) = max(0, (initial - burn_rate * (t - outage_start)) / initial)`.
- Kipp-Zeitpunkt:
  *T(f) = outage_start + (1 - min_physical_ratio) * initial / burn_rate*
- Liegt T(f) nach dem Intervallende, kippt der Faktor nicht: Die Versorgung ist
  zurueck, bevor der Puffer erschoepft ist. Bei `burn_rate = 0` kippt er nie.
- Bei `min_physical_ratio = 0` ist T(f) der Zeitpunkt des vollstaendigen
  Aufbrauchens. Kein Nachladen waehrend des Ausfalls.

## 5.2 Thermische Faktoren
- Erreichen des zulaessigen Anstiegs:
  *t_rise = outage_start + max_rise / rise_rate*
- Liegt t_rise nach dem Intervallende, kippt der Faktor nicht,
  sonst T(f) = t_rise. `min_physical_ratio` gilt nicht fuer thermische Faktoren.

## 5.3 Irreversibilitaet
- Gekippte Faktoren bleiben gekippt. Ein spaeteres Intervallende hebt das nicht
  auf.

## 5.4 Kipp-Regel (nur Puffer)
- *Ein Puffer gilt als gekippt, sobald R(t) kleiner oder gleich min_physical_ratio ist.*
- Zwischen Vollfunktion (R = 1) und Kippen liegt der Bereich der
  Beeintraechtigung; er blockiert keine Prozesse (5.6), wird aber in Zeitleiste
  und SVG als beeintraechtigt dargestellt.

## 5.5 Failover-Verzoegerung (ersetzt die Karenzzeit)
- *F(d) = min(T(f) fuer Faktorabhaengigkeiten, F(e) fuer Dienstabhaengigkeiten) + failover_delay(d)*
- Hat d keine Abhaengigkeiten, ist F(d) unendlich.
- Die Verzoegerung wirkt nur einmal je Dienst, nicht kumulativ ueber Ebenen.
  Keine Ruecksetzlogik, kein Zaehler.

## 5.6 Prozesse
- Ein Prozess ist blockiert, wenn ein direkt abhaengiger Dienst ausgefallen oder
  ein direkt abhaengiger Faktor gekippt ist.
- *B(p) = min(F(s) fuer Dienste, T(f) fuer direkte Faktoren)*
- Blosse Beeintraechtigung blockiert keinen Prozess.
- `first_tipping_point` = B(p). `first_physical_tipping` = fruehester T(f) eines
  Faktors, der den Prozess direkt oder ueber Dienste erreicht (sonst unendlich).

## 5.7 Wurzelfaktor
- *Wurzelfaktor bei Gleichstand: fruehester Ausfallbeginn, dann kleinere ID.*

## 5.8 Kritikalitaet
- Sortierreihenfolge: *CRITICAL vor HIGH vor MEDIUM vor LOW, innerhalb einer Stufe nach ID*.

## 5.9 Massnahmen
- Betroffen sind alle Prozesse, deren Abhaengigkeiten (direkt oder ueber Dienste)
  einen Faktor mit einem Ausfallintervall aus dem Szenario enthalten.
- *Eine Massnahme wirkt rechtzeitig, wenn effective_at kleiner oder gleich dem kleinsten B(p) aller betroffenen Prozesse ist.*
- Spaeter: verspaetet. Ohne betroffene Prozesse: Hinweis. Beides im Lueckenbericht.

## 5.10 Ausgabe-Determinismus
- *Gleiche Eingabe ergibt byte-identische Ausgabe; Zahlen auf zwei Nachkommastellen gerundet; unendliche Werte als 'nie'.*
- Listen nach Kritikalitaet (5.8) und danach nach ID. Keine Zeitstempel.
