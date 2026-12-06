# Veränderung der Biosphärenintegrität – Planetare Grenze Nr. 2

Interaktive Lernseite (statisch, kein Server-Code): https://ahinueber.github.io/emma/
Grundlage: Planetary Health Check 2026 (PIK, CC BY 4.0), S. 61–67.

## Inhalte ändern (Mensch oder KI)
1. Texte/Zahlen in `daten/biosphaere.json` ändern (einzige Datenquelle).
2. `python3 build.py` ausführen → erzeugt `docs/index.html`, `docs/inhalt.md`, `docs/llms.txt`, `docs/biosphaere.json`.
3. Design: `docs/style.css`, Interaktion: `docs/app.js` (direkt bearbeiten).
4. Committen und pushen – GitHub Pages veröffentlicht `docs/` automatisch.

## Presseartikel (als Foto)
`docs/bilder/zeitungsartikel-1.png`, `-2.png`; Titel/Quelle/Link/Zusammenfassung in `daten/biosphaere.json` → `zeitungsartikel`.
- PIK-Pressemitteilung vom 21.09.2026
- Mongabay, 24.09.2026 (CC BY-NC-ND 4.0: nur unverändert, mit Quellenangabe, nicht kommerziell)

## Lokal ansehen
`python3 -m http.server 8765 -d docs` → http://localhost:8765

## Für KI-Assistenten
`docs/llms.txt`, `docs/inhalt.md` (Volltext), `docs/biosphaere.json` (Daten).
