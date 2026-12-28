#!/usr/bin/env python3
"""Trasforma uno spec.json in un post pronto per la coda (queue/<id>/).

Uso:  python generator/render.py spec.json [--preview anteprima.jpg]

REEL: dal 24/12/2026 i reel sono in stile cinema (foto vere in bianco e nero, parole
giganti a tempo di voce, tagli e transizioni): uno spec di tipo "reel" con "scenes" va da
solo a generator/cinema.py (formato in cima a quel file, regole in EDITORIALE.md).
CAROSELLI: dal 28/12/2026 anche i caroselli sono in stile cinema (stesso look dei reel): uno spec
di tipo "carousel" con "style": "cinema" va da solo a generator/cinema_carosello.py (formato in cima
a quel file). Il formato qui sotto con "slides" disegnate resta per i vecchi post.

spec.json:
{
  "id": "2026-12-10_0800_perche-il-ghiaccio-galleggia",   # cartella in queue/
  "rubrica": "Lo sapevi?",          # "Lo sapevi?" | "Spiegato facile" | "Soldi in tasca"
  "type": "carousel",               # "carousel" (1080x1350, JPEG) | "reel" (1080x1920, MP4 con voce)
  "publish_after": "2026-12-10T08:00:00+01:00",
  "caption": "Testo della didascalia… Fonte: …",
  "music": false,                  # solo reel, facoltativo: false = senza musica (di default un brano di generator/music, se ce ne sono)
  "slides": [
    {"kind": "cover",  "title": "Il ghiaccio infrange una regola", "highlight": "regola", "subtitle": "…",
     "voice": "Testo letto dalla voce in questa scena (solo reel). Numeri scritti in lettere."},
    {"kind": "text",   "title": "Titolo breve", "body": "Due o tre frasi semplici.", "voice": "…"},
    {"kind": "number", "number": "+9%", "label": "il volume dell'acqua quando gela", "voice": "…"},
    {"kind": "list",   "title": "In pratica", "items": ["…", "…", "…"], "voice": "…"},
    {"kind": "end",    "title": "Ti è servito?", "body": "Salvalo e mandalo a chi deve saperlo", "voice": "…"}
  ]
}
Ogni slide (tranne end) può avere "icon": "<nome>" (oggetto illustrato, animato nei reel).
Schemi animati come tipi di slide: compare, bars, steps, timeline, ratio (vedi generator/visuals.py).
Figura su misura: {"kind": "figure", ...} = un oggetto vero disegnato in SVG che si muove e spiega la cosa
(regole e formato in EDITORIALE.md e in cima a generator/visuals.py).
Icone: atom, bank, battery, bill, bolt, book, brain, bulb, calendar, car, cart, chart-down, chart-up, chat, check, chip, clock, coin, cross, dna, doc, drop, eye, fire, gift, globe, heart, house, italy, lock, moneybag, moon, mountain, people, phone, pin, pizza, plane, question, satellite, search, snow, star, sun, thermo, train, tree, trophy, wifi

Stile: piatto, solo rosso #E3170A, bianco e nero, font Archivo largo in maiuscolo.
I colori sono sempre misti: la copertina ha un colore diverso dai 2 post precedenti
(così la griglia del profilo non fa blocchi rossi/neri/bianchi), nessuna slide uguale
alla precedente e niente alternanze fisse. Nei reel: voce italiana (Chatterbox con voce di riferimento fissa), transizioni a onda /
cerchio / diagonale / frisbee tra le scene, numeri che contano, elementi che entrano in sequenza.
"""
from __future__ import annotations

import hashlib
import html
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

import visuals
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
GEN = Path(__file__).resolve().parent
FONTS = GEN / "fonts"
R, K, W = "#E3170A", "#0B0B0B", "#FFFFFF"
# Colori del testo e dell'accento per ogni sfondo
PAL = {K: (W, R), R: (W, K), W: (K, R)}
TRANSITIONS = ["frisbee", "wave", "circle", "frisbee", "wave-down", "diag"]


# ------------------------------------------------------------------ testo

def esc(s: str) -> str:
    # Niente a capo tra numero e €/%, né dopo i trattini (Coca-Cola)
    return (html.escape(s or "").replace(" €", " €").replace(" %", " %")
            .replace("-", "-⁠"))


def title_html(title: str, highlight: str | None, accent: str, anim: bool) -> str:
    t = esc(title)
    if highlight and highlight in title:
        h = esc(highlight)
        cls = ' class="hl"' if anim else ""
        t = t.replace(h, f'<span{cls} style="color:{accent}">{h}</span>', 1)
    return t


def fit(text: str, base: int, per_char: float, lo: int) -> int:
    """Riduce la dimensione del titolo per i testi lunghi."""
    return max(lo, int(base - per_char * max(0, len(text) - 18)))


# ------------------------------------------------------------------ colori

def _image_color(path: Path) -> str | None:
    """Colore di sfondo (R, W o K) di una copertina già fatta, letto dal bordo sinistro."""
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        return None
    p = im.getpixel((5, im.height // 2))
    if p[0] > 150 and p[1] < 100:
        return R
    return W if p[0] > 200 else K if p[0] < 60 else None


def previous_covers(post_id: str, how_many: int = 2) -> list[str]:
    """Colori delle copertine degli ultimi post prima di questo (dal più recente)."""
    dirs = [d for base in ("queue", "published") for d in (ROOT / base).glob("*")
            if d.is_dir() and d.name < post_id]
    out = []
    for d in sorted(dirs, key=lambda d: d.name, reverse=True):
        for name in ("01.jpg", "cover.jpg"):
            c = _image_color(d / name)
            if c:
                out.append(c)
                break
        if len(out) >= how_many:
            break
    return out


def backgrounds(spec: dict) -> list[str]:
    """Sfondi misti: copertina diversa da quella dei 2 post prima (griglia del profilo varia),
    mai due slide uguali di fila e niente alternanze fisse tipo rosso-bianco-rosso-bianco."""
    rnd = random.Random(int(hashlib.md5(spec["id"].encode()).hexdigest(), 16))
    n = len(spec["slides"])
    prev = previous_covers(spec["id"])
    cover = [c for c in (R, W, K) if c not in prev] or [c for c in (R, W, K) if c not in prev[:1]]
    out = [rnd.choice(cover)]
    for i in range(1, n):
        choices = [c for c in (R, W, K) if c != out[-1]]
        if len(out) >= 2 and rnd.random() < 0.5:    # a volte un colore diverso dagli ultimi due
            choices = [c for c in choices if c != out[-2]] or choices
        if i == n - 1:                              # finale: diverso dalla copertina se possibile
            choices = [c for c in choices if c != out[0]] or choices
        out.append(rnd.choice(choices))
    return out


# ------------------------------------------------------------------ logo

def logo_svg(size: int, bg: str, variant: str = "badge") -> str:
    """Logo Freesbee.
    badge: frisbee inclinato in volo dentro un disco nero, con FREES (sopra) e BEE (sotto) sulla curva.
    top:   lo stesso frisbee visto dall'alto (per transizioni e decorazioni)."""
    uid = f"l{size}{bg[1:]}{variant[0]}"
    if variant == "top":
        disc, ink = (W, R) if bg == R else (R, W)
        return f'''<svg width="{size}" height="{size}" viewBox="0 0 200 200">
 <circle cx="100" cy="104" r="94" fill="{K if bg != K else '#2a2a2a'}" opacity=".35"/>
 <circle cx="100" cy="100" r="94" fill="{disc}"/>
 <circle cx="100" cy="100" r="78" fill="none" stroke="{ink}" stroke-width="7"/>
 <circle cx="100" cy="100" r="44" fill="none" stroke="{ink}" stroke-width="4"/>
 <path d="M38 70 A70 70 0 0 1 84 32" fill="none" stroke="{ink}" stroke-width="6" stroke-linecap="round" opacity=".55"/>
</svg>'''
    ring = f'<circle cx="100" cy="100" r="95" fill="none" stroke="{W}" stroke-width="3"/>' if bg == K else ""
    return f'''<svg width="{size}" height="{size}" viewBox="0 0 200 200">
 <circle cx="100" cy="100" r="96" fill="{K}"/>{ring}
 <ellipse cx="100" cy="110" rx="70" ry="26" fill="#9e0f06"/>
 <ellipse cx="100" cy="100" rx="70" ry="26" fill="{R}"/>
 <ellipse cx="100" cy="100" rx="54" ry="19" fill="none" stroke="{W}" stroke-width="4"/>
 <ellipse cx="100" cy="100" rx="30" ry="10" fill="none" stroke="{W}" stroke-width="2.5"/>
 <path id="{uid}t" d="M 38,100 A 62,62 0 0 1 162,100" fill="none"/>
 <path id="{uid}b" d="M 38,100 A 62,62 0 0 0 162,100" fill="none"/>
 <text font-family="W" font-weight="900" font-stretch="125%" font-size="24" letter-spacing="1" fill="{W}">
  <textPath href="#{uid}t" startOffset="50%" text-anchor="middle">FREES</textPath></text>
 <text font-family="W" font-weight="900" font-stretch="125%" font-size="24" letter-spacing="2" fill="{W}" dominant-baseline="hanging">
  <textPath href="#{uid}b" startOffset="50%" text-anchor="middle">BEE</textPath></text>
</svg>'''


# ------------------------------------------------------------------ slide

def paced(text: str, a, pace: float) -> str:
    """Testo che entra a pezzi (una frase alla volta) mentre la voce parla, invece di restare fermo."""
    parts = [p for p in re.split(r"(?<=[.!?:])\s+", text.strip()) if p]
    if not pace or len(parts) < 2:
        return f'<span style="display:inline;{a(.3)}">{esc(text)}</span>' if a(0) else esc(text)
    step = pace * .85 / len(parts)
    return " ".join(f'<span style="display:inline-block;{a(.3 + n * step)}">{esc(x)}</span>' for n, x in enumerate(parts))


def cover_figure(spec: dict) -> dict | None:
    """La figura animata del post che va anche in copertina (la prima), se c'è e se la copertina
    non chiede altro ("art": "icon" per tenere l'icona)."""
    if spec["slides"][0].get("art") == "icon":
        return None
    if isinstance(spec["slides"][0].get("figure"), dict):   # figura fatta apposta per la copertina
        return spec["slides"][0]["figure"]
    return next((x for x in spec["slides"] if x["kind"] == "figure"), None)


def rubric_key(rubrica: str) -> str:
    return re.sub(r"[^a-z]", "", rubrica.lower().split("#")[0])


def rubric_pill(rubrica: str, bg: str, a, top: int, tall: bool) -> str:
    """Etichetta della rubrica ben visibile in copertina: si riconosce a colpo d'occhio nella griglia."""
    pbg, pfg = {R: (K, W), K: (R, W), W: (R, W)}[bg]
    return (f'<div class="rpill" style="top:{top}px;background:{pbg};color:{pfg};{"font-size:40px;" if tall else ""}{a(.05)}">'
            f'{esc(rubrica.upper())}</div>')


def cover_html(s: dict, rubrica: str, bg: str, w: int, h: int, anim: bool, D: float, a,
               fig: dict | None) -> tuple[str, str]:
    """Copertina con impaginazione diversa a seconda della rubrica:
    - Vero o falso?  → timbro "VERO O FALSO?" inclinato + l'affermazione da verificare
    - Quiz           → punto interrogativo gigante + la domanda
    - "number" nella copertina → cifra enorme (es. Soldi in tasca: "200 €")
    - tutte le altre → la figura animata del post in grande (se c'è), titolo sotto
    Il titolo sta in basso e cresce verso l'alto, così non tocca mai il disegno."""
    fg, ac = PAL[bg]
    tall = h > 1500
    key = rubric_key(rubrica)
    # Il gancio deve essere leggibile dal primo fotogramma: in copertina niente entrate lente
    # (la figura si muove comunque)
    a = lambda d: ""  # noqa: E731
    D = -10.0
    title = title_html(s["title"], s.get("highlight"), ac, anim)
    pill = rubric_pill(rubrica, bg, a, 160 if tall else 150, tall)
    tbottom = 150 if tall else 110
    top_free = 250 if tall else 230                       # sotto logo ed etichetta
    deco = ""

    if key == "veroofalso" and fig:
        # la cosa di cui si parla in grande, con il timbro "VERO O FALSO?" appoggiato sopra
        size = fit(s["title"], 124 if tall else 112, 2.0, 70)
        vb, svg = visuals.figure_svg(fig, bg)
        freeze = ""
        if not anim:
            ms = float(fig.get("still", 1500))
            freeze = (f"<script>document.getAnimations().forEach(a=>{{a.pause();a.currentTime={ms:.0f};}});"
                      f"document.querySelectorAll('svg.fig').forEach(v=>{{v.pauseAnimations();v.setCurrentTime({ms / 1000:.3f});}});</script>")
        stamp_c = ac if bg != R else W
        deco = (f'<div class="stamp small" style="top:{top_free - 90}px;color:{stamp_c};border-color:{stamp_c};background:{bg}">'
                f'VERO O FALSO?</div>')
        body = (f'<div class="cv-col" style="top:{top_free + 90}px;bottom:{tbottom}px">'
                f'<div class="cv-fig"><svg class="fig" viewBox="{vb}" preserveAspectRatio="xMidYMid meet" '
                f'overflow="visible">{svg}</svg></div>'
                f'<div class="t cv-t" style="font-size:{size}px">{title}</div></div>{freeze}')
        return deco, body  # il timbro fa già da etichetta della rubrica
    if key == "veroofalso":
        size = fit(s["title"], 128 if tall else 116, 2.0, 74)
        stamp_c = ac if bg != R else W
        rot = "animation:stamp .55s cubic-bezier(.2,1.5,.4,1) %.2fs both;" % (D + .1) if anim else ""
        deco = (f'<div class="stamp" style="top:{int(h * .2)}px;color:{stamp_c};border-color:{stamp_c};{rot}">'
                f'VERO<br>O FALSO?</div>')
        body = f'<div class="t" style="bottom:{tbottom}px;font-size:{size}px;{a(.35)}">{title}</div>'
    elif key == "quiz":
        size = fit(s["title"], 124 if tall else 112, 2.0, 72)
        qc = ac if bg != R else W
        pop = f"animation:pop .7s cubic-bezier(.2,1.4,.4,1) {D + .1:.2f}s both;" if anim else ""
        deco = (f'<div class="bigq" style="top:{top_free - 60}px;color:{qc};font-size:{760 if tall else 620}px;{pop}">?</div>')
        body = f'<div class="t" style="bottom:{tbottom}px;font-size:{size}px;{a(.35)}">{title}</div>'
    elif s.get("number"):
        num = s["number"]
        nsize = max(180, min(420 if tall else 360, int(1700 / max(1, len(num)))))
        size = fit(s["title"], 112 if tall else 100, 1.8, 66)
        body = (f'<div class="t num" style="top:{top_free + 30}px;font-size:{nsize}px;line-height:.82;'
                f'color:{ac if bg != R else W};{a(.1)}">{esc(num)}</div>'
                f'<div class="t" style="bottom:{tbottom}px;font-size:{size}px;{a(.35)}">{title}</div>')
    elif fig:
        size = fit(s["title"], 124 if tall else 112, 2.0, 70)
        vb, svg = visuals.figure_svg(fig, bg)
        freeze = ""
        if not anim:
            ms = float(fig.get("still", 1500))
            freeze = (f"<script>document.getAnimations().forEach(a=>{{a.pause();a.currentTime={ms:.0f};}});"
                      f"document.querySelectorAll('svg.fig').forEach(v=>{{v.pauseAnimations();v.setCurrentTime({ms / 1000:.3f});}});</script>")
        # figura e titolo in colonna: la figura prende tutto lo spazio che il titolo lascia libero
        deco = ""
        body = (f'<div class="cv-col" style="top:{top_free + 10}px;bottom:{tbottom}px">'
                f'<div class="cv-fig" style="{a(.1)}"><svg class="fig" viewBox="{vb}" preserveAspectRatio="xMidYMid meet" '
                f'overflow="visible">{svg}</svg></div>'
                f'<div class="t cv-t" style="font-size:{size}px;{a(.3)}">{title}</div></div>{freeze}')
    else:
        size = fit(s["title"], 150 if tall else 132, 2.2, 78)
        icon = s.get("icon")
        lsz = 520 if tall else 440
        art = visuals.icon_svg(icon, lsz, bg, anim, D + .2) if icon else logo_svg(lsz, bg, "top")
        deco = f'<div class="deco" style="left:{(w - lsz) // 2}px;top:{top_free + 20}px">{art}</div>'
        body = f'<div class="t" style="bottom:{tbottom}px;font-size:{size}px;{a(.3)}">{title}</div>'
    return deco, pill + body


def slide_html(s: dict, i: int, total: int, rubrica: str, bg: str, prev_bg: str | None,
               w: int, h: int, anim: bool, transition: str, pace: float = 0.0,
               fig: dict | None = None) -> str:
    fg, ac = PAL[bg]
    tall = h > 1500
    top = 420 if tall else 220
    D = 0.3 if anim else 0  # i contenuti entrano mentre la transizione finisce
    a = (lambda d: f"animation:in .6s cubic-bezier(.2,.8,.2,1) {D + d}s both;") if anim else (lambda d: "")
    deco = ""
    k = s["kind"]
    isz = 420 if h > 1400 else 300
    icon = s.get("icon")
    if k in visuals.DIAGRAMS:
        size = fit(s.get("title", ""), 100 if tall else 92, 1.6, 60)
        body = (f'<div class="t" style="top:{top}px;font-size:{size}px;{a(.05)}">{title_html(s.get("title", ""), s.get("highlight"), ac, anim)}</div>'
                + visuals.diagram(s, bg, w, h, top, anim, D))
        icon = None
    elif k == "cover":
        deco, body = cover_html(s, rubrica, bg, w, h, anim, D, a, fig)
        icon = None
    elif k == "text":
        size = fit(s["title"], 104 if tall else 96, 1.6, 60)
        body = (f'<div class="t" style="top:{top}px;font-size:{size}px;{a(.05)}">{title_html(s["title"], s.get("highlight"), ac, anim)}</div>'
                f'<div class="p big" style="top:{top + 380 + (120 if tall else 0)}px;{"font-size:62px;" if tall else ""}">{paced(s.get("body", ""), a, pace)}</div>')
    elif k == "number":
        num = s["number"]
        size = max(140, min(300, int(1350 / max(1, len(num)))))
        m = re.fullmatch(r"([^\d]*)(\d{1,7})([^\d]*)", num)
        count = ""
        if anim and m and not re.fullmatch(r"(1[0-9]|20)\d\d", m.group(2)):  # niente conteggio sugli anni
            count = f' data-count="{m.group(2)}" data-pre="{esc(m.group(1))}" data-post="{esc(m.group(3))}"'
        body = (f'<div class="t num" {count} style="top:{h*0.25:.0f}px;font-size:{size}px;line-height:.8;color:{ac if bg != R else W};{a(.05)}">{esc(num)}</div>'
                f'<div class="t" style="top:{h*0.52:.0f}px;font-size:{fit(s.get("label", ""), 88 if tall else 84, 1.1, 54)}px;{a(.35)}">{esc(s.get("label", ""))}</div>')
    elif k == "list":
        its = s.get("items", [])
        step = max(.45, pace * .8 / max(1, len(its))) if pace else .45   # le voci entrano mentre la voce le legge
        items = "".join(f'<div style="{a(.35 + n * step)}">→ {esc(x)}</div>' for n, x in enumerate(its))
        body = (f'<div class="t" style="top:{top}px;font-size:{fit(s["title"], 110, 2, 70)}px;{a(.05)}">{title_html(s["title"], s.get("highlight"), ac, anim)}</div>'
                f'<div class="box" style="top:{top + 300 + (100 if tall else 0)}px;{"font-size:52px;" if h > 1400 else ""}border-color:{K};background:{W if bg != W else K};color:{K if bg != W else W}">{items}</div>')
    elif k == "end":
        spin = f"animation:pop .7s cubic-bezier(.2,1.4,.4,1) {D}s both;" if anim else ""
        deco = f'<div class="deco" style="left:{(w - 380) // 2}px;top:{h*0.12:.0f}px;{spin}">{logo_svg(380, bg)}</div>'
        pill_bg, pill_fg = (K, W) if bg != K else (R, W)
        body = (f'<div class="t c" style="top:{h*0.45:.0f}px;font-size:{fit(s.get("title", ""), 104, 2, 64)}px;{a(.15)}">{title_html(s.get("title", ""), s.get("highlight"), ac, anim)}</div>'
                f'<div class="p c" style="top:{h*0.66:.0f}px;{a(.3)}">{esc(s.get("body", ""))}</div>'
                f'<div class="c" style="position:absolute;left:0;right:0;top:{h*0.78:.0f}px;{a(.45)}"><span class="pill" style="background:{pill_bg};color:{pill_fg}">SEGUI @FREESBEEIT</span></div>')
    else:
        raise ValueError(f"slide sconosciuta: {k}")
    if icon and k != "end":
        sz = {"text": isz, "number": int(isz * .7), "list": int(isz * .7)}[k]
        pos = (f"left:{(w - sz) // 2}px;top:{h - sz - (190 if tall else 110)}px" if k == "text"
               else f"right:76px;top:{h - sz - (170 if tall else 100)}px")
        deco += f'<div class="icon-slot" style="{pos}">{visuals.icon_svg(icon, sz, bg, anim, D + .6)}</div>'

    # Transizione d'ingresso nei reel: il colore della scena precedente se ne va
    trans = ""
    if anim and prev_bg:
        if transition.startswith("wave"):
            down = transition == "wave-down"
            path = ("M0,0 H1080 V1960 Q810,2040 540,1960 T0,1960 Z" if not down
                    else "M0,160 Q270,80 540,160 T1080,160 V2120 H0 Z")
            trans = (f'<svg class="tr {"down" if down else "up"}" viewBox="0 0 1080 2120" preserveAspectRatio="none">'
                     f'<path d="{path}" fill="{prev_bg}"/></svg>')
        elif transition == "frisbee":
            trans = (f'<div class="tr fris" style="background:{prev_bg}"></div>'
                     f'<div class="tr frisl" style="top:{h/2 - 260:.0f}px;height:520px">{logo_svg(520, prev_bg, "top")}</div>')
        elif transition == "circle":
            trans = f'<div class="tr circ" style="background:{prev_bg}"></div>'
        else:
            trans = f'<div class="tr diag" style="background:{prev_bg}"></div>'

    page = f"{i + 1}/{total}" if not anim else ""
    logo_bee = W if bg == R else R
    logo_free = K if bg == R else fg
    return f"""
<div class="s" style="width:{w}px;height:{h}px;background:{bg};color:{fg}">
 <div class="cam{" go" + str(i % 3) if anim else ""}">
 {deco}
 <div class="logo" style="color:{logo_free}">FREES<span style="color:{logo_bee}">BEE</span></div>
 {"" if k == "cover" else f'<div class="rub" style="color:{logo_free}">{esc(rubrica.upper())}</div>'}
 {body}
 </div>
 <div class="n" style="color:{fg};opacity:.6">{page}</div>
 {trans}
</div>"""


CSS = f"""
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-wdth-normal.woff2').as_uri()});font-weight:100 900;font-stretch:62% 125%}}
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-ext-standard-normal.woff2').as_uri()});font-weight:100 900;unicode-range:U+0100-024F}}
body{{margin:0;background:#000}}
.s{{position:relative;overflow:hidden;font-family:W;font-weight:900;font-stretch:125%}}
.logo{{position:absolute;top:66px;left:76px;font-size:36px;letter-spacing:2px}}
.rub{{position:absolute;top:116px;left:76px;font-size:28px;letter-spacing:3px;opacity:.8}}
.rpill{{position:absolute;left:76px;padding:12px 28px 14px;border-radius:999px;font-size:34px;letter-spacing:2px;line-height:1}}
.stamp{{position:absolute;left:76px;right:76px;text-align:center;font-size:150px;line-height:.92;letter-spacing:-2px;border:16px solid;border-radius:36px;padding:40px 10px 34px;transform:rotate(-6deg)}}
.cv-col{{position:absolute;left:60px;right:60px;display:flex;flex-direction:column;gap:46px}}
.cv-fig{{flex:1;min-height:0;line-height:0;overflow:hidden;padding-top:20px}}
.cv-fig svg.fig{{width:100%;height:100%;display:block;overflow:visible}}
.cv-fig svg.fig *{{transform-box:fill-box}}
.t.cv-t{{position:static;margin:0 10px 0 16px}}
.bigq{{position:absolute;left:0;right:0;text-align:center;line-height:1;font-stretch:125%}}
.stamp.small{{left:auto;right:56px;font-size:46px;border-width:8px;border-radius:18px;padding:14px 22px 12px;z-index:3}}
@keyframes stamp{{from{{opacity:0;transform:scale(2.2) rotate(-14deg)}}to{{opacity:1;transform:rotate(-6deg)}}}}
.t{{position:absolute;left:76px;right:70px;line-height:.9;letter-spacing:-1px;text-transform:uppercase}}
.c{{text-align:center}} .t.c{{left:50px;right:50px}}
.p{{position:absolute;left:76px;right:76px;font-weight:600;font-stretch:100%;font-size:48px;line-height:1.3}}
.p.big{{font-size:56px;line-height:1.3}}
.n{{position:absolute;bottom:60px;right:76px;font-size:26px;letter-spacing:3px}}
.deco{{position:absolute;line-height:0}}
.cam{{position:absolute;inset:0}}
.cam.go0{{animation:cam0 16s ease-in-out both}}
.cam.go1{{animation:cam1 16s ease-in-out both}}
.cam.go2{{animation:cam2 16s ease-in-out both}}
@keyframes cam0{{from{{transform:scale(1)}}to{{transform:scale(1.07) translateY(-14px)}}}}
@keyframes cam1{{from{{transform:scale(1.06) translateX(10px)}}to{{transform:scale(1) translateX(-6px)}}}}
@keyframes cam2{{from{{transform:scale(1) rotate(0)}}to{{transform:scale(1.06) rotate(-.6deg)}}}}
.bar{{position:absolute;left:76px;width:160px;height:14px}}
.box{{position:absolute;left:76px;right:76px;border-radius:40px;border:6px solid;padding:44px 54px;font-weight:700;font-stretch:100%;font-size:48px;line-height:1.5}}
.pill{{display:inline-block;padding:16px 40px;border-radius:999px;font-size:32px;letter-spacing:2px}}
.hl{{background-image:linear-gradient(currentColor,currentColor);background-repeat:no-repeat;background-position:0 96%;background-size:0 8px;animation:ul .5s ease-out 1.1s forwards}}
.tr{{position:absolute;left:0;top:0;width:100%;height:100%;z-index:9;pointer-events:none}}
.tr.up{{height:110%;animation:wup .75s cubic-bezier(.7,0,.3,1) 0s both}}
.tr.down{{top:-10%;height:110%;animation:wdown .75s cubic-bezier(.7,0,.3,1) 0s both}}
.tr.circ{{animation:circ .7s cubic-bezier(.7,0,.3,1) 0s both}}
.tr.diag{{animation:diag .7s cubic-bezier(.7,0,.3,1) 0s both}}
.tr.fris{{animation:fris .8s cubic-bezier(.6,0,.4,1) 0s both}}
.tr.frisl{{width:520px;line-height:0;animation:frisl .8s cubic-bezier(.6,0,.4,1) 0s both}}
.tr.frisl svg{{animation:tilt .8s ease-in-out 0s both}}
@keyframes in{{from{{opacity:0;transform:translateY(60px)}}to{{opacity:1;transform:none}}}}
@keyframes fly{{from{{opacity:0;transform:translate(-700px,120px) rotate(-12deg)}}to{{opacity:1;transform:none}}}}
@keyframes fris{{from{{clip-path:inset(0 0 0 0)}}to{{clip-path:inset(0 0 0 100%)}}}}
@keyframes frisl{{from{{transform:translateX(-560px)}}to{{transform:translateX(1180px)}}}}
@keyframes tilt{{from{{transform:rotate(-10deg)}}50%{{transform:rotate(6deg) translateY(-30px)}}to{{transform:rotate(-4deg)}}}}
@keyframes pop{{from{{opacity:0;transform:scale(.3) rotate(-90deg)}}to{{opacity:1;transform:none}}}}
@keyframes ul{{to{{background-size:100% 8px}}}}
@keyframes wup{{from{{transform:translateY(0)}}to{{transform:translateY(-105%)}}}}
@keyframes wdown{{from{{transform:translateY(0)}}to{{transform:translateY(105%)}}}}
@keyframes circ{{from{{clip-path:circle(150% at 50% 50%)}}to{{clip-path:circle(0% at 50% 50%)}}}}
@keyframes diag{{from{{clip-path:polygon(0 0,100% 0,100% 100%,0 100%)}}to{{clip-path:polygon(100% 0,100% 0,100% 0,100% 0)}}}}
"""
CSS += visuals.CSS


COUNT_JS = """
document.getAnimations().forEach(a=>a.pause());
document.querySelectorAll('svg.fig').forEach(v=>v.pauseAnimations());
window.setT = (ms) => {
  document.getAnimations().forEach(a=>{a.currentTime = ms;});
  document.querySelectorAll('svg.fig').forEach(v=>v.setCurrentTime(ms/1000));
  document.querySelectorAll('[data-count]').forEach(el=>{
    const end=+el.dataset.count, pre=el.dataset.pre||'', post=el.dataset.post||'';
    const p=Math.min(1,Math.max(0,(ms-600)/1200)), e=1-Math.pow(1-p,3);
    el.textContent=pre+Math.round(end*e).toLocaleString('it-IT')+post;
  });
};
window.setT(0);
"""


# ------------------------------------------------------------------ reel: testo cinetico
# Il contenuto della scena sta nei primi KIN_H pixel; sotto, sottotitoli grandi che
# saltano fuori parola per parola insieme alla voce. Zoom a scatto a ogni gruppo di parole,
# sfondo a puntini che scorre e barra di avanzamento in alto: niente più slide ferme.
KIN_H = 1440

KIN_CSS = """
.frame{position:relative;width:1080px;height:1920px;overflow:hidden}
.frame .s{background:transparent !important;overflow:visible;transform-origin:50% 45%}
.frame .tr{height:1920px}
.frame .tr.up,.frame .tr.down{height:2112px}
.frame .tr.down{top:-192px}
.frame .p.big{display:none}
.frame .fig-c{display:none}
.pat{position:absolute;inset:-240px;opacity:.09;background-image:radial-gradient(currentColor 4px,transparent 4.5px);
 background-size:64px 64px;animation:pat 3s linear infinite}
@keyframes pat{from{transform:translate(0,0)}to{transform:translate(64px,128px)}}
.prog{position:absolute;left:0;top:0;height:12px;z-index:20}
.cap{position:absolute;left:50px;right:50px;top:1460px;height:240px;z-index:5;display:flex;align-items:center;
 justify-content:center;font-family:W;font-weight:900;font-stretch:125%}
.cap .chip{display:inline-block;padding:18px 34px 22px;border-radius:26px;font-size:80px;line-height:1.02;
 text-transform:uppercase;letter-spacing:-1px;text-align:center;box-shadow:0 14px 0 rgba(0,0,0,.25)}
.cap .w{display:inline-block;margin:0 .14em;opacity:.35}
.cap .w.on{opacity:1}
"""

KIN_JS = """
window.CAPS = CAPS_DATA;
const capEl = document.querySelector('.cap'), sEl = document.querySelector('.frame .s'),
      prog = document.querySelector('.prog');
let lastG = -2;
const back = p => { const c = 2.2; p = Math.min(1, Math.max(0, p)) - 1; return 1 + (c + 1) * p * p * p + c * p * p; };
const oldSetT = window.setT;
window.setT = (ms) => {
  oldSetT(ms);
  const v = ms - LEAD_MS;
  let g = -1;
  for (let i = 0; i < CAPS.length; i++) if (v >= CAPS[i].s) g = i;
  if (g !== lastG) {
    capEl.innerHTML = g < 0 ? '' : '<span class="chip">' + CAPS[g].w.map(
      (w, n) => '<span class="w" data-n="' + n + '">' + w.t.replace(/[<>&]/g, '') + '</span>').join(' ') + '</span>';
    lastG = g;
  }
  if (g >= 0) {
    const G = CAPS[g], p = (v - G.s) / 170;
    const chip = capEl.firstChild;
    chip.style.transform = 'scale(' + (0.55 + 0.45 * back(p)) + ') rotate(' + ((g % 2 ? 1 : -1) * 2 * (1 - Math.min(1, p))) + 'deg)';
    chip.querySelectorAll('.w').forEach(el => {
      const w = G.w[+el.dataset.n]; el.classList.toggle('on', v >= w.s - 40);
      el.style.color = (v >= w.s - 40 && v < w.s + 330) ? 'HOT' : '';
    });
    const q = Math.min(1, (v - G.s) / 260);
    sEl.style.transform = 'scale(' + (1 + 0.035 * (1 - q) * (1 - q)) + ')';
  } else sEl.style.transform = '';
  prog.style.width = ((OFFSET_MS + ms) / TOTAL_MS * 100).toFixed(2) + '%';
};
window.setT(0);
"""


CSS += KIN_CSS


def kinetic_scene(inner: str, bg: str, groups: list[dict], lead: float, offset: float,
                  total: float) -> tuple[str, str]:
    fg, ac = PAL[bg]
    chip_bg, chip_fg = (W, K) if bg == K else (K, W)
    hot = R   # parola detta in questo momento: rosso Freesbee
    prog_c = W if bg == R else R
    js = (KIN_JS.replace("CAPS_DATA", json.dumps(groups, ensure_ascii=False))
          .replace("LEAD_MS", str(int(lead * 1000))).replace("OFFSET_MS", str(int(offset * 1000)))
          .replace("TOTAL_MS", str(int(total * 1000))).replace("HOT", hot))
    html_ = (f'<div class="frame" style="background:{bg};color:{fg}">'
             f'<div class="pat"></div>{inner}'
             f'<div class="cap" style="--chip:{chip_bg}"></div>'
             f'<div class="prog" style="background:{prog_c}"></div></div>'
             f'<style>.cap .chip{{background:{chip_bg};color:{chip_fg}}}</style>')
    return html_, js


def doc(inner: str, anim: bool = False, extra_js: str = "") -> str:
    js = f"<script>{COUNT_JS}{extra_js}</script>" if anim else ""
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{inner}{js}</body></html>'


def load(page, html_text: str) -> None:
    """Carica l'HTML da file:// così i font locali vengono caricati davvero."""
    f = Path(tempfile.mkstemp(suffix=".html", dir=str(GEN))[1])
    f.write_text(html_text, "utf-8")
    try:
        page.goto(f.as_uri())
        page.evaluate("document.fonts.ready")
    finally:
        f.unlink()


# ------------------------------------------------------------------ voce

REF_VOICE = GEN / "voce_riferimento.wav"   # 10–20 s di voce italiana: tutti i reel useranno questa voce
_TTS = None
_KOKORO = None
# Impostazioni della voce (exaggeration = espressività, cfg_weight = ritmo/aderenza, temperature = varietà)
# Senza voce_riferimento.wav Chatterbox parla con la sua voce predefinita (accento inglese):
# per questo la voce di default è Kokoro, che ha voci italiane vere.
VOICE = {"engine": "kokoro", "exaggeration": 0.75, "cfg_weight": 0.35, "temperature": 0.85,
         "kokoro_voice": "im_nicola", "speed": 1.12}   # im_nicola uomo, if_sara donna
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def _kokoro(text: str, out: Path) -> float:
    import soundfile as sf
    from kokoro_onnx import Kokoro
    models = GEN / "voices"
    models.mkdir(exist_ok=True)
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):   # modelli scaricati la prima volta (non nel repo)
        if not (models / name).exists():
            subprocess.run(["curl", "-sSLf", "-o", str(models / name), KOKORO_URL + name], check=True)
    global _KOKORO
    if _KOKORO is None:
        _KOKORO = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
    k = _KOKORO
    samples, sr = k.create(text, voice=VOICE["kokoro_voice"], speed=VOICE.get("speed", 1.05), lang="it")
    sf.write(str(out), samples, sr)
    return len(samples) / sr


def _chatterbox():
    global _TTS
    if _TTS is None:
        import torch  # noqa: F401
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        _TTS = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    return _TTS


def speak(text: str, out: Path) -> float:
    """Voce dei reel: Chatterbox (open source, licenza MIT) con voce di riferimento fissa
    e seme fisso, così ogni post ha la stessa voce. Se Chatterbox non è disponibile
    usa Kokoro (voce "im_nicola")."""
    # Con la voce di Enrico (generator/voce_riferimento.wav) si usa Chatterbox che la imita;
    # finché il file non c'è, Kokoro (Chatterbox senza riferimento ha l'accento inglese).
    if VOICE["engine"] == "kokoro" and not REF_VOICE.exists():
        return _kokoro(text, out)
    try:
        import torch
        import torchaudio
        tts = _chatterbox()
        kw = {"audio_prompt_path": str(REF_VOICE)} if REF_VOICE.exists() else {}
        # Pezzi interi (fino a ~2 frasi, max ~220 caratteri): l'intonazione resta naturale.
        # Frase per frase suona robotico. Se un pezzo dura molto più del normale (~13 caratteri
        # al secondo) Chatterbox si è incantato: lo rifà con un altro seme.
        sents = [p for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p]
        chunks = []
        for sent in sents:
            if chunks and len(chunks[-1]) + len(sent) < 220:
                chunks[-1] += " " + sent
            else:
                chunks.append(sent)
        parts = []
        for chunk in chunks:
            best = None
            for seed in (1234, 77, 4242):
                torch.manual_seed(seed)
                w = tts.generate(chunk, language_id="it", exaggeration=VOICE["exaggeration"],
                                 cfg_weight=VOICE["cfg_weight"], temperature=VOICE["temperature"], **kw)
                secs = w.shape[-1] / tts.sr
                if best is None or secs < best.shape[-1] / tts.sr:
                    best = w
                if secs <= len(chunk) / 13 * 1.6 + 1.0:
                    break
            parts += [best, torch.zeros(1, int(tts.sr * 0.12))]
        wav = torch.cat(parts[:-1], dim=-1)
        torchaudio.save(str(out), wav, tts.sr)
        return wav.shape[-1] / tts.sr
    except ImportError:
        return _kokoro(text, out)


def speak_timed(text: str, out: Path) -> tuple[float, list[dict]]:
    """Voce frase per frase, così si sa quando inizia ogni frase; dentro la frase i tempi
    delle parole si stimano dalla lunghezza. Restituisce durata e gruppi di sottotitoli
    [{"s": ms, "w": [{"t": parola, "s": ms}, ...]}] (tempi dall'inizio della voce)."""
    import numpy as np
    import soundfile as sf
    sents = [p for p in re.split(r"(?<=[.!?:;])\s+", text.strip()) if p] or [text]
    audio, sr, t, groups = [], None, 0.0, []
    for n, sent in enumerate(sents):
        part = out.with_name(f"{out.stem}_{n}.wav")
        speak(sent, part)
        data, rate = sf.read(str(part), dtype="float32", always_2d=True)
        data = data.mean(axis=1)
        part.unlink()
        if sr is None:
            sr = rate
        elif rate != sr:
            raise RuntimeError("frequenze audio diverse tra le frasi")
        # toglie il silenzio all'inizio e alla fine della frase
        loud = np.where(np.abs(data) > 0.01)[0]
        if len(loud):
            data = data[max(0, loud[0] - int(sr * .03)):loud[-1] + int(sr * .08)]
        dur = len(data) / sr
        words = sent.split()
        weights = [len(w) + 3 for w in words]
        total, acc, group = sum(weights), 0.0, []
        for w, wt in zip(words, weights):
            start = t + dur * acc / total
            acc += wt
            if group and (len(group) >= 3 or sum(len(x["t"]) for x in group) + len(w) > 16):
                groups.append({"s": round(group[0]["s"]), "w": group})
                group = []
            group.append({"t": w, "s": start * 1000})
            if re.search(r"[,.!?:;]$", w):
                groups.append({"s": round(group[0]["s"]), "w": group})
                group = []
        if group:
            groups.append({"s": round(group[0]["s"]), "w": group})
        gap = 0.14 if n < len(sents) - 1 else 0.0
        audio += [data, np.zeros(int(sr * gap), dtype="float32")]
        t += dur + gap
    sf.write(str(out), np.concatenate(audio), sr)
    for g in groups:
        for w in g["w"]:
            w["s"] = round(w["s"])
    return t, groups


def voice_text(s: dict) -> str:
    if s.get("voice"):
        return s["voice"]
    parts = [s.get("title", ""), s.get("subtitle", ""), s.get("body", ""),
             (s.get("number", "") + " " + s.get("label", "")).strip()] + s.get("items", [])
    return ". ".join(p for p in parts if p)


def read_seconds(s: dict) -> float:
    words = sum(len(str(s.get(f, "")).split()) for f in ("title", "subtitle", "body", "label", "number"))
    words += sum(len(x.split()) for x in s.get("items", []))
    return min(7.0, max(2.8, 1.2 + words * 0.32))


# ------------------------------------------------------------------ render

def render_carousel(spec: dict, out: Path, pw) -> list[str]:
    slides, bgs = spec["slides"], backgrounds(spec)
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1080, "height": 1350})
    names = []
    fig = cover_figure(spec)
    for i, s in enumerate(slides):
        load(page, doc(slide_html(s, i, len(slides), spec["rubrica"], bgs[i], None, 1080, 1350, False, "",
                                  fig=fig if i == 0 else None)))
        page.wait_for_timeout(250)
        png = out / f"_{i}.png"
        page.screenshot(path=str(png))
        name = f"{i + 1:02d}.jpg"
        Image.open(png).convert("RGB").save(out / name, quality=92)
        png.unlink()
        names.append(name)
    browser.close()
    return names


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


MUSIC = GEN / "music"


def pick_music(spec: dict) -> tuple[Path | None, float]:
    """Brano da generator/music (mp3/m4a scelti da Enrico; nessuno = niente musica) scelto in base all'id,
    con un punto di partenza diverso, così due reel di fila non suonano uguali."""
    tracks = sorted([*MUSIC.glob("*.m4a"), *MUSIC.glob("*.mp3")])
    if not tracks or spec.get("music") is False:
        return None, 0.0
    h = int(hashlib.md5(spec["id"].encode()).hexdigest(), 16)
    return tracks[h % len(tracks)], [0.0, 0.0, 4.0, 9.0][(h // 7) % 4]


def add_music(spec: dict, video: Path, dest: Path) -> None:
    track, start = pick_music(spec)
    if not track:
        shutil.copy(video, dest)
        return
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(video)], capture_output=True, text=True, check=True).stdout.strip())
    # musica sotto la voce (abbassata quando parla), dissolvenza finale
    ff("-i", str(video), "-stream_loop", "-1", "-ss", f"{start}", "-i", str(track), "-filter_complex",
       f"[1:a]volume=0.35,afade=t=in:d=0.6,afade=t=out:st={max(0.0, dur - 1.8):.2f}:d=1.8,atrim=0:{dur:.3f}[m];"
       f"[0:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[md];"
       f"[v][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
       "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
       "-movflags", "+faststart", str(dest))


def render_reel(spec: dict, out: Path, pw) -> list[str]:
    """Disegna il reel fotogramma per fotogramma (30 fps): niente scatti né fotogrammi neri."""
    slides, bgs = spec["slides"], backgrounds(spec)
    tmp = Path(tempfile.mkdtemp())
    fps, lead = 30, 0.35  # la voce parte quando la transizione è quasi finita
    clips = []
    # 1) tutte le voci prima, così si conosce la durata totale (barra di avanzamento)
    voices = []
    for i, s in enumerate(slides):
        wav = tmp / f"a{i}.wav"
        vdur, groups = speak_timed(voice_text(s), wav)
        secs = max(read_seconds(s) * 0.7, lead + vdur + 0.35)
        limit = 13 if s["kind"] == "figure" else 8
        if vdur > limit:
            print(f"[attenzione] scena {i + 1} ({s['kind']}): voce di {vdur:.1f}s, oltre {limit}s: "
                  f"accorcia il testo o dividila in due scene, se no il video si ferma troppo su un punto")
        voices.append((wav, vdur, groups, secs))
    total = sum(v[3] for v in voices)
    max_total = 40 if rubric_key(spec["rubrica"]) == "losapevi" else 60
    if total > max_total:
        print(f"[attenzione] reel di {total:.0f}s, oltre {max_total}s per «{spec['rubrica']}»: "
              f"togli scene o accorcia le voci (chi non segue la pagina molla presto)")
    fig = cover_figure(spec)
    # "whoosh" a ogni cambio scena
    whoosh = tmp / "whoosh.wav"
    ff("-f", "lavfi", "-i", "anoisesrc=d=0.45:c=pink:a=0.6:r=44100", "-af",
       "highpass=f=500,lowpass=f=5000,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.25,volume=0.35", str(whoosh))
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1080, "height": 1920})
    offset = 0.0
    for i, s in enumerate(slides):
        wav, vdur, groups, secs = voices[i]
        # la copertina usa tutta l'altezza (non ha sottotitoli sotto)
        inner = slide_html(s, i, len(slides), spec["rubrica"], bgs[i], bgs[i - 1] if i else None,
                           1080, 1920 if i == 0 else KIN_H, True, TRANSITIONS[i % len(TRANSITIONS)], pace=vdur,
                           fig=fig if i == 0 else None)
        # In copertina il titolo è già il gancio: niente sottotitoli che ripetono le stesse parole
        html_scene, js = kinetic_scene(inner, bgs[i], [] if i == 0 else groups, lead, offset, total)
        offset += secs
        load(page, doc(html_scene, anim=True, extra_js=js))
        page.wait_for_timeout(150)
        clip = tmp / f"c{i}.mp4"
        wh = f"[2:a]aresample=44100,volume={0 if i == 0 else 1}[wh];"
        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
             "-i", str(wav), "-i", str(whoosh), "-filter_complex",
             f"[0:v]format=yuv420p[v];[1:a]adelay={int(lead * 1000)}|{int(lead * 1000)},aresample=44100,"
             f"aformat=channel_layouts=mono[vo];{wh}[vo][wh]amix=inputs=2:duration=longest:normalize=0,"
             f"apad,atrim=0:{secs:.3f}[a]", "-map", "[v]", "-map", "[a]", "-t", f"{secs:.3f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(fps),
             "-c:a", "aac", "-b:a", "128k", "-ac", "2", str(clip)], stdin=subprocess.PIPE)
        for f in range(int(secs * fps) + 1):
            page.evaluate(f"setT({f * 1000 / fps:.1f})")
            enc.stdin.write(page.screenshot(type="jpeg", quality=88))
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError(f"ffmpeg ha fallito sulla scena {i}")
        clips.append(clip)
        if i == 0:
            load(page, doc(slide_html(s, 0, len(slides), spec["rubrica"], bgs[0], None, 1080, 1920, False, "",
                                      fig=fig)))
            page.wait_for_timeout(200)
            page.screenshot(path=str(tmp / "cover.png"))
    browser.close()

    # Primo fotogramma = copertina: così anche Facebook e TikTok mostrano la copertina come anteprima
    still = tmp / "c_cover.mp4"
    ff("-loop", "1", "-framerate", str(fps), "-t", "0.2", "-i", str(tmp / "cover.png"),
       "-f", "lavfi", "-t", "0.2", "-i", "anullsrc=r=44100:cl=stereo", "-vf", "format=yuv420p",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(fps),
       "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-shortest", str(still))
    clips.insert(0, still)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{c}'\n" for c in clips))
    joined = tmp / "joined.mp4"
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", str(joined))
    add_music(spec, joined, out / "video.mp4")
    Image.open(tmp / "cover.png").convert("RGB").save(out / "cover.jpg", quality=92)
    shutil.rmtree(tmp)
    return ["video.mp4"]


def main(argv: list[str]) -> int:
    spec = json.loads(Path(argv[0]).read_text("utf-8"))
    if spec["type"] == "reel" and "scenes" in spec:
        # Reel in stile cinema (foto vere, parole a tempo di voce): li fa generator/cinema.py
        import cinema
        code = cinema.main([argv[0]])
        if "--preview" in argv:
            out = ROOT / "queue" / spec["id"]
            Image.open(out / "cover.jpg").resize((360, 640)).save(argv[argv.index("--preview") + 1], quality=85)
        return code
    if spec["type"] == "carousel" and spec.get("style") == "cinema":
        # Caroselli in stile cinema (stesso look dei reel): li fa generator/cinema_carosello.py
        import cinema_carosello
        code = cinema_carosello.main([argv[0]])
        if "--preview" in argv:
            out = ROOT / "queue" / spec["id"]
            imgs = sorted(out.glob("[0-9][0-9].jpg"))
            sheet = Image.new("RGB", (370 * len(imgs), 450), "#777")
            for n, p in enumerate(imgs):
                sheet.paste(Image.open(p).resize((360, 450)), (n * 370, 0))
            sheet.save(argv[argv.index("--preview") + 1], quality=85)
        return code
    out = ROOT / "queue" / spec["id"]
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    with sync_playwright() as pw:
        media = render_reel(spec, out, pw) if spec["type"] == "reel" else render_carousel(spec, out, pw)
    post = {"type": spec["type"], "caption": spec["caption"], "media": media,
            "publish_after": spec["publish_after"]}
    if spec["type"] == "reel":
        post["cover"] = "cover.jpg"
    (out / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False), "utf-8")
    (out / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), "utf-8")

    if "--preview" in argv:
        target = Path(argv[argv.index("--preview") + 1])
        imgs = [out / m for m in media if m.endswith(".jpg")] or [out / "cover.jpg"]
        thumbs = []
        for p in imgs:
            im = Image.open(p)
            thumbs.append(im.resize((360, int(360 * im.height / im.width))))
        sheet = Image.new("RGB", (370 * len(thumbs), max(t.height for t in thumbs)), "#777")
        for n, t in enumerate(thumbs):
            sheet.paste(t, (n * 370, 0))
        sheet.save(target, quality=85)
    print(f"Pronto: queue/{spec['id']} ({spec['type']}, {len(media)} file)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
