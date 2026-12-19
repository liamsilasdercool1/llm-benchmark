# LLM-Benchmark – Liam Heilmann

Benchmark von 7 LLMs (0,6B–9B) unter drei Taktungsmodi (Normal, Übertaktet, Untertaktet)
auf 7 Aufgaben (p1–p7). Erzeugt Diagramme (SVG/PNG) und eine Web-Galerie.

## Struktur
- `Daten/` – Messdaten (JSON/CSV/XLSX, eine Quelle: JSON)
- `make_diagrams.py` – generiert `Diagramme/` (SVG, PNG, `data.js`, `summary.json`, ZIP)
- `Diagramme/index.html` – Web-Galerie der Diagramme

## Nutzung
```bash
python3 make_diagrams.py
```
Voraussetzung: ImageMagick (`magick`) im PATH.

Ausgabe in `Diagramme/`. Galerie per `python3 -m http.server` in `Diagramme/` öffnen.

## Veröffentlichung
Die Seite wird aus dem Branch `gh-pages` ausgeliefert:
https://liamsilasdercool1.github.io/llm-benchmark/
