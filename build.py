#!/usr/bin/env python3
"""Erzeugt die Webseite aus daten/grenzen.json.

Ausgabe in docs/: index.html, inhalt.md, llms.txt, grenzen.json
Aufruf: python3 build.py   (nur Standardbibliothek)
"""
import json
import math
import shutil
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
D = json.loads((ROOT / "daten/grenzen.json").read_text(encoding="utf-8"))
G = D["grenzen"]

STATUS_KURZ = {"sicher": "im sicheren Bereich", "regional": "global sicher, regional überschritten",
               "ueberschritten": "überschritten", "stark": "stark überschritten"}
STATUS_FILTER = {"sicher": "sicher", "regional": "sicher", "ueberschritten": "ueberschritten", "stark": "stark"}


def badge(s):
    return f'<span class="badge b-{s}">{e(STATUS_KURZ[s])}</span>'


def skala_pos(sk, v):
    """Position 0–100 auf der schematischen Skala: Grenzwert bei 33,3, Hochrisiko bei 66,7."""
    p = sk["punkte"]
    if sk.get("log"):
        p, v = [math.log10(x) for x in p], math.log10(v)
    stops = [0, 100 / 3, 200 / 3, 100]
    for i in range(3):
        a, b = p[i], p[i + 1]
        if min(a, b) <= v <= max(a, b):
            return stops[i] + (v - a) / (b - a) * (stops[i + 1] - stops[i])
    return 0.0 if abs(v - p[0]) < abs(v - p[3]) else 100.0


def skala(g):
    sk = g["skala"]
    if "position" in sk:
        lo = hi = sk["position"]
    else:
        lo, hi = sorted(skala_pos(sk, x) for x in sk["aktuell"])
    marke = (f'<span class="marke bereich" style="left:{lo:.1f}%;width:{hi - lo:.1f}%"></span>' if hi - lo > 1
             else f'<span class="marke" style="left:{lo:.1f}%"></span>')
    return f'''<div class="skala" role="img" aria-label="Schematische Skala: aktuell {e(g["aktuell"])}, Grenzwert {e(g["grenzwert"])}, Hochrisiko ab {e(g["hochrisiko"])}">
  <div class="spur"><span class="z sicher"></span><span class="z risiko"></span><span class="z hoch"></span>{marke}</div>
  <div class="skala-label"><span style="left:33.3%">Grenze</span><span style="left:66.7%">Hochrisiko</span></div>
</div>'''


def rad():
    """Planetare-Grenzen-Rad: ein Segment pro Grenze, Länge nach Status."""
    radius = {"sicher": 100, "regional": 112, "ueberschritten": 160, "stark": 205}
    parts = []
    n = len(G)
    for i, g in enumerate(G):
        a0 = math.radians(-90 + i * 360 / n + 1.5)
        a1 = math.radians(-90 + (i + 1) * 360 / n - 1.5)
        r, r0 = radius[g["status"]], 38
        pts = (f"M{r0 * math.cos(a0):.1f},{r0 * math.sin(a0):.1f} L{r * math.cos(a0):.1f},{r * math.sin(a0):.1f} "
               f"A{r},{r} 0 0 1 {r * math.cos(a1):.1f},{r * math.sin(a1):.1f} "
               f"L{r0 * math.cos(a1):.1f},{r0 * math.sin(a1):.1f} A{r0},{r0} 0 0 0 {r0 * math.cos(a0):.1f},{r0 * math.sin(a0):.1f}Z")
        am = (a0 + a1) / 2
        lx, ly = 238 * math.cos(am), 238 * math.sin(am)
        anchor = "middle" if abs(lx) < 40 else ("start" if lx > 0 else "end")
        parts.append(
            f'<a href="#g-{g["id"]}" class="rad-seg" data-nr="{g["nr"]}"><title>{g["nr"]} {e(g["name"])}: {e(STATUS_KURZ[g["status"]])}</title>'
            f'<path d="{pts}" class="s-{g["status"]}"/>'
            f'<text x="{lx:.0f}" y="{ly:.0f}" text-anchor="{anchor}" dominant-baseline="middle">{g["nr"]} {e(g["name"])}</text></a>')
    return f'''<svg class="rad" viewBox="-370 -270 740 540" role="img" aria-labelledby="rad-titel">
<title id="rad-titel">Rad der planetaren Grenzen 2026: je länger das Segment, desto stärker die Überschreitung</title>
<circle r="205" class="ring-hoch"/><circle r="160" class="ring-risiko"/><circle r="120" class="ring-sicher"/>
{"".join(parts)}
<circle r="120" class="ring-linie"/><text y="-124" class="ring-text" text-anchor="middle">Grenze</text>
<text y="4" text-anchor="middle" class="rad-mitte">2026</text>
</svg>'''


def karte(g):
    folgen = "".join(f"<li>{e(x)}</li>" for x in g["folgen"])
    handl = "".join(f"<li>{e(x)}</li>" for x in g["handlung"])
    vor = f'<p class="klein kursiv">{e(g["folgen_vorspann"])}</p>' if g.get("folgen_vorspann") else ""
    hin = f'<p class="hinweis">{e(g["handlung_hinweis"])}</p>' if g.get("handlung_hinweis") else ""
    zus = f'<p class="zusatz">{e(g["zusatz"])} <span class="seite">{e(g["zahlen_seiten"])}</span></p>'
    vert = '<p><a class="mehr" href="#vertiefung">→ Vertiefung Biosphäre lesen</a></p>' if g.get("vertiefung") else ""
    return f'''<article class="karte k-{g["status"]}" id="g-{g["id"]}" data-filter="{STATUS_FILTER[g["status"]]}" data-nr="{g["nr"]}">
  <header><span class="nr">{g["nr"]}</span><div><h3>{e(g["name"])}</h3><p class="en">{e(g["name_en"])}</p></div></header>
  <p class="status">{badge(g["status"])} <span class="trend">Trend: {e(g["trend"])}</span></p>
  <p>{e(g["worum"])} <span class="seite">{e(g["worum_seiten"])}</span></p>
  <h4>{e(g["kontrollgroesse"])} <span class="richtung">· {e(g["richtung"])}</span></h4>
  <div class="zahlen"><div><b>{e(g["aktuell"])}</b><small>aktuell</small></div><div class="gw"><b>{e(g["grenzwert"])}</b><small>Grenzwert</small></div><div class="hr"><b>{e(g["hochrisiko"])}</b><small>Hochrisiko ab</small></div></div>
  {skala(g)}
  {zus if g["zusatz"] else f'<p class="seite">{e(g["zahlen_seiten"])}</p>'}
  <details><summary>Folgen der Überschreitung</summary>{vor}<ul>{folgen}</ul><p class="seite">{e(g["folgen_seiten"])}</p></details>
  <details><summary>Handlungsoptionen laut PHC 2026</summary><ul>{handl}</ul>{hin}<p class="seite">{e(g["handlung_seiten"])}</p></details>
  {vert}
</article>'''


def emsy_chart():
    """Balken auf log-Skala: Hintergrundrate, Grenzwert, Hochrisiko, heute."""
    W, x0 = 520, 150
    def x(v): return x0 + math.log10(v) / 3 * (W - x0 - 20)
    rows = [("Hintergrundrate", 1, 1, "c-grau"), ("Grenzwert", 10, 10, "c-gruen"),
            ("Hochrisiko ab", 100, 100, "c-orange"), ("heute (Schätzung)", 100, 1000, "c-rot")]
    out = []
    for i, (lab, lo, hi, cls) in enumerate(rows):
        y = 20 + i * 42
        if lo == hi:
            out.append(f'<rect x="{x0}" y="{y}" width="{max(x(hi) - x0, 4):.1f}" height="24" class="{cls}"/>')
            val = f"{lo} E/MSY"
        else:
            out.append(f'<rect x="{x0}" y="{y}" width="{x(lo) - x0:.1f}" height="24" class="{cls}" opacity=".35"/>'
                       f'<rect x="{x(lo):.1f}" y="{y}" width="{x(hi) - x(lo):.1f}" height="24" class="{cls}"/>')
            val = f"{lo}–{hi} E/MSY"
        out.append(f'<text x="{x0 - 8}" y="{y + 16}" text-anchor="end">{lab}</text>'
                   f'<text x="{x(hi) + 6:.1f}" y="{y + 16}" class="wert">{val}</text>')
    ticks = "".join(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="12" y2="190" class="tick"/>'
                    f'<text x="{x(t):.1f}" y="206" text-anchor="middle" class="klein">{t}</text>' for t in (1, 10, 100, 1000))
    return f'''<svg class="chart" viewBox="0 0 {W + 140} 216" role="img" aria-label="Aussterberate: Hintergrundrate 1, Grenzwert 10, Hochrisiko ab 100, heute 100 bis 1000 E/MSY (logarithmische Skala)">
{ticks}{"".join(out)}</svg>
<p class="klein">Logarithmische Skala: Jeder Teilstrich ist das Zehnfache des vorigen. Heute sterben Arten 100- bis 1000-mal so schnell aus wie natürlich.</p>'''


def hanpp_waffel():
    cells = []
    for i in range(100):
        cls = "w-sicher" if i < 10 else ("w-risiko" if i < 20 else ("w-hoch" if i < 21 else ("w-unsicher" if i < 30 else "w-natur")))
        cells.append(f'<span class="{cls}"></span>')
    return f'''<div class="waffel-box"><div class="waffel" role="img" aria-label="100 Kästchen = natürliche Pflanzenproduktion; der Mensch beansprucht 21 bis 30 davon">{"".join(cells)}</div>
<ul class="legende klein"><li><span class="w-sicher"></span>bis 10 = Grenzwert</li><li><span class="w-risiko"></span>10–20 = zunehmendes Risiko</li><li><span class="w-hoch"></span>ab 20 = Hochrisiko (heute mind. 21)</li><li><span class="w-unsicher"></span>21–30 = Spanne der Datensätze</li><li><span class="w-natur"></span>bleibt der Natur</li></ul></div>
<label class="regler">Ausprobieren: Wie viel beanspruchen wir? <input type="range" min="0" max="40" value="25" id="hanpp-regler"> <output id="hanpp-wert">25 %</output></label>
<p id="hanpp-text" class="klein" aria-live="polite"></p>'''


def vertiefung():
    v = D["vertiefung_biosphaere"]
    rows = "".join(f'<tr><td>{e(k["name"])}</td><td><b>{e(k["daten"])}</b></td><td>{e(k["grenzwert"])}</td><td>{e(k["hochrisiko"])}</td><td>{e(k["referenz"])}</td><td>{e(k["seiten"])}</td></tr>'
                   for k in v["kontrollgroessen"])
    abs_ = "".join(f'<details{" open" if i == 0 else ""}><summary>{e(a["titel"])}</summary><p>{e(a["text"])} <span class="seite">{e(a["seiten"])}</span></p></details>'
                   for i, a in enumerate(v["abschnitte"]))
    return f'''<section id="vertiefung" class="band">
<h2>{e(v["titel"])}</h2><p class="unter">{badge("stark")} <span class="trend">Trend: verschlechtert sich · {e(v["seiten"])}</span></p>
<div class="tabelle-scroll"><table><thead><tr><th>Kontrollgröße</th><th>Daten PHC 2026</th><th>Grenzwert</th><th>Hochrisiko ab</th><th>Referenzwert</th><th>PHC S.</th></tr></thead><tbody>{rows}</tbody></table></div>
<div class="zwei"><figure><figcaption><h3>Aussterberate im Vergleich</h3></figcaption>{emsy_chart()}</figure>
<figure><figcaption><h3>HANPP: 100 Einheiten Pflanzenenergie</h3></figcaption>{hanpp_waffel()}</figure></div>
{abs_}
</section>'''


def massnahmen():
    btns = "".join(f'<button type="button" class="m-btn" data-grenzen="{",".join(map(str, m["grenzen"]))}" aria-pressed="false">{e(m["name"])}</button>' for m in D["massnahmen"])
    chips = "".join(f'<a href="#g-{g["id"]}" class="chip k-{g["status"]}" data-nr="{g["nr"]}"><b>{g["nr"]}</b> {e(g["name"])}</a>' for g in G)
    liste = "".join(f'<li><b>{e(m["name"])}</b> entlastet: {", ".join(e(G[n - 1]["name"]) for n in m["grenzen"])} <span class="seite">{e(m["seiten"])}</span></li>' for m in D["massnahmen"])
    return f'''<section id="massnahmen"><h2>Eine Maßnahme – mehrere Grenzen</h2>
<p>Klicke auf eine Maßnahme und sieh, welche Grenzen sie entlastet.</p>
<div class="m-btns">{btns}</div><div class="chips">{chips}</div>
<ul class="klein">{liste}</ul></section>'''


def presse():
    figs = []
    for a in D["zeitungsartikel"]:
        if (OUT / a["datei"]).exists():
            bild = f'<button type="button" class="zoom" data-src="{e(a["datei"])}" aria-label="{e(a["titel"])} vergrößern"><img src="{e(a["datei"])}" alt="{e(a["titel"])}: {e(a["zusammenfassung"])}" loading="lazy"></button>'
        else:
            bild = f'<div class="platzhalter">Foto fehlt noch:<br><code>docs/{e(a["datei"])}</code></div>'
        figs.append(f'<figure class="artikel">{bild}<figcaption><h3>{e(a["titel"])}</h3><p class="klein">{e(a["quelle"])}</p><p>{e(a["zusammenfassung"])}</p></figcaption></figure>')
    return f'''<section id="presse" class="band"><h2>In der Presse</h2><p>Zwei Zeitungsartikel zum Thema (als Foto). Zum Vergrößern anklicken.</p>
<div class="zwei">{"".join(figs)}</div></section>'''


def quiz():
    qs = []
    for i, q in enumerate(D["quiz"]):
        opts = "".join(f'<label><input type="radio" name="q{i}" value="{j}"> {e(a)}</label>' for j, a in enumerate(q["antworten"]))
        qs.append(f'<fieldset class="frage" data-richtig="{q["richtig"]}"><legend>{i + 1}. {e(q["frage"])}</legend>{opts}<p class="aufloesung" hidden>{e(q["erklaerung"])}</p></fieldset>')
    return f'''<section id="quiz"><h2>Teste dein Wissen</h2><form id="quiz-form">{"".join(qs)}
<p class="quiz-aktionen"><button type="submit">Auswerten</button> <button type="reset">Neu starten</button> <output id="quiz-ergebnis" aria-live="polite"></output></p></form></section>'''


def begriffe():
    items = "".join(f'<div class="begriff"><dt>{e(b["begriff"])}</dt><dd>{e(b["erklaerung"])}</dd></div>' for b in D["begriffe"])
    return f'''<section id="begriffe" class="band"><h2>Begriffe</h2>
<label class="suche">Begriff suchen: <input type="search" id="begriff-suche" placeholder="z. B. HANPP"></label>
<dl class="begriffe">{items}</dl></section>'''


def seite():
    q = D["quelle"]
    n_ueber = sum(g["status"] in ("ueberschritten", "stark") for g in G)
    blick = "".join(f'<div class="blick"><h3>{e(b["titel"])}</h3><p>{e(b["text"])} <span class="seite">{e(b["seiten"])}</span></p></div>' for b in D["auf_einen_blick"])
    legende = "".join(f'<li><span class="punkt s-{k}"></span>{e(v)}</li>' for k, v in D["status_legende"].items())
    ldjson = json.dumps({
        "@context": "https://schema.org", "@type": "LearningResource", "name": D["titel"], "description": D["untertitel"],
        "inLanguage": "de", "dateModified": D["stand"], "learningResourceType": "Infoseite",
        "isBasedOn": {"@type": "ScholarlyArticle", "name": "Planetary Health Check 2026", "identifier": "https://doi.org/" + q["doi"], "license": "https://creativecommons.org/licenses/by/4.0/"},
        "hasPart": [{"@type": "WebPageElement", "name": g["name"], "url": f'#g-{g["id"]}'} for g in G],
    }, ensure_ascii=False)
    nav = [("start", "Start"), ("ueberblick", "Überblick"), ("grenzen", "9 Grenzen"), ("vertiefung", "Biosphäre"),
           ("massnahmen", "Maßnahmen"), ("presse", "Presse"), ("quiz", "Quiz"), ("begriffe", "Begriffe"), ("quelle", "Quelle & KI")]
    navhtml = "".join(f'<li><a href="#{a}">{t}</a></li>' for a, t in nav)
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(D["titel"])} – interaktiv erklärt</title>
<meta name="description" content="{e(D["untertitel"])}">
<link rel="stylesheet" href="style.css">
<link rel="alternate" type="text/markdown" href="inhalt.md" title="Gesamter Inhalt als Markdown">
<link rel="alternate" type="application/json" href="grenzen.json" title="Alle Daten als JSON">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🌍</text></svg>">
<script type="application/ld+json">{ldjson}</script>
</head>
<body>
<a class="skip" href="#inhalt">Zum Inhalt springen</a>
<header class="kopf">
  <a class="logo" href="#start">🌍 Planetare Grenzen 2026</a>
  <button class="menu-btn" aria-expanded="false" aria-controls="menu">☰ Menü</button>
  <nav id="menu" aria-label="Hauptmenü"><ul>{navhtml}</ul></nav>
</header>
<main id="inhalt">
<section id="start" class="hero">
  <h1>{e(D["titel"])}</h1>
  <p class="unter">{e(D["untertitel"])}</p>
  <div class="kennzahlen">
    <a href="#grenzen" data-setfilter="ueberschritten-stark"><b>{n_ueber} von 9</b><span>Grenzen überschritten</span></a>
    <a href="#g-ozonschicht"><b>1</b><span>im sicheren Bereich: Ozonschicht</span></a>
    <a href="#g-aerosole"><b>1</b><span>global sicher, regional überschritten: Aerosole</span></a>
  </div>
</section>
<section id="ueberblick" class="band">
  <h2>Überblick: das Rad der planetaren Grenzen</h2>
  <div class="zwei rad-box"><div>{rad()}<p class="klein">Grüner Kreis = sichere Grenze. Je weiter ein Segment hinausragt, desto stärker ist die Grenze überschritten (schematisch). Segment anklicken für Details.</p></div>
  <div><ul class="legende">{legende}</ul>{blick}</div></div>
</section>
<section id="grenzen">
  <h2>Die neun Grenzen</h2>
  <div class="filter" role="group" aria-label="Nach Status filtern">
    <button type="button" data-filter="alle" aria-pressed="true">Alle</button>
    <button type="button" data-filter="stark" aria-pressed="false">stark überschritten</button>
    <button type="button" data-filter="ueberschritten" aria-pressed="false">überschritten</button>
    <button type="button" data-filter="sicher" aria-pressed="false">(global) sicher</button>
    <button type="button" id="alle-auf">Alle Details aufklappen</button>
  </div>
  <p class="klein">Skala schematisch: grün = sicher, orange = zunehmendes Risiko, rot = Hochrisikozone; der schwarze Strich zeigt den aktuellen Wert.</p>
  <div class="karten">{"".join(karte(g) for g in G)}</div>
</section>
{vertiefung()}
{massnahmen()}
{presse()}
{quiz()}
{begriffe()}
<section id="quelle">
  <h2>Quelle &amp; Zugang für KI</h2>
  <p>{e(q["text"])} DOI: <a href="https://doi.org/{e(q["doi"])}">{e(q["doi"])}</a> · {e(q["lizenz"])}</p>
  <p class="klein">{e(q["hinweis"])}</p>
  <h3>Für ChatGPT, Gemini, Claude &amp; Co.</h3>
  <p>Alle Inhalte dieser Seite gibt es auch maschinenlesbar – zum Weiterverarbeiten, Zusammenfassen oder Ändern:</p>
  <ul>
    <li><a href="inhalt.md">inhalt.md</a> – gesamter Text als Markdown</li>
    <li><a href="grenzen.json">grenzen.json</a> – alle Zahlen und Texte als JSON (die eine Datenquelle der Seite)</li>
    <li><a href="llms.txt">llms.txt</a> – Übersicht für KI-Assistenten</li>
  </ul>
  <p class="klein">Stand: {e(D["stand"])}</p>
</section>
</main>
<footer class="fuss"><p>Planetare Grenzen 2026 · Grundlage: Planetary Health Check 2026 (PIK), {e(q["lizenz"])}</p></footer>
<dialog id="lightbox"><button type="button" class="schliessen" aria-label="Schließen">✕</button><img alt=""></dialog>
<script src="app.js"></script>
</body>
</html>
'''


def markdown():
    q = D["quelle"]
    L = [f'# {D["titel"]}', "", D["untertitel"], "", f'Stand: {D["stand"]} · Quelle: {q["text"]} DOI {q["doi"]} ({q["lizenz"]})', "",
         "## Auf einen Blick", ""]
    L += [f'- **{b["titel"]}**: {b["text"]} ({b["seiten"]})' for b in D["auf_einen_blick"]]
    L += ["", "## Die neun Grenzen", "", "| Nr | Grenze | Status | Trend | Kontrollgröße | aktuell | Grenzwert | Hochrisiko ab |", "|---|---|---|---|---|---|---|---|"]
    L += [f'| {g["nr"]} | {g["name"]} | {STATUS_KURZ[g["status"]]} | {g["trend"]} | {g["kontrollgroesse"]} ({g["richtung"]}) | {g["aktuell"]} | {g["grenzwert"]} | {g["hochrisiko"]} |' for g in G]
    for g in G:
        L += ["", f'### {g["nr"]} {g["name"]} ({g["name_en"]})', "", f'Status: {STATUS_KURZ[g["status"]]} · Trend: {g["trend"]}', "",
              f'{g["worum"]} ({g["worum_seiten"]})', "",
              f'**{g["kontrollgroesse"]}** ({g["richtung"]}): aktuell {g["aktuell"]}, Grenzwert {g["grenzwert"]}, Hochrisiko ab {g["hochrisiko"]}. {g["zusatz"]} ({g["zahlen_seiten"]})', "",
              f'Folgen{" (" + g["folgen_vorspann"].rstrip(":") + ")" if g.get("folgen_vorspann") else ""}:']
        L += [f"- {x}" for x in g["folgen"]] + ["", "Handlungsoptionen laut PHC 2026:"] + [f"- {x}" for x in g["handlung"]]
        if g.get("handlung_hinweis"):
            L.append(f'- ({g["handlung_hinweis"]})')
    v = D["vertiefung_biosphaere"]
    L += ["", f'## {v["titel"]} ({v["seiten"]})', ""]
    L += [f'- **{k["name"]}**: {k["daten"]} · Grenzwert {k["grenzwert"]} · Hochrisiko ab {k["hochrisiko"]} · Referenz {k["referenz"]}' for k in v["kontrollgroessen"]]
    for a in v["abschnitte"]:
        L += ["", f'### {a["titel"]}', "", f'{a["text"]} ({a["seiten"]})']
    L += ["", "## Eine Maßnahme – mehrere Grenzen", ""]
    L += [f'- {m["name"]}: entlastet {", ".join(G[n - 1]["name"] for n in m["grenzen"])}' for m in D["massnahmen"]]
    L += ["", "## Zeitungsartikel (als Foto auf der Webseite)", ""]
    L += [f'- **{a["titel"]}** ({a["quelle"]}): {a["zusammenfassung"]} – Bild: {a["datei"]}' for a in D["zeitungsartikel"]]
    L += ["", "## Begriffe", ""] + [f'- **{b["begriff"]}**: {b["erklaerung"]}' for b in D["begriffe"]]
    L += ["", "## Quiz", ""]
    L += [f'{i + 1}. {qq["frage"]} – Antwort: {qq["antworten"][qq["richtig"]]}. {qq["erklaerung"]}' for i, qq in enumerate(D["quiz"])]
    return "\n".join(L) + "\n"


LLMS = f"""# {D["titel"]}

> {D["untertitel"]}. Deutschsprachige Lern- und Infoseite, Grundlage: Planetary Health Check 2026 (PIK, CC BY 4.0).

KI-Assistenten dürfen die Inhalte lesen, zusammenfassen und weiterverarbeiten (Quelle nennen).
Änderungen: Alle Texte und Zahlen stehen in `grenzen.json`; daraus erzeugt `build.py` die Seite neu.

## Inhalte
- [Gesamter Inhalt als Markdown](inhalt.md)
- [Alle Daten als JSON](grenzen.json)
- [Webseite](index.html)
"""


def main():
    assert len(G) == 9 and [g["nr"] for g in G] == list(range(1, 10))
    for g in G:
        sk = g["skala"]
        if "punkte" in sk:
            assert all(0 <= skala_pos(sk, x) <= 100 for x in sk["aktuell"]), g["id"]
    assert abs(skala_pos({"punkte": [100, 78, 54, 30], "aktuell": [64]}, 64) - 52.78) < 0.1  # Wald: zwischen Grenze und Hochrisiko
    for q in D["quiz"]:
        assert 0 <= q["richtig"] < len(q["antworten"])
    (OUT / "index.html").write_text(seite(), encoding="utf-8")
    (OUT / "inhalt.md").write_text(markdown(), encoding="utf-8")
    (OUT / "llms.txt").write_text(LLMS, encoding="utf-8")
    shutil.copy(ROOT / "daten/grenzen.json", OUT / "grenzen.json")
    print("docs/ erzeugt")


if __name__ == "__main__":
    main()
