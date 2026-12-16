# Kaskadenkompass by Rubyn AI

🇩🇪 [Deutsche Version](README.md)

**When does your site tip over – and does your resilience plan hold?**
Kaskadenkompass ("cascade compass") calculates minute by minute when buffers (UPS, water, room temperature) run out during an outage, which services fail as a result, which processes get blocked – and whether your measures take effect **in time**. The output is a **draft** resilience plan structure following § 13 (4) of the German KRITIS umbrella act (KRITISDachG), plus a gap report.
Runs fully local: offline, no account, no cloud, no telemetry, Python standard library only. Apache-2.0.

⬇️ **Download:** https://github.com/RubynVedder/kaskadenkompass/releases/latest (ZIP, Python 3.10+ on Windows/Linux/Mac)
🎬 **Explainer video (German):** [https://youtu.be/f3IMbRhpmBg](https://youtu.be/f3IMbRhpmBg)

[![Kaskadenkompass explainer video](docs/thumb.png)](https://youtu.be/f3IMbRhpmBg)

🌐 **Project page:** https://rubynvedder.github.io/kaskadenkompass/

> ⚠️ Model calculation – not a risk analysis under § 12 KRITISDachG and not legal advice. All example data is synthetic.

Sister tool of [KRITIS-CRS](https://github.com/RubynVedder/kritis-crs) (browser-based cascade / emergency-operation simulator).

## The problem

Outages run as a **cascade**: the grid fails, the UPS lasts 120 minutes, then the VPN goes down, then the checkout, then sales stop. Water runs out after 50 minutes – and with it the sprinklers and fire protection. Hardly anyone calculates these chains, and measures such as mobile emergency cooling often only take effect **after** the process has already tipped.

## What it does

1. **Input:** one JSON file with factors (buffer, thermal), services, processes (criticality, SLA), scenarios and measures.
2. **Calculation:** tipping point per factor, failure per service (earliest dependency failure + failover delay), blocking per process – deterministic, byte-for-byte reproducible.
3. **Measure check:** does each measure act before the earliest tipping point of the affected processes? → timely / late / missing evidence.
4. **Gap report** in four severities: uncovered · late · missing · note.
5. **Outputs:** terminal (`text`), interface (`json`), chart (`svg`), resilience plan draft (`nachweis`, Markdown).

## Quick start

```
# unzip, then inside the folder:
python3 -m kaskadenkompass run examples/synthetic_standort.json --format text
python3 -m kaskadenkompass run examples/synthetic_standort.json --format nachweis --out plan.md
python3 -m unittest discover -s tests -p "test_*.py"   # 84 tests
```

Exit codes: `0` success, `1` file/JSON/validation/write error, `2` wrong arguments.
Calculation rules: `docs/rechenregeln.md` (German). Data sources and licences: `docs/datenquellen.md`.

---
Ideas, concepts and implementations in collaboration with Richel Vedder.

Apache-2.0 · © 2026 Rubyn AI
