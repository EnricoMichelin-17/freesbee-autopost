#!/usr/bin/env python3
"""Costruisce lo spec del carosello sul panettone (figure SVG calcolate qui)."""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
rnd = random.Random(7)


def f(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def panettone(cx, y0, w, h, dome, flip=False, sink=None, raisins=True):
    """Panettone: pirottino di carta + cupola. y0 = base (dritto) o 'base in alto' (capovolto).
    flip=True: capovolto (cupola verso il basso). sink=(dome2, dur): la cupola si abbassa."""
    s = -1 if not flip else 1          # direzione verso la cupola
    out = []
    # ombra
    if not flip:
        out.append(f'<ellipse cx="{f(cx)}" cy="{f(y0 + 10)}" rx="{f(w * .62)}" ry="16" fill="{{I}}" opacity=".18"/>')
    top = y0 + s * h                   # dove finisce la carta e inizia la cupola
    # carta (pirottino)
    ya, yb = sorted([y0, top])
    out.append(f'<rect x="{f(cx - w / 2)}" y="{f(ya)}" width="{f(w)}" height="{f(yb - ya)}" rx="8" fill="{{MARRONE_C}}" stroke="{{I}}" stroke-width="7"/>')
    n = int(w // 34)
    for i in range(1, n):
        x = cx - w / 2 + i * w / n
        out.append(f'<path d="M{f(x)} {f(ya + 10)}V{f(yb - 10)}" stroke="{{MARRONE}}" stroke-width="4" opacity=".55"/>')
    # bordo della carta con dentini
    out.append(f'<path d="M{f(cx - w / 2)} {f(top)}H{f(cx + w / 2)}" stroke="{{I}}" stroke-width="7"/>')

    def dome_d(dh):
        x1, x2 = cx - w / 2 - 16, cx + w / 2 + 16
        yt = top - s * 8
        c = top + s * dh * 1.3
        return (f"M{f(x1)} {f(yt)}C{f(x1)} {f(c)} {f(x2)} {f(c)} {f(x2)} {f(yt)}"
                f"Q{f(cx)} {f(yt - s * 14)} {f(x1)} {f(yt)}Z")
    anim = ""
    if sink:
        d2, dur = sink
        anim = (f'<animate attributeName="d" values="{dome_d(dome)};{dome_d(dome)};{dome_d(d2)};{dome_d(d2)};{dome_d(dome)}" '
                f'keyTimes="0;.2;.55;.85;1" dur="{dur}s" repeatCount="indefinite" calcMode="spline" '
                f'keySplines=".4 0 .6 1;.4 0 .6 1;.4 0 .6 1;.4 0 .6 1"/>')
    out.append(f'<path d="{dome_d(dome)}" fill="{{MARRONE}}" stroke="{{I}}" stroke-width="7" stroke-linejoin="round">{anim}</path>')
    if not sink and not flip:
        # taglio a croce (scarpatura) e riflesso
        yc = top + s * dome * .62
        out.append(f'<path d="M{f(cx - w * .26)} {f(yc + s * 10)}Q{f(cx)} {f(yc - s * 18)} {f(cx + w * .26)} {f(yc + s * 10)}" '
                   f'fill="none" stroke="{{GIALLO}}" stroke-width="12" stroke-linecap="round"/>')
        out.append(f'<path d="M{f(cx - w * .36)} {f(top + s * dome * .35)}q{f(w * .05)} {f(s * dome * .3)} {f(w * .16)} {f(s * dome * .42)}" '
                   f'fill="none" stroke="{{MARRONE_C}}" stroke-width="8" stroke-linecap="round" opacity=".8"/>')
        if raisins:
            for (dx, dy) in [(-.3, .2), (.28, .25), (.1, .12), (-.12, .3)]:
                out.append(f'<ellipse cx="{f(cx + dx * w)}" cy="{f(top + s * dome * dy)}" rx="9" ry="6" fill="{{VIOLA}}" stroke="{{I}}" stroke-width="3"/>')
    return "".join(out)


def rack(x1, x2, y, post_h):
    """Rastrelliera: due montanti e la traversa su cui poggiano gli spiedi."""
    o = [f'<ellipse cx="{f((x1 + x2) / 2)}" cy="{f(y + post_h + 8)}" rx="{f((x2 - x1) / 2 + 40)}" ry="16" fill="{{I}}" opacity=".18"/>']
    for x in (x1, x2):
        o.append(f'<rect x="{f(x - 14)}" y="{f(y - 10)}" width="28" height="{f(post_h + 10)}" rx="6" fill="{{GRIGIO}}" stroke="{{I}}" stroke-width="6"/>')
        o.append(f'<rect x="{f(x - 40)}" y="{f(y + post_h - 14)}" width="80" height="22" rx="8" fill="{{GRIGIO}}" stroke="{{I}}" stroke-width="6"/>')
        o.append(f'<circle cx="{f(x)}" cy="{f(y + 30)}" r="5" fill="{{I}}"/>')
    return "".join(o)


def hanging(cx, ytop, w, h, dome, sway=True, rx1=None, rx2=None):
    """Panettone appeso a testa in giù con due spiedi che lo attraversano vicino alla base."""
    body = panettone(cx, ytop + 20, w, h, dome, flip=True)
    sk = []
    for dy in (34,):
        y = ytop + dy
        sk.append(f'<rect x="{f(rx1 - 30)}" y="{f(y - 7)}" width="{f(rx2 - rx1 + 60)}" height="14" rx="7" fill="{{GRIGIO}}" stroke="{{I}}" stroke-width="5"/>')
        sk.append(f'<circle cx="{f(rx2 + 30)}" cy="{f(y)}" r="10" fill="{{A}}" stroke="{{I}}" stroke-width="4"/>')
    g = body
    if sway:
        g = (f'<g style="transform-box:view-box;transform-origin:0 0"><animateTransform attributeName="transform" type="rotate" '
             f'values="-1.5 {f(cx)} {f(ytop + 34)};1.5 {f(cx)} {f(ytop + 34)};-1.5 {f(cx)} {f(ytop + 34)}" dur="3s" '
             f'repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1"/>{body}</g>')
    return g + "".join(sk)


# ---------------------------------------------------------------- copertina: due panettoni appesi
def fig_cover():
    o = [rack(180, 820, 150, 620)]
    o.append(hanging(335, 150, 230, 300, 125, rx1=180, rx2=820))
    o.append(hanging(665, 150, 230, 300, 125, rx1=180, rx2=820))
    return "".join(o)


# ---------------------------------------------------------------- lievito madre nel barattolo
def fig_lievito():
    o = []
    jx, jy, jw, jh = 320, 140, 360, 560
    o.append(f'<ellipse cx="500" cy="{jy + jh + 14}" rx="230" ry="18" fill="{{I}}" opacity=".18"/>')
    # impasto che cresce (dal basso): altezza da 200 a 400
    base = jy + jh - 20
    hs = [200, 200, 400, 400, 200]
    ys = [base - x for x in hs]
    vals_y = ";".join(f(y) for y in ys)
    vals_h = ";".join(f(x) for x in hs)
    kt = "0;.1;.75;.92;1"
    o.append(f'<rect x="{jx + 18}" y="{f(ys[0])}" width="{jw - 36}" height="{hs[0]}" rx="30" fill="{{GIALLO_C}}" stroke="{{I}}" stroke-width="6">'
             f'<animate attributeName="y" values="{vals_y}" keyTimes="{kt}" dur="5s" repeatCount="indefinite"/>'
             f'<animate attributeName="height" values="{vals_h}" keyTimes="{kt}" dur="5s" repeatCount="indefinite"/></rect>')
    # bolle che salgono e crescono
    for i in range(14):
        x = jx + 50 + rnd.random() * (jw - 100)
        r0 = 6 + rnd.random() * 8
        d = 2.5 + rnd.random() * 2
        b = -rnd.random() * d
        y1 = base - 20 - rnd.random() * 40
        y2 = base - 170 - rnd.random() * 30
        o.append(f'<circle cx="{f(x)}" cy="{f(y1)}" r="{f(r0)}" fill="{{L}}" stroke="{{MARRONE}}" stroke-width="3">'
                 f'<animate attributeName="cy" values="{f(y1)};{f(y2)}" dur="{f(d)}s" begin="{f(b)}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="r" values="{f(r0)};{f(r0 * 1.8)}" dur="{f(d)}s" begin="{f(b)}s" repeatCount="indefinite"/></circle>')
    # vetro
    o.append(f'<rect x="{jx}" y="{jy}" width="{jw}" height="{jh}" rx="50" fill="{{AZZURRO_C}}" fill-opacity=".25" stroke="{{I}}" stroke-width="9"/>')
    o.append(f'<path d="M{jx + 34} {jy + 80}V{jy + jh - 90}" stroke="#ffffff" stroke-width="12" stroke-linecap="round" opacity=".6"/>')
    # elastico che segna il livello di partenza
    o.append(f'<rect x="{jx - 10}" y="{base - 212}" width="{jw + 20}" height="22" rx="10" fill="{{A}}" stroke="{{I}}" stroke-width="5"/>')
    # coperchio
    o.append(f'<rect x="{jx + 30}" y="{jy - 50}" width="{jw - 60}" height="56" rx="14" fill="{{GRIGIO}}" stroke="{{I}}" stroke-width="8"/>')
    for i in range(6):
        x = jx + 60 + i * (jw - 120) / 5
        o.append(f'<path d="M{f(x)} {jy - 40}v36" stroke="{{GRIGIO_C}}" stroke-width="5"/>')
    # etichetta x2
    o.append(f'<text x="{jx + jw + 40}" y="{base - 330}" font-family="W" font-weight="900" font-size="64" fill="{{I}}">×2</text>')
    o.append(f'<path d="M{jx + jw + 70} {base - 220}V{base - 300}m-18 22l18-22 18 22" fill="none" stroke="{{I}}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>')
    return "".join(o)


# ---------------------------------------------------------------- rete di glutine con bolle che si gonfiano
def fig_glutine():
    o = []
    X0, Y0, Wd, Hd = 110, 110, 780, 580
    o.append(f'<ellipse cx="500" cy="{Y0 + Hd + 22}" rx="420" ry="20" fill="{{I}}" opacity=".18"/>')
    o.append(f'<rect x="{X0}" y="{Y0}" width="{Wd}" height="{Hd}" rx="60" fill="{{GIALLO_C}}" stroke="{{I}}" stroke-width="9"/>')
    # bolle su griglia sfalsata
    cells = []
    for r in range(3):
        for c in range(4):
            x = X0 + 110 + c * 185 + (90 if r % 2 else 0)
            y = Y0 + 110 + r * 180
            if x > X0 + Wd - 90:
                continue
            cells.append((x, y))
    # fili di glutine tra le bolle vicine
    for i, (x, y) in enumerate(cells):
        for (x2, y2) in cells[i + 1:]:
            if math.hypot(x2 - x, y2 - y) < 215:
                o.append(f'<path d="M{f(x)} {f(y)}L{f(x2)} {f(y2)}" stroke="{{MARRONE_C}}" stroke-width="10" stroke-linecap="round"/>')
    for i, (x, y) in enumerate(cells):
        r0, r1 = 26, 70
        b = -(i % 4) * .25
        o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{r0}" fill="#FFF7DC" stroke="{{MARRONE}}" stroke-width="7">'
                 f'<animate attributeName="r" values="{r0};{r1};{r1};{r0}" keyTimes="0;.6;.85;1" dur="4s" begin="{f(b)}s" '
                 f'repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;0 0 1 1;.4 0 .6 1"/></circle>')
        o.append(f'<circle cx="{f(x - 12)}" cy="{f(y - 12)}" r="6" fill="#ffffff" opacity=".8"/>')
    # lieviti (puntini rossi) che fanno il gas
    for (x, y) in cells[::2]:
        o.append(f'<circle cx="{f(x + 82)}" cy="{f(y + 66)}" r="11" fill="{{A}}" stroke="{{I}}" stroke-width="4"/>')
    return "".join(o)


# ---------------------------------------------------------------- in forno: la cupola sale
def fig_forno():
    o = []
    o.append('<ellipse cx="500" cy="770" rx="400" ry="18" fill="{I}" opacity=".18"/>')
    o.append('<rect x="120" y="40" width="760" height="720" rx="40" fill="{GRIGIO}" stroke="{I}" stroke-width="10"/>')
    o.append('<rect x="170" y="140" width="660" height="560" rx="24" fill="{M}" stroke="{I}" stroke-width="8"/>')
    for i in range(4):
        o.append(f'<circle cx="{220 + i * 90}" cy="92" r="20" fill="{{GRIGIO_C}}" stroke="{{I}}" stroke-width="5"/>')
    o.append('<rect x="640" y="76" width="150" height="34" rx="8" fill="{I}"/>')
    o.append('<text x="715" y="103" font-family="W" font-weight="900" font-size="30" fill="{ARANCIO}" text-anchor="middle">160°</text>')
    # resistenze in alto e in basso che si accendono
    for y in (180, 664):
        pts = " ".join(f"{200 + k * 40},{y + (14 if k % 2 else -14)}" for k in range(16))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{{ARANCIO}}" stroke-width="10" stroke-linejoin="round">'
                 f'<animate attributeName="stroke" values="#8a8a8a;#FF7A1A;#FF7A1A;#8a8a8a" keyTimes="0;.3;.8;1" dur="4s" repeatCount="indefinite"/></polyline>')
    # griglia
    o.append('<path d="M190 600H810" stroke="{I}" stroke-width="8"/>')
    # panettone che cresce: carta fissa, cupola che sale
    cx, y0, w, h = 500, 596, 260, 170
    top = y0 - h
    def d(dh):
        x1, x2 = cx - w / 2 - 16, cx + w / 2 + 16
        c = top - 8 - dh * 1.3
        return f"M{f(x1)} {top - 8}C{f(x1)} {f(c)} {f(x2)} {f(c)} {f(x2)} {top - 8}Q{cx} {top + 6} {f(x1)} {top - 8}Z"
    o.append(f'<path d="{d(20)}" fill="{{GIALLO_C}}" stroke="{{I}}" stroke-width="7">'
             f'<animate attributeName="d" values="{d(20)};{d(150)};{d(150)};{d(20)}" keyTimes="0;.7;.92;1" dur="4s" repeatCount="indefinite" '
             f'calcMode="spline" keySplines=".3 0 .5 1;0 0 1 1;.4 0 .6 1"/>'
             f'<animate attributeName="fill" values="#FFE08C;#8A5A2B;#8A5A2B;#FFE08C" keyTimes="0;.7;.92;1" dur="4s" repeatCount="indefinite"/></path>')
    o.append(f'<rect x="{cx - w / 2}" y="{top}" width="{w}" height="{h}" rx="8" fill="{{MARRONE_C}}" stroke="{{I}}" stroke-width="7"/>')
    for i in range(1, 8):
        x = cx - w / 2 + i * w / 8
        o.append(f'<path d="M{f(x)} {top + 10}V{y0 - 10}" stroke="{{MARRONE}}" stroke-width="4" opacity=".55"/>')
    # frecce di calore che salgono
    for k, x in enumerate((260, 740)):
        o.append(f'<path d="M{x} 560v-200m-20 26l20-26 20 26" fill="none" stroke="{{A}}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round">'
                 f'<animate attributeName="opacity" values="0;1;0" dur="2s" begin="{k * .5}s" repeatCount="indefinite"/></path>')
    o.append('<rect x="170" y="140" width="660" height="560" rx="24" fill="#ffffff" opacity=".08"/>')
    return "".join(o)


# ---------------------------------------------------------------- confronto: dritto si siede, appeso resta alto
def fig_confronto():
    o = []
    # sinistra: dritto sul tavolo, la cupola si affloscia
    o.append('<rect x="40" y="690" width="420" height="24" rx="8" fill="{MARRONE}" stroke="{I}" stroke-width="6"/>')
    o.append(panettone(250, 686, 220, 200, 120, sink=(25, 4)))
    o.append('<text x="250" y="780" font-family="W" font-weight="900" font-size="44" fill="{I}" text-anchor="middle">DRITTO</text>')
    # destra: appeso
    o.append(rack(570, 930, 120, 590))
    o.append(hanging(750, 120, 220, 200, 120, rx1=570, rx2=930))
    o.append('<text x="750" y="780" font-family="W" font-weight="900" font-size="44" fill="{I}" text-anchor="middle">APPESO</text>')
    o.append('<path d="M500 80V700" stroke="{I}" stroke-width="5" stroke-dasharray="14 16" opacity=".5"/>')
    return "".join(o)


spec = {
    "id": "2026-12-25_1300_panettone-testa-in-giu",
    "rubrica": "Spiegato facile",
    "type": "carousel",
    "publish_after": "2026-12-25T13:00:00+01:00",
    "caption": (
        "Perché il panettone si raffredda a testa in giù? 🎄\n\n"
        "Il panettone è un impasto pieno di bolle d'aria: le fa il lievito madre, che mangia gli zuccheri e produce gas. "
        "Il glutine fa da rete e le trattiene come tanti palloncini. In forno il calore le gonfia e la cupola sale.\n\n"
        "Appena sfornato però è ancora morbido, e burro, zucchero e canditi pesano: se restasse dritto si «siederebbe». "
        "Per questo si infilza con due spiedi e si lascia appeso a testa in giù per circa 8 ore, finché la struttura si assesta.\n\n"
        "E per legge (DM 22 luglio 2005) un panettone vero ha lievitazione naturale da pasta acida, almeno il 16% di burro, "
        "il 20% di uvetta e canditi e il 4% di tuorlo.\n\n"
        "Fonte: Decreto ministeriale 22 luglio 2005 (G.U. n. 177 del 1/8/2005); Focus, «Panettone: il dolce impossibile».\n\n"
        "#freesbee #spiegatofacile #panettone #natale #scienzaincucina #lievitomadre #curiosità"),
    "slides": [
        {"kind": "cover", "title": "Il panettone si raffredda a testa in giù", "highlight": "testa in giù",
         "figure": {"viewBox": "0 0 1000 800", "still": 0, "svg": fig_cover()}},
        {"kind": "list", "title": "Un dolce per legge", "highlight": "legge", "icon": "doc",
         "items": ["Lievito madre (pasta acida)", "Almeno 16% di burro", "Almeno 20% uvetta e canditi", "Almeno 4% di tuorlo"]},
        {"kind": "figure", "title": "Il lievito madre", "highlight": "madre", "viewBox": "0 0 1000 800", "still": 3600,
         "caption": "Lieviti e batteri mangiano zuccheri e fanno gas", "svg": fig_lievito()},
        {"kind": "figure", "title": "Una rete di palloncini", "highlight": "palloncini", "viewBox": "0 0 1000 800", "still": 2500,
         "caption": "Il glutine trattiene il gas in tante bolle", "svg": fig_glutine()},
        {"kind": "bars", "title": "Giorni di lievitazione", "highlight": "Giorni", "unit": " ore",
         "bars": [{"label": "Lievito madre", "value": 16}, {"label": "1° impasto", "value": 8},
                  {"label": "2° impasto", "value": 12}, {"label": "3° (fino a)", "value": 12}]},
        {"kind": "figure", "title": "In forno la cupola sale", "highlight": "sale", "viewBox": "0 0 1000 800", "still": 3000,
         "caption": "Il calore gonfia le bolle, poi la crosta si colora", "svg": fig_forno()},
        {"kind": "text", "title": "Appena sfornato è fragile", "highlight": "fragile", "icon": "thermo",
         "body": "Dentro è ancora morbido e pieno di vapore. Burro, zucchero e canditi pesano sulle bolle."},
        {"kind": "figure", "title": "Dritto si siede", "highlight": "siede", "viewBox": "0 0 1000 800", "still": 2600,
         "caption": "Appeso, il peso non schiaccia la cupola", "svg": fig_confronto()},
        {"kind": "number", "number": "8", "label": "ore a testa in giù, infilzato su due spiedi", "icon": "clock"},
        {"kind": "end", "title": "Mandalo a chi sta tagliando il panettone", "highlight": "panettone",
         "body": "Ora sa quanta fatica c'è dietro"},
    ],
}
(HERE / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), "utf-8")
print("ok")
