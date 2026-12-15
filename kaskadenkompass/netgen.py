"""Generator fuer synthetische Netze (Eigenentwurf, keine Fremdquelle).

Entscheidung 2026-12-15: Kaskadenkompass verwendet KEINE Netztopologien Dritter
(siehe docs/datenquellen.md). Stattdessen erzeugt dieser Generator deterministisch
(fester Seed) synthetische Netze als Kaskadenkompass-Eingabe (schema_version 2).

Abbildung Netz -> Modell:
- Puffer   -> factors (kind buffer) mit Ausfallintervall,
- Knoten   -> services,
- Leitungen-> Abhaengigkeiten zwischen services (als DAG orientiert, damit keine
             Zyklen entstehen; die physische Netzform steht in meta.note),
- Prozesse -> haengen an End-/Blattknoten.

Jedes erzeugte Netz traegt "synthetic": true und den Vermerk
"Eigenentwurf, keine Fremdquelle". Es werden keine .inp-Dateien oder sonstige
Fremddaten gelesen; der Generator hat keine Netzwerkfunktion und keine
Abhaengigkeit ausser der Standardbibliothek.
"""

from __future__ import annotations

import random

TOPOLOGIES = ("ring", "mesh", "tree")
_CRITICALITY = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
NOTE = "Eigenentwurf, keine Fremdquelle"


def generate(topology: str = "tree", nodes: int = 7, seed: int = 0,
             unit_time: str = "minutes") -> dict:
    """Erzeuge eine synthetische Kaskadenkompass-Eingabe (dict).

    topology: "ring", "mesh" oder "tree". nodes: Anzahl Knoten (>= 1).
    Gleicher (topology, nodes, seed) ergibt byte-identische Ausgabe.
    """
    if topology not in TOPOLOGIES:
        raise ValueError(f"Unbekannte Topologie '{topology}'. "
                         f"Erlaubt: {TOPOLOGIES}.")
    if nodes < 1:
        raise ValueError("nodes muss mindestens 1 sein.")
    rng = random.Random(seed)

    # --- Puffer (factors) mit Ausfaellen -----------------------------------
    factors = [
        {"id": "strom", "kind": "buffer", "initial": 120.0, "burn_rate": 1.0,
         "min_physical_ratio": 0.0},
        {"id": "diesel", "kind": "buffer", "initial": 480.0, "burn_rate": 2.0,
         "min_physical_ratio": 0.0},
    ]
    outages = [
        {"id": "netz", "factor": "strom", "start": 0.0, "end": 600.0},
        {"id": "diesel_leer", "factor": "diesel", "start": 0.0, "end": 600.0},
    ]

    # --- Knoten (services) mit Leitungen (Abhaengigkeiten, DAG) -------------
    services = []
    diesel_node = nodes // 2  # ein mittlerer Knoten haengt zusaetzlich an Diesel
    for i in range(nodes):
        deps_factors: list[str] = []
        deps_services: list[str] = []
        if i == 0:
            deps_factors.append("strom")
        elif topology == "ring":
            deps_services.append(f"node_{i - 1}")          # Kette (azyklisch)
        elif topology == "tree":
            deps_services.append(f"node_{(i - 1) // 2}")    # Elternknoten
        else:  # mesh: 1-2 niedrigere Knoten (haelt die Kanten azyklisch)
            k = rng.randint(1, min(2, i))
            deps_services = [f"node_{j}" for j in sorted(rng.sample(range(i), k))]
        if i == diesel_node and i != 0:
            deps_factors.append("diesel")
        services.append({
            "id": f"node_{i}",
            "criticality": rng.choice(_CRITICALITY),
            "depends_on_factors": deps_factors,
            "depends_on_services": deps_services,
            "failover_delay": float(rng.choice([0, 0, 0, 5, 10])),
        })

    # --- Prozesse haengen am letzten (Blatt-)Knoten ------------------------
    processes = [{
        "id": "prozess_kern",
        "criticality": "CRITICAL",
        "sla_minutes": 60.0,
        "depends_on_services": [f"node_{nodes - 1}"],
        "depends_on_factors": [],
    }]

    scenarios = [{"id": "sz_netz", "title": "Netzausfall", "outage_ids": ["netz"]}]
    measures = [{
        "id": "m_notstrom",
        "title": "Notstromaggregat (synthetisch)",
        "addresses_scenarios": ["sz_netz"],
        "effective_at": 30.0,
        "rationale": "Synthetische Massnahme zu Testzwecken.",
        "risk_analysis_ref": "RA-GEN",
    }]

    meta = {
        "name": f"Synthetisches {topology}-Netz ({nodes} Knoten, Seed {seed})",
        "synthetic": True,
        "unit_time": unit_time,
        "note": NOTE,
        "sources": [NOTE],
    }

    return {
        "schema_version": 2,
        "meta": meta,
        "factors": factors,
        "outages": outages,
        "services": services,
        "processes": processes,
        "scenarios": scenarios,
        "measures": measures,
        "template": "default",
    }
