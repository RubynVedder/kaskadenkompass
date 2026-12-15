# Resilienzplan-Entwurf nach Paragraf 13 Abs. 4 KRITISDachG

> Modellrechnung. Ergebnisse ersetzen keine Risikoanalyse. Vor Verwendung durch den Betreiber fachlich pruefen.

> Das Werkzeug misst keine echten Kaskaden. Externe Ausfallquellen validieren nur Zeitpunkt und Dauer der Ausfaelle; Puffer, Dienste, Abhaengigkeiten und Kipp-Schwellen bleiben synthetisch.

**SYNTHETISCHE DATEN**

Standort: Synthetischer Beispielstandort  
Zeiteinheit: minutes  
Vorlage: default (Entwurf, nicht juristisch geprueft)

## Massnahme m_notstrom

### Massnahme

- Titel: Notstromaggregat mit Anlaufzeit
- ID: m_notstrom
- Wirkzeitpunkt (effective_at): 30.00

### Zugrundeliegende Erwaegungen

Netzersatzanlage ueberbrueckt den Stromausfall nach kurzer Anlaufzeit und stuetzt die USV-abhaengigen Dienste.

### Bezug zur Risikoanalyse

Bezug zur Risikoanalyse: RA-2026-01

### Betroffene Szenarien und Abhaengigkeiten

- Szenario sz_netz: Laengerer Netzausfall
  - Prozess kuehlung: erster Blockierungszeitpunkt 70.00, erster physischer Kipppunkt 70.00
  - Prozess verkauf: erster Blockierungszeitpunkt 125.00, erster physischer Kipppunkt 120.00
- Bewertung: rechtzeitig (Frist 70.00).

> Modellrechnung. Ergebnisse ersetzen keine Risikoanalyse. Vor Verwendung durch den Betreiber fachlich pruefen.

## Massnahme m_klima

### Massnahme

- Titel: Mobile Notkuehlung
- ID: m_klima
- Wirkzeitpunkt (effective_at): 150.00

### Zugrundeliegende Erwaegungen

Mobile Kuehlgeraete begrenzen den Temperaturanstieg im Serverraum.

### Bezug zur Risikoanalyse

Bezug zur Risikoanalyse: RA-2026-02

### Betroffene Szenarien und Abhaengigkeiten

- Szenario sz_waerme: Ausfall der Raumkuehlung
  - Prozess kuehlung: erster Blockierungszeitpunkt 70.00, erster physischer Kipppunkt 70.00
- Bewertung: verspaetet (Frist 70.00).

> Modellrechnung. Ergebnisse ersetzen keine Risikoanalyse. Vor Verwendung durch den Betreiber fachlich pruefen.

## Massnahme m_unvollstaendig

### Massnahme

- Titel: Zusaetzliche USV-Kapazitaet (Entwurf)
- ID: m_unvollstaendig
- Wirkzeitpunkt (effective_at): 20.00

### Zugrundeliegende Erwaegungen

Erweiterung der Batteriekapazitaet, Bezug zur Risikoanalyse noch offen.

### Bezug zur Risikoanalyse

_(kein Bezug zur Risikoanalyse angegeben)_

### Betroffene Szenarien und Abhaengigkeiten

- Szenario sz_netz: Laengerer Netzausfall
  - Prozess kuehlung: erster Blockierungszeitpunkt 70.00, erster physischer Kipppunkt 70.00
  - Prozess verkauf: erster Blockierungszeitpunkt 125.00, erster physischer Kipppunkt 120.00
- Bewertung: rechtzeitig (Frist 70.00).

> Modellrechnung. Ergebnisse ersetzen keine Risikoanalyse. Vor Verwendung durch den Betreiber fachlich pruefen.
