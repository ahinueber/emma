#!/usr/bin/env python3
"""Erzeugt die Webseite „Veränderung der Biosphärenintegrität“ aus daten/biosphaere.json.

Ausgabe in docs/: index.html, inhalt.md, llms.txt, biosphaere.json
Aufruf: python3 build.py   (nur Standardbibliothek)
"""
import json
import math
import re
import shutil
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
D = json.loads((ROOT / "daten/biosphaere.json").read_text(encoding="utf-8"))
K = {k["id"]: k for k in D["kontrollgroessen"]}
ERKLAERT = set()

STATUS_KURZ = {"sicher": "im sicheren Bereich", "regional": "global sicher, regional überschritten",
               "ueberschritten": "überschritten", "stark": "stark überschritten"}


def seite_(s):
    return f' <span class="seite">{e(s)}</span>'


def erklaerte_begriffe(text):
    """Ergänzt bei der ersten Erwähnung kurze, direkt sichtbare Definitionen."""
    out = e(text)
    for b in sorted(D["begriffe"], key=lambda x: len(x["begriff"]), reverse=True):
        term = e(b["begriff"])
        definition = e(b["erklaerung"])
        if b["begriff"] not in ERKLAERT:
            pattern = r"(?<![\w-])(" + re.escape(term) + r")(?![\w-])"
            updated, count = re.subn(
                pattern,
                lambda m: m.group(1) + f' <span class="kurzdefinition">({definition})</span>',
                out, count=1, flags=re.IGNORECASE
            )
            if count:
                out = updated
                ERKLAERT.add(b["begriff"])
    return out


def absaetze(block):
    t = block["text"]
    return "".join(f"<p>{erklaerte_begriffe(x)}{seite_(block['seiten']) if i == len(t) - 1 else ''}</p>" for i, x in enumerate(t))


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


def kontrollkarte(k):
    lo, hi = sorted(skala_pos(k["skala"], x) for x in k["skala"]["aktuell"])
    marke = (f'<span class="marke bereich" style="left:{lo:.1f}%;width:{hi - lo:.1f}%"></span>' if hi - lo > 1
             else f'<span class="marke" style="left:{lo:.1f}%"></span>')
    return f'''<article class="karte k-stark">
  <h3>{e(k["name"])}</h3><p class="richtung">{e(k["richtung"])}</p>
  <div class="zahlen"><div><b>{e(k["aktuell"])}</b><small>aktuell</small></div><div class="gw"><b>{e(k["grenzwert"])}</b><small>Grenzwert</small></div><div class="hr"><b>{e(k["hochrisiko"])}</b><small>Hochrisiko ab</small></div></div>
  <div class="skala" role="img" aria-label="Schematische Skala: aktuell {e(k["aktuell"])}, Grenzwert {e(k["grenzwert"])}, Hochrisiko ab {e(k["hochrisiko"])}">
    <div class="spur"><span class="z sicher"></span><span class="z risiko"></span><span class="z hoch"></span>{marke}</div>
    <div class="skala-label"><span style="left:33.3%">Grenze</span><span style="left:66.7%">Hochrisiko</span></div>
  </div>
  <p class="klein">Referenzwert: {e(k["referenz"])}{seite_(k["seiten"])}</p>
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
    def cls(i):
        return "w-sicher" if i < 10 else "w-risiko" if i < 20 else "w-hoch" if i < 21 else "w-unsicher" if i < 30 else "w-natur"
    cells = "".join(f'<span class="{cls(i)}"></span>' for i in range(100))
    h = D["hanpp_erklaert"]
    return f'''<p class="hanpp-einstieg"><b>Einfach gesagt:</b> HANPP zeigt, wie viel der Pflanzenproduktion der Mensch für Nahrung, Futter, Holz und Energie nutzt – oder durch seine Landnutzung verhindert. Je höher der Wert, desto weniger Pflanzenenergie bleibt den natürlichen Ökosystemen.</p>
<div class="waffel-box"><div class="waffel" role="img" aria-label="100 Kästchen stehen für die natürliche Pflanzenproduktion; der Mensch beansprucht davon 21 bis 30">{cells}</div>
<ul class="legende klein"><li><span class="w-sicher"></span>bis 10 = sicherer Grenzwert</li><li><span class="w-risiko"></span>10–20 = zunehmendes Risiko</li><li><span class="w-hoch"></span>ab 20 = Hochrisiko</li><li><span class="w-unsicher"></span>21–30 = heutige Schätzspanne</li><li><span class="w-natur"></span>nicht vom Menschen beansprucht</li></ul></div>
<label class="regler">Beispielwert verändern: <input type="range" min="0" max="40" value="25" id="hanpp-regler"> <output id="hanpp-wert">25 %</output></label>
<p id="hanpp-text" class="klein" aria-live="polite">Bei 25 % beansprucht der Mensch 25 von 100 Einheiten der natürlichen Pflanzenproduktion.</p>
<details><summary>Was bedeuten NPP und Aneignung genau?</summary><p><b>Nettoprimärproduktion (NPP):</b> {e(h["npp"])}</p><p><b>Aneignung:</b> {e(h["aneignung"])}</p><p><b>Beispiel:</b> {e(h["beispiel"])}{seite_(h["seiten"])}</p></details>'''


def zahlen(abschnitt):
    out = []
    for z in D["zahlen"]:
        if z["abschnitt"] != abschnitt:
            continue
        pre = f'{e(z["praefix"])} ' if z.get("praefix") else ""
        out.append(f'''<div class="zahl"><p><b class="gross">{pre}{z["wert"]} %</b> {e(z["titel"])}</p>
<div class="balken" role="img" aria-label="{z["wert"]} Prozent"><span class="f-{z["farbe"]}" style="--w:{z["wert"]}%"></span></div>
<p class="klein">{e(z["text"])}{seite_(z["seiten"])}</p></div>''')
    return f'<div class="zahlen-grid">{"".join(out)}</div>'


def ursachen():
    arten = list(dict.fromkeys(u["art"] for u in D["ursachen"]))
    btns = '<button type="button" data-art="alle" aria-pressed="true">Alle</button>' + "".join(
        f'<button type="button" data-art="{e(a)}" aria-pressed="false">{e(a)}</button>' for a in arten)
    karten = "".join(
        f'<article class="ursache u-{arten.index(u["art"])}" data-art="{e(u["art"])}">'
        f'<img src="{e(u["bild"])}" alt="{e(u["bild_alt"])}" loading="lazy">'
        f'<div class="ursache-inhalt"><small>{e(u["art"])}</small><b>{e(u["titel"])}</b><p>{e(u["text"])}</p>'
        f'<p class="bildnachweis">Foto: <a href="{e(u["bildlink"])}" target="_blank" rel="noopener">{e(u["bildquelle"])}</a> · {e(u["bildlizenz"])}</p></div></article>'
        for u in D["ursachen"])
    return f'''<h3>Woher kommt die Belastung?</h3>
<div class="filter" role="group" aria-label="Ursachen filtern">{btns}</div>
<div class="ursachen">{karten}</div>'''


def rad():
    """Rad der 9 Grenzen; Thema 2 hervorgehoben, die übrigen grau."""
    radius = {"sicher": 100, "regional": 112, "ueberschritten": 160, "stark": 205}
    G = D["einordnung"]["grenzen"]
    parts = []
    for i, g in enumerate(G):
        a0 = math.radians(-90 + i * 40 + 1.5)
        a1 = math.radians(-90 + (i + 1) * 40 - 1.5)
        r, r0 = radius[g["status"]], 38
        d = (f"M{r0 * math.cos(a0):.1f},{r0 * math.sin(a0):.1f} L{r * math.cos(a0):.1f},{r * math.sin(a0):.1f} "
             f"A{r},{r} 0 0 1 {r * math.cos(a1):.1f},{r * math.sin(a1):.1f} "
             f"L{r0 * math.cos(a1):.1f},{r0 * math.sin(a1):.1f} A{r0},{r0} 0 0 0 {r0 * math.cos(a0):.1f},{r0 * math.sin(a0):.1f}Z")
        am = (a0 + a1) / 2
        lx, ly = 238 * math.cos(am), 238 * math.sin(am)
        anchor = "middle" if abs(lx) < 40 else ("start" if lx > 0 else "end")
        cls = "thema" if g["nr"] == 2 else "andere"
        parts.append(f'<g class="{cls}"><title>{g["nr"]} {e(g["name"])}: {e(STATUS_KURZ[g["status"]])}</title><path d="{d}"/>'
                     f'<text x="{lx:.0f}" y="{ly:.0f}" text-anchor="{anchor}" dominant-baseline="middle">{g["nr"]} {e(g["name"])}</text></g>')
    return f'''<svg class="rad" viewBox="-440 -270 880 540" role="img" aria-labelledby="rad-titel">
<title id="rad-titel">Rad der neun planetaren Grenzen 2026; hervorgehoben: Nr. 2 Biosphäre, stark überschritten</title>
<circle r="205" class="ring-hoch"/><circle r="160" class="ring-risiko"/><circle r="120" class="ring-sicher"/>
{"".join(parts)}
<circle r="120" class="ring-linie"/><text y="-124" class="ring-text" text-anchor="middle">Grenze</text>
<text y="4" text-anchor="middle" class="rad-mitte">2026</text></svg>'''


def presse():
    figs = []
    for a in D["zeitungsartikel"]:
        if (OUT / a["datei"]).exists():
            bild = f'<button type="button" class="zoom" data-src="{e(a["datei"])}" aria-label="Foto vergrößern: {e(a["titel"])}"><img src="{e(a["datei"])}" alt="Foto des Artikels „{e(a["titel"])}“" loading="lazy"></button>'
        else:
            bild = f'<div class="platzhalter">Foto fehlt noch:<br><code>docs/{e(a["datei"])}</code></div>'
        figs.append(f'<figure class="artikel">{bild}<figcaption><h3>{e(a["titel"])}</h3><p class="klein">{e(a["quelle"])}</p><p>{e(a["zusammenfassung"])}</p></figcaption></figure>')
    return "".join(figs)


def quiz():
    qs = []
    for i, q in enumerate(D["quiz"]):
        opts = "".join(f'<label><input type="radio" name="q{i}" value="{j}"> {e(a)}</label>' for j, a in enumerate(q["antworten"]))
        richtige_antwort = e(q["antworten"][q["richtig"]])
        qs.append(f'<fieldset class="frage" data-richtig="{q["richtig"]}" data-richtige-antwort="{richtige_antwort}"><legend>{i + 1}. {e(q["frage"])}</legend>{opts}<p class="quiz-feedback" aria-live="polite" hidden></p><p class="aufloesung" hidden>{e(q["erklaerung"])}</p></fieldset>')
    return f'''<form id="quiz-form">{"".join(qs)}
<p class="quiz-aktionen"><button type="submit">Auswerten</button> <button type="reset">Neu starten</button> <output id="quiz-ergebnis" aria-live="polite"></output></p></form>'''


def messung():
    m = D["messung"]
    return f'''<div class="messmethoden">
  <article class="messkarte"><span class="messnummer">01</span><h3>Aussterberate</h3><b class="messwert">E/MSY</b><p>Sie zählt, wie viele Arten pro Million Arten und Jahr aussterben. Als Datengrundlage dienen vor allem Beobachtungen zu Wirbeltieren und ausgewählten wirbellosen Tieren.</p></article>
  <article class="messkarte"><span class="messnummer">02</span><h3>HANPP</h3><b class="messwert">Prozent der NPP</b><p>Verglichen wird die Pflanzenproduktion, die es ohne Menschen gäbe, mit dem Anteil, den Menschen nutzen oder durch Landnutzung verhindern.</p></article>
  <article class="messkarte"><span class="messnummer">03</span><h3>Modelle und Statistiken</h3><b class="messwert">Mehrere Datensätze</b><p>Forschende verbinden Computermodelle mit Angaben zu Ernten und Landnutzung. Unterschiedliche Methoden erklären, warum die Ergebnisse als Spanne angegeben werden.</p></article>
</div>
<details class="mess-details"><summary>Methoden und Unsicherheiten ausführlich nachlesen</summary><div class="text">{absaetze(m)}</div></details>'''


def sicherheitsbericht():
    b = D["geheimdienstbericht"]
    punkte = "".join(f"<li>{e(x)}</li>" for x in b["kernaussagen"])
    return f'''<article class="sicherheitsbericht">
  <p class="dachzeile">Internationale Perspektive · Großbritannien</p>
  <p class="zeitungslabel">THE GUARDIAN · {e(b["quelle"])}</p>
  <h3>{e(b["schlagzeile"])}</h3>
  <p class="autor">{e(b["autor"])}</p>
  <p>{e(b["zusammenfassung"])}</p>
  <h4>Was steht in der Regierungsanalyse?</h4>
  <ul>{punkte}</ul>
  <p class="hinweis">{e(b["hinweis"])}</p>
  <div class="bericht-links"><a href="{e(b["artikel_url"])}" target="_blank" rel="noopener">Zeitungsartikel im Guardian lesen</a>
  <a href="{e(b["bericht_url"])}" target="_blank" rel="noopener">Offiziellen Regierungsbericht vollständig lesen</a></div>
</article>'''

NAV = [("start", "Start"), ("worum", "Worum geht es?"), ("daten", "Die Daten"), ("messung", "Messung"), ("folgen", "Folgen"),
       ("forschung", "Forschung"), ("handeln", "Handeln"), ("einordnung", "Einordnung"), ("presse", "Presse"),
       ("quiz", "Quiz"), ("begriffe", "Begriffe"), ("quelle", "Quelle & KI")]


def seite():
    q = D["quelle"]
    a, h = K["aussterberate"], K["hanpp"]
    ldjson = json.dumps({
        "@context": "https://schema.org", "@type": "LearningResource", "name": D["titel"], "alternateName": D["titel_en"],
        "description": D["untertitel"], "inLanguage": "de", "dateModified": D["stand"], "learningResourceType": "Infoseite",
        "about": ["Biodiversität", "Planetare Grenzen", "Aussterberate", "HANPP"],
        "isBasedOn": {"@type": "ScholarlyArticle", "name": "Planetary Health Check 2026", "identifier": "https://doi.org/" + q["doi"], "license": "https://creativecommons.org/licenses/by/4.0/"},
    }, ensure_ascii=False)
    nav = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in NAV)
    begr = "".join(f'<div class="begriff"><dt>{e(b["begriff"])}</dt><dd>{e(b["erklaerung"])}</dd></div>' for b in D["begriffe"])
    handl = "".join(f"<li>{e(x)}</li>" for x in D["handlung"])
    kurz = "".join(f"<li>{e(x)}</li>" for x in D["folgen"]["kurz"])
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(D["titel"])} – Planetare Grenze 2</title>
<meta name="description" content="{e(D["untertitel"])}">
<link rel="stylesheet" href="style.css">
<link rel="alternate" type="text/markdown" href="inhalt.md" title="Gesamter Inhalt als Markdown">
<link rel="alternate" type="application/json" href="biosphaere.json" title="Alle Daten als JSON">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🌿</text></svg>">
<script type="application/ld+json">{ldjson}</script>
</head>
<body>
<a class="skip" href="#inhalt">Zum Inhalt springen</a>
<header class="kopf">
  <a class="logo" href="#start"><span class="logo-nr">2</span> Biosphärenintegrität</a>
  <button class="menu-btn" aria-expanded="false" aria-controls="menu">☰ Menü</button>
  <nav id="menu" aria-label="Hauptmenü"><ul>{nav}</ul></nav>
</header>
<main id="inhalt">
<section id="start" class="hero">
  <p class="dachzeile">Planetare Grenze Nr. 2 · {e(D["titel_en"])} · {e(D["seiten"])}</p>
  <h1>{e(D["titel"])}</h1>
  <p class="unter"><span class="badge b-stark">{e(D["status"])}</span> Trend: {e(D["trend"])}</p>
  <div class="kennzahlen">
    <a href="#daten" class="kennzahl">
      <b>{e(a["aktuell"])}</b>
      <span class="kennzahl-titel">Aussterberate heute · Grenzwert: {e(a["grenzwert"])}</span>
      <span class="kennzahl-erklaerung"><strong>E/MSY</strong> bedeutet „Aussterbefälle pro Million Arten und Jahr“. Der Wert zeigt, wie schnell Arten aussterben.</span>
    </a>
    <a href="#hanpp" class="kennzahl">
      <b>{e(h["aktuell"])}</b>
      <span class="kennzahl-titel">HANPP heute · Grenzwert: {e(h["grenzwert"])}</span>
      <span class="kennzahl-erklaerung"><strong>HANPP</strong> steht für „Human Appropriation of Net Primary Production“ (vom Menschen angeeignete Nettoprimärproduktion). Gemeint ist der Anteil der Pflanzenproduktion, den Menschen nutzen oder durch Landnutzung verhindern.</span>
    </a>
    <a href="#einordnung" class="kennzahl">
      <b>7 von 9</b>
      <span class="kennzahl-titel">Planetare Grenzen überschritten</span>
      <span class="kennzahl-erklaerung"><strong>Biosphäre</strong> bedeutet die Gesamtheit aller Lebensräume der Erde. Ihre Vielfalt und ihr Funktionieren sind wichtig für stabiles Leben auf der Erde.</span>
    </a>
  </div>
</section>
<section id="worum" class="band">
  <h2>Worum geht es?</h2>
  <div class="text">{absaetze(D["worum"])}</div>
  {ursachen()}
</section>
<section id="daten">
  <h2>Was zeigen die Daten?</h2>
  <p class="klein">Zwei Kontrollgrößen. Skala schematisch: grün = sicher, orange = zunehmendes Risiko, rot = Hochrisikozone; schraffiert = heutige Spanne.</p>
  <div class="zwei">{"".join(kontrollkarte(k) for k in D["kontrollgroessen"])}</div>
  <div class="zwei">
    <figure><figcaption><h3>Aussterberate im Vergleich</h3></figcaption>{emsy_chart()}</figure>
    <figure id="hanpp"><figcaption><h3>HANPP: 100 Einheiten Pflanzenenergie</h3></figcaption>{hanpp_waffel()}</figure>
  </div>
  <div class="text">{absaetze(D["daten"])}</div>
</section>
<section id="messung" class="band">
  <h2>Wie wird gemessen?</h2>
  <p class="abschnitt-intro">Zwei Kontrollgrößen zeigen unterschiedliche Seiten der Biosphäre. Die wichtigsten Methoden im Überblick:</p>
  {messung()}
</section>
<section id="folgen">
  <h2>Welche Folgen hat das?</h2>
  <ul class="kurz">{kurz}</ul>
  {zahlen("folgen")}
  <div class="text">{absaetze(D["folgen"])}</div>
</section>
<section id="forschung" class="band">
  <h2>Was diskutiert die Forschung?</h2>
  {zahlen("forschung")}
  <div class="text">{absaetze(D["forschung"])}</div>
</section>
<section id="handeln">
  <h2>Was kann man tun?</h2>
  <p>Handlungsoptionen laut PHC 2026:</p>
  <ol class="handlung">{handl}</ol>
  <p class="seite">{e(D["handlung_seiten"])}</p>
</section>
<section id="einordnung" class="band">
  <h2>Einordnung: eine von neun Grenzen</h2>
  <div class="zwei rad-box"><div>{rad()}</div><div><p>{e(D["einordnung"]["text"])}{seite_(D["einordnung"]["seiten"])}</p>
  <p class="klein">Je weiter ein Segment über den grünen Kreis hinausragt, desto stärker ist die Grenze überschritten (schematisch).</p></div></div>
</section>
<section id="presse">
  <h2>In der Presse und in der Politik</h2>
  <p>Wie wird der Verlust der Natur außerhalb der Wissenschaft eingeordnet?</p>
  {sicherheitsbericht()}
  <h3 class="presse-weitere">Weitere Berichte zum Planetary Health Check 2026</h3>
  <div class="zwei">{presse()}</div>
</section>
<section id="quiz" class="band"><h2>Teste dein Wissen</h2>{quiz()}</section>
<section id="begriffe">
  <h2>Begriffe</h2>
  <label class="suche">Begriff suchen: <input type="search" id="begriff-suche" placeholder="z. B. HANPP"></label>
  <dl class="begriffe">{begr}</dl>
</section>
<section id="quelle" class="band">
  <h2>Quelle &amp; Zugang für KI</h2>
  <p>{e(q["text"])} DOI: <a href="https://doi.org/{e(q["doi"])}">{e(q["doi"])}</a> · {e(q["lizenz"])}</p>
  <p class="klein">{e(q["hinweis"])} Presseartikel: {" · ".join(f'<a href="{e(x["url"])}">{e(x["quelle"])}</a>' for x in D["zeitungsartikel"])}</p>
  <h3>Für ChatGPT, Gemini, Claude &amp; Co.</h3>
  <p>Alle Inhalte dieser Seite gibt es auch maschinenlesbar – zum Weiterverarbeiten, Zusammenfassen oder Ändern:</p>
  <ul>
    <li><a href="inhalt.md">inhalt.md</a> – gesamter Text als Markdown</li>
    <li><a href="biosphaere.json">biosphaere.json</a> – alle Zahlen und Texte als JSON (die eine Datenquelle der Seite)</li>
    <li><a href="llms.txt">llms.txt</a> – Übersicht für KI-Assistenten</li>
  </ul>
  <p class="klein">Stand: {e(D["stand"])}</p>
</section>
</main>
<footer class="fuss"><p>{e(D["titel"])} · Grundlage: Planetary Health Check 2026 (PIK), {e(q["lizenz"])}</p></footer>
<dialog id="lightbox"><button type="button" class="schliessen" aria-label="Schließen">✕</button><img alt=""></dialog>
<script src="app.js"></script>
</body>
</html>
'''


def markdown():
    q = D["quelle"]
    L = [f'# {D["titel"]} ({D["titel_en"]})', "", D["untertitel"], "",
         f'Status: {D["status"]} · Trend: {D["trend"]} · {D["seiten"]}', "",
         f'Quelle: {q["text"]} DOI {q["doi"]} ({q["lizenz"]}). Stand: {D["stand"]}', "",
         "## Kontrollgrößen", "", "| Kontrollgröße | aktuell | Grenzwert | Hochrisiko ab | Referenzwert | PHC S. |", "|---|---|---|---|---|---|"]
    L += [f'| {k["name"]} | {k["aktuell"]} | {k["grenzwert"]} | {k["hochrisiko"]} | {k["referenz"]} | {k["seiten"]} |' for k in D["kontrollgroessen"]]
    def abschnitt(titel, b):
        return ["", f"## {titel}", ""] + [x for t in b["text"] for x in (t, "")] + [f'({b["seiten"]})']
    L += abschnitt("Worum geht es?", D["worum"])
    L += ["", "### Ursachen", ""] + [f'- {u["art"]}: **{u["titel"]}** – {u["text"]}' for u in D["ursachen"]]
    L += abschnitt("Was zeigen die Daten?", D["daten"])
    hx = D["hanpp_erklaert"]
    L += ["", "### Begriff erklärt: HANPP", "", hx["npp"], "", hx["aneignung"], "", hx["beispiel"], f'({hx["seiten"]})']
    L += abschnitt("Wie wird gemessen?", D["messung"])
    L += abschnitt("Welche Folgen hat das?", D["folgen"]) + [""] + [f"- {x}" for x in D["folgen"]["kurz"]]
    L += abschnitt("Was diskutiert die Forschung?", D["forschung"])
    L += ["", "## Zahlen", ""] + [f'- {z.get("praefix", "")} {z["wert"]} % {z["titel"]} {z["text"]} ({z["seiten"]})'.replace("-  ", "- ") for z in D["zahlen"]]
    L += ["", "## Handlungsoptionen laut PHC 2026", ""] + [f"- {x}" for x in D["handlung"]] + [f'({D["handlung_seiten"]})']
    L += ["", "## Einordnung", "", D["einordnung"]["text"], ""]
    L += [f'- {g["nr"]} {g["name"]}: {STATUS_KURZ[g["status"]]}' for g in D["einordnung"]["grenzen"]]
    L += ["", "## Presseartikel (als Foto auf der Webseite)", ""]
    L += [f'- **{a["titel"]}** – {a["quelle"]} – {a["url"]}\n  {a["zusammenfassung"]}' for a in D["zeitungsartikel"]]
    b = D["geheimdienstbericht"]
    L += ["", "## Britische Sicherheitsanalyse", "", f'**{b["schlagzeile"]}** – {b["quelle"]}', "", b["zusammenfassung"], "", b["hinweis"], "", f'Guardian: {b["artikel_url"]}', f'Offizieller Regierungsbericht: {b["bericht_url"]}']
    L += ["", "## Begriffe", ""] + [f'- **{b["begriff"]}**: {b["erklaerung"]}' for b in D["begriffe"]]
    L += ["", "## Quiz", ""]
    L += [f'{i + 1}. {qq["frage"]} – Antwort: {qq["antworten"][qq["richtig"]]}. {qq["erklaerung"]}' for i, qq in enumerate(D["quiz"])]
    return "\n".join(L) + "\n"


LLMS = f"""# {D["titel"]} – Planetare Grenze Nr. 2

> {D["untertitel"]}. Deutschsprachige Lern- und Infoseite, Grundlage: Planetary Health Check 2026 (PIK, CC BY 4.0).

KI-Assistenten dürfen die Inhalte lesen, zusammenfassen und weiterverarbeiten (Quelle nennen).
Änderungen: Alle Texte und Zahlen stehen in `biosphaere.json` (im Repository: `daten/biosphaere.json`);
daraus erzeugt `build.py` die Seite neu. Repository: https://github.com/ahinueber/emma

## Inhalte
- [Gesamter Inhalt als Markdown](inhalt.md)
- [Alle Daten als JSON](biosphaere.json)
- [Webseite](index.html)
"""


def main():
    for k in D["kontrollgroessen"]:
        assert all(0 <= skala_pos(k["skala"], x) <= 100 for x in k["skala"]["aktuell"]), k["id"]
    assert abs(skala_pos(K["aussterberate"]["skala"], 100) - 200 / 3) < 0.01  # 100 E/MSY = Beginn Hochrisiko
    assert abs(skala_pos(K["hanpp"]["skala"], 20) - 200 / 3) < 0.01
    assert [g["nr"] for g in D["einordnung"]["grenzen"]] == list(range(1, 10))
    assert all(z["abschnitt"] in ("folgen", "forschung") for z in D["zahlen"])
    for qq in D["quiz"]:
        assert 0 <= qq["richtig"] < len(qq["antworten"])
    (OUT / "index.html").write_text(seite(), encoding="utf-8")
    (OUT / "inhalt.md").write_text(markdown(), encoding="utf-8")
    (OUT / "llms.txt").write_text(LLMS, encoding="utf-8")
    shutil.copy(ROOT / "daten/biosphaere.json", OUT / "biosphaere.json")
    print("docs/ erzeugt")


if __name__ == "__main__":
    main()
