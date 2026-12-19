# LLM-Benchmark – Liam Heilmann

Benchmark von 7 LLMs (0,6B–9B) unter drei Taktungsmodi (Normal, Übertaktet, Untertaktet)
auf 7 Aufgaben (p1–p7). Erzeugt Diagramme (SVG/PNG) und eine Jugend-forscht-Projektseite.

## Struktur
- `Daten/` – Messdaten (JSON/CSV/XLSX, eine Quelle: JSON)
- `make_diagrams.py` – generiert `Diagramme/` (SVG, PNG, `data.js`, `summary.json`, ZIP)
- `Diagramme/index.html` – Jugend-forscht-Projektseite mit Diagramm-Galerie
  (Kurzfassung, Fragestellung, Methodik, Glossar, Ergebnisse, Fazit, Ausblick, Downloads)

## Nutzung
```bash
python3 make_diagrams.py
```
Voraussetzung: ImageMagick (`magick`) im PATH.

Ausgabe in `Diagramme/`. Galerie per `python3 -m http.server` in `Diagramme/` öffnen.

## Veröffentlichung (GitHub Pages)
Die Seite wird aus dem Branch `gh-pages` ausgeliefert (https://liamsilasdercool1.github.io/llm-benchmark/).
Inhalt von `gh-pages`:

- `index.html`, `data.js`, `diagramme.zip` und alle Diagramm-Ordner (aus `Diagramme/`)
- `Daten/` – Kopie der Messdaten für die Download-Links auf der Seite
  (`Daten/daten.zip` enthält JSON, CSV und XLSX)

Zum Aktualisieren:
```bash
python3 make_diagrams.py
git worktree add pages gh-pages        # oder: git checkout gh-pages
cp -r Diagramme/* pages/               # nur die Dateien, die veröffentlicht werden sollen
cp -r Daten pages/
cd pages && git add -A && git commit -m "Update" && git push
```
