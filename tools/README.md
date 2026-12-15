# tools/ — Hilfsskripte (nicht Teil des Pakets)

Diese Skripte gehoeren **nicht** zum installierbaren Paket `kaskadenkompass`.
Sie nutzen nur die Standardbibliothek und greifen **nicht** auf das Netz zu.

## outage_import.py

Spielt Ausfallintervalle aus einer lokalen CSV-Ereignisliste in eine
**synthetische** Kaskadenkompass-Eingabe ein. Puffer, Dienste und Kipp-Schwellen
bleiben synthetisch (`"synthetic": true`); nur Zeitpunkt und Dauer der Ausfaelle
stammen aus der Ereignisliste.

```
python3 tools/outage_import.py --base BASIS.json --events EREIGNISSE.csv \
    --out /pfad/ausserhalb/repo/eingabe.json
```

CSV-Format (Kopfzeile Pflicht; Spaltennamen via `--factor-col/--start-col/--end-col`):

```
factor,start,end
usv,0,360
raum_temp,0,120
```

Regeln:
- Die Ereignisdatei muss **lokal** vorliegen (vom Nutzer heruntergeladen). Das
  Skript laedt nichts herunter.
- Die **Ausgabedatei muss ausserhalb des Repositorys** liegen (wird geprueft) —
  es kommen keine importierten Rohdaten ins Repo.
- Mehrere Ereignisse je Faktor werden konservativ zu einem Intervall
  `[min(start), max(end)]` zusammengefasst (Modellregel: ein Ausfallintervall je
  Faktor).
- Das Ergebnis wird vor dem Schreiben gegen das Modell validiert.

## Hinweis zu den BNetzA-Einzelstoerungsdaten

Die BNetzA-Daten liegen als XLSX vor. Da nur die Standardbibliothek erlaubt ist,
exportiere die benoetigten Spalten vorher aus der XLSX nach CSV (Zeitpunkt und
Dauer bzw. start/end). Die Spaltenzuordnung richtet sich nach der
FNN-Erfassungssystematik (siehe `docs/datenquellen.md`). Die XLSX-Rohdatei wird
**nicht** ins Repository kopiert.

EAGLE-I (USA) ist derzeit gesperrt (Lizenz unbelegt, siehe
`docs/datenquellen.md`) und daher nicht als Quelle vorgesehen.
