# Planetare Grenzen 2026 – interaktive Webseite

Statische Webseite (kein Server-Code), Grundlage: Planetary Health Check 2026 (PIK, CC BY 4.0).

## Inhalte ändern (Mensch oder KI)
1. Texte/Zahlen in `daten/grenzen.json` ändern (einzige Datenquelle).
2. `python3 build.py` ausführen → erzeugt `docs/index.html`, `docs/inhalt.md`, `docs/llms.txt`, `docs/grenzen.json`.
3. Design: `docs/style.css`, Interaktion: `docs/app.js` (direkt bearbeiten).

## Zeitungsartikel
Fotos als `docs/bilder/zeitungsartikel-1.jpg` und `-2.jpg` ablegen, Titel/Quelle/Zusammenfassung in
`daten/grenzen.json` → `zeitungsartikel` eintragen, dann `python3 build.py`.

## Lokal ansehen
`python3 -m http.server 8765 -d docs` → http://localhost:8765

## Für KI-Assistenten
`docs/llms.txt`, `docs/inhalt.md` (Volltext), `docs/grenzen.json` (Daten). Ordner `docs/` ist direkt für GitHub Pages geeignet.
