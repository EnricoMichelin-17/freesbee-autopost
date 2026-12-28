#!/usr/bin/env python3
"""Caroselli con foto vere + pannelli bianchi/neri/rossi e geometrie (decisi da Enrico il 28/12/2026):
foto nei loro colori dentro tagli diagonali, cerchi e cornici sfalsate, pannelli pieni, cerchi,
anelli, puntini e strisce; titoli in maiuscolo con la parola chiave su riquadro rosso.

Uso:  python generator/render.py spec.json --preview anteprima.jpg   (render.py lo chiama da solo)
      python generator/cinema_carosello.py spec.json [--out cartella]   (di default queue/<id>/)
Le foto si cercano e si scaricano con generator/foto.py; i percorsi "file" sono relativi
alla cartella dello spec (come nei reel).

spec.json:
{
  "id": "...", "rubrica": "Spiegato facile", "type": "carousel", "style": "cinema",
  "publish_after": "...", "caption": "...",
  "title": "Cosa tiene su l'ascensore?", "highlight": "tiene",      # titolo della copertina (sulla prima foto)
  "photos": {"vano": {"file": "foto/vano.jpg", "credit": "Library of Congress", "license": "Nessuna restrizione nota"}},
  "slides": [
    {"photo": "vano", "look": "full" | "cutout", "focus": [0.5, 0.4]},          # 1ª slide = copertina
    {"photo": "...", "title": "Appesa a funi", "highlight": "funi",
     "text": "Una o due frasi brevi che spiegano.",                              # facoltativo
     "number": "40–50%",                                                         # facoltativo: cifra gigante sopra il titolo
     "text_pos": "low" | "top"},                                                 # dove vanno le scritte (di default in basso)
    {"photo": "...", "kind": "end", "title": "Mandalo a chi prende sempre le scale", "highlight": "scale",
     "text": "Così la prossima volta sale tranquillo"}
  ]
}
Fino a 10 slide (limite di Instagram). "look": "full" = foto ritagliata a tutto schermo attorno a
"focus"; "cutout" = soggetto scontornato (rembg) su cerchio rosso, per un oggetto solo su fondo pulito.
"""
from __future__ import annotations

import html
import json
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402  (font, cartelle)

GEN, ROOT = render.GEN, render.ROOT
W, H = 1080, 1350


def prepare(src: Path, look: str, focus, tmp: Path, name: str, tone: str = "colore") -> str:
    im = Image.open(src).convert("RGB")
    if look == "cutout":
        from rembg import new_session, remove
        im.thumbnail((1400, 1400))
        cut = remove(im, session=new_session("u2net")).getchannel("A")
        g = ImageOps.grayscale(im).convert("RGB") if tone == "bn" else im
        out = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.15)
        out.putalpha(cut)
        bbox = cut.point(lambda v: 255 if v > 40 else 0).getbbox()
        if bbox:
            out = out.crop(bbox)
        p = tmp / f"{name}.png"
        out.save(p)
        return p.as_uri()
    im.thumbnail((2000, 2000))
    if min(im.size) < 900:
        print(f"[attenzione] {src.name}: foto piccola ({im.width}x{im.height} px), si vedrà sgranata")
    g = ImageOps.grayscale(im).convert("RGB") if tone == "bn" else im
    g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.15)
    p = tmp / f"{name}.jpg"
    g.save(p, quality=92)
    return p.as_uri()


R, K, WH = render.R, render.K, render.W
INK = {K: (WH, R), WH: (K, R), R: (WH, K)}      # sfondo -> (testo, accento)

CSS = """
@font-face{font-family:W;src:url(FONT1);font-weight:100 900;font-stretch:62% 125%}
@font-face{font-family:W;src:url(FONT2);font-weight:100 900;unicode-range:U+0100-024F}
*{box-sizing:border-box}
body{margin:0;background:#000}
#f{position:relative;width:1080px;height:1350px;overflow:hidden;font-family:W}
.ph{position:absolute;background-size:cover;background-repeat:no-repeat}
.cut{position:absolute;background-size:contain;background-repeat:no-repeat;background-position:center bottom}
.grain{position:absolute;inset:-60px;opacity:.10;mix-blend-mode:overlay;pointer-events:none;z-index:50;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.4 0'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")}
.geo{position:absolute;pointer-events:none}
.brand{position:absolute;left:64px;top:60px;z-index:60;font-weight:900;font-stretch:125%;font-size:30px;letter-spacing:3px}
.brand.onph{color:#fff;text-shadow:0 2px 14px rgba(0,0,0,.7)}
.brand b{color:#E3170A}
.brand i{font-style:normal;opacity:.8;font-weight:600;margin-left:12px;letter-spacing:2px}
.prog{position:absolute;left:0;top:0;height:10px;z-index:60}
.num{position:absolute;right:64px;bottom:50px;z-index:60;font-weight:800;font-stretch:110%;font-size:26px;letter-spacing:2px;opacity:.85}
.txt{position:absolute;z-index:30}
.big{font-weight:900;font-stretch:110%;line-height:1;letter-spacing:-2px;margin:0;text-transform:uppercase}
.big em{font-style:normal;padding:0 14px 4px;border-radius:10px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.n{display:inline-block;font-weight:900;font-stretch:110%;line-height:1;letter-spacing:-6px;margin-bottom:22px}
.body{font-weight:500;font-size:40px;line-height:1.25;margin-top:24px}
.swipe{display:inline-block;margin-top:30px;font-weight:800;font-stretch:115%;font-size:28px;letter-spacing:4px}
.follow{display:inline-block;margin-top:34px;border-radius:40px;padding:14px 34px;font-weight:900;font-stretch:115%;font-size:30px;letter-spacing:2px}
"""


def esc(s: str) -> str:
    return html.escape(s or "").replace(" €", "\u00a0€").replace(" %", "\u00a0%")


def hl(title: str, word: str | None, bg_em: str, fg_em: str) -> str:
    t = esc(title)
    if word and esc(word) in t:
        t = t.replace(esc(word), f'<em style="background:{bg_em};color:{fg_em}">{esc(word)}</em>', 1)
    return t


def title_size(title: str, kind: str, width: int = 950) -> int:
    n = len(title)
    if kind == "cover":
        size = 112 if n <= 26 else 98 if n <= 36 else 86
    else:
        size = 88 if n <= 22 else 76 if n <= 32 else 66
    longest = max((len(w) for w in title.split()), default=1)
    return min(size, int(width / (0.8 * longest)))   # la parola più lunga deve stare in una riga


def dots(x, y, cols, rows, gap, r, color):
    c = "".join(f'<circle cx="{i * gap + r}" cy="{j * gap + r}" r="{r}"/>' for i in range(cols) for j in range(rows))
    return (f'<svg class="geo" style="left:{x}px;top:{y}px;z-index:35" width="{cols * gap}" height="{rows * gap}" '
            f'fill="{color}">{c}</svg>')


def ring(x, y, d, w, color, z=35):
    return f'<div class="geo" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px;border-radius:50%;border:{w}px solid {color};z-index:{z}"></div>'


def disc(x, y, d, color, z=5):
    return f'<div class="geo" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px;border-radius:50%;background:{color};z-index:{z}"></div>'


def stripes(x, y, w, h, color, z=35):
    return (f'<div class="geo" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;z-index:{z};'
            f'background:repeating-linear-gradient(-45deg,{color} 0 12px,transparent 12px 30px)"></div>')


# ------------------------------------------------ forme fluide e irregolari

def blob_d(cx, cy, r, rnd, n=7, irr=0.22):
    """Contorno morbido e irregolare (una "macchia") come path SVG."""
    import math
    pts = []
    off = rnd.random() * 6.28
    for k in range(n):
        a = off + k * 2 * math.pi / n
        rr = r * (1 + irr * (rnd.random() * 2 - 1))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d = f"M{(pts[0][0] + pts[1][0]) / 2:.0f} {(pts[0][1] + pts[1][1]) / 2:.0f}"
    for k in range(n):
        p1, p2 = pts[(k + 1) % n], pts[(k + 2) % n]
        d += f" Q{p1[0]:.0f} {p1[1]:.0f} {(p1[0] + p2[0]) / 2:.0f} {(p1[1] + p2[1]) / 2:.0f}"
    return d + "Z"


def blob(x, y, d, color, rnd, z=5, irr=0.22):
    return (f'<svg class="geo" style="left:{x}px;top:{y}px;z-index:{z}" width="{d}" height="{d}">'
            f'<path d="{blob_d(d / 2, d / 2, d * 0.42, rnd, irr=irr)}" fill="{color}"/></svg>')


def wave_edge(w, h, side, rnd, amp=46):
    """Clip-path con un bordo ondulato e inclinato: side="bottom" (foto sopra) o "top" (foto sotto)."""
    y1, y2 = (h - rnd.randint(60, 150), h) if rnd.random() < .5 else (h, h - rnd.randint(60, 150))
    a = amp * (1 if rnd.random() < .5 else -1)
    if side == "bottom":
        return (f"path('M0 0 H{w} V{y2} C{w * .72:.0f} {y2 + a} {w * .5:.0f} {(y1 + y2) / 2 - a:.0f} "
                f"{w * .28:.0f} {(y1 + y2) / 2:.0f} S{w * .08:.0f} {y1 + a * .6:.0f} 0 {y1} Z')")
    t1, t2 = h - y1, h - y2
    return (f"path('M0 {t1} C{w * .25:.0f} {t1 - a} {w * .5:.0f} {(t1 + t2) / 2 + a:.0f} {w * .75:.0f} {(t1 + t2) / 2:.0f} "
            f"S{w * .95:.0f} {t2 - a * .6:.0f} {w} {t2} V{h} H0 Z')")


def shard(x, y, size, color, rnd, z=35):
    """Triangolo irregolare (scheggia)."""
    pts = [(rnd.randint(0, size // 3), rnd.randint(size // 2, size)), (rnd.randint(size // 2, size), rnd.randint(size // 2, size)),
           (rnd.randint(size // 4, size * 3 // 4), rnd.randint(0, size // 3))]
    pp = " ".join(f"{a},{b}" for a, b in pts)
    return f'<svg class="geo" style="left:{x}px;top:{y}px;z-index:{z}" width="{size}" height="{size}"><polygon points="{pp}" fill="{color}"/></svg>'


def band(y, h, angle, color, z=3):
    """Pannello diagonale che attraversa la slide."""
    return (f'<div class="geo" style="left:-200px;top:{y}px;width:1480px;height:{h}px;background:{color};'
            f'transform:rotate({angle}deg);z-index:{z}"></div>')


def pick_layout(i: int, s: dict, n: int) -> str:
    if i == 0:
        return "cover"
    if s.get("kind") == "end":
        return "end"
    if s.get("layout"):
        return s["layout"]
    if s.get("number"):
        return "number"
    return ["split", "circle", "card", "splittop"][i % 4]


def slide_html(spec: dict, i: int, s: dict, src: str, bg: str) -> str:
    n = len(spec["slides"])
    lay = pick_layout(i, s, n)
    import random
    rnd = random.Random(f"{spec['id']}-{i}")
    ink, acc = INK[bg]
    em_bg, em_fg = (K, WH) if bg == R else (R, WH)
    fx, fy = (s.get("focus") or (0.5, 0.5))
    pos = f"background-position:{fx * 100:.0f}% {fy * 100:.0f}%;background-image:url({src})"
    kind = "cover" if i == 0 else s.get("kind", "slide")
    title = spec.get("title", "") if kind == "cover" else s.get("title", "")
    word = spec.get("highlight") if kind == "cover" else s.get("highlight")
    cut = s.get("look") == "cutout"
    g = []          # geometrie e foto
    brand_on_photo = False
    tx = "left:64px;right:64px;bottom:120px"
    num_size = 220
    # ------------------------------------------------ impaginazioni
    if lay == "cover":
        brand_on_photo = True
        g.append(f'<div class="ph" style="inset:0;{pos}"></div>')
        g.append('<div class="geo" style="inset:0;background:linear-gradient(180deg,rgba(0,0,0,.45),transparent 25%)"></div>')
        g.append(f'<div class="geo" style="left:0;top:800px;width:1080px;height:550px;background:{bg};z-index:10;clip-path:{wave_edge(1080, 550, "top", rnd)}"></div>')
        g.append(blob(740, 520, 300, acc, rnd, 12))
        g.append(ring(770, 560, 250, 8, WH if bg != WH else K, 13))
        g.append(shard(900, 180, 120, acc, rnd))
        g.append(dots(64, 150, 6, 3, 34, 6, WH))
        tx = "left:64px;right:64px;bottom:110px"
    elif lay == "split":
        clip = wave_edge(1080, 790, "bottom", rnd) if rnd.random() < .6 else "polygon(0 0,100% 0,100% 84%,0 100%)"
        g.append(f'<div class="ph" style="left:0;top:0;width:1080px;height:790px;clip-path:{clip};{pos}"></div>')
        g.append(blob(800, 560, 230, acc, rnd, 20))
        g.append(shard(40, 640, 110, bg, rnd, 21))
        g.append(dots(820, 1140, 5, 3, 34, 6, acc))
        brand_on_photo = True
        tx = "left:64px;right:64px;top:820px"
    elif lay == "splittop":
        g.append(f'<div class="ph" style="left:0;top:560px;width:1080px;height:790px;clip-path:{wave_edge(1080, 790, "top", rnd)};{pos}"></div>')
        g.append(stripes(800, 150, 216, 120, acc))
        g.append(blob(-120, 420, 300, acc, rnd, 25))
        tx = "left:64px;right:64px;top:180px"
    elif lay == "circle":
        g.append(blob(170, 60, 820, acc, rnd, 4, irr=.18))
        g.append(f'<div class="ph" style="left:200px;top:150px;width:680px;height:680px;z-index:6;clip-path:path(\'{blob_d(340, 340, 330, rnd, irr=.12)}\');{pos}"></div>')
        g.append(ring(150, 100, 780, 6, ink, 7))
        g.append(dots(64, 640, 3, 5, 34, 6, acc))
        tx = "left:64px;right:64px;top:880px"
    elif lay == "card":
        brand_on_photo = True
        g.append(f'<div class="ph" style="inset:0;{pos}"></div>')
        g.append('<div class="geo" style="inset:0;background:linear-gradient(180deg,rgba(0,0,0,.45),transparent 25%)"></div>')
        g.append(ring(760, 160, 250, 10, WH, 20))
        g.append(f'<div class="geo" style="left:-200px;top:{rnd.randint(330, 470)}px;width:1480px;height:46px;background:{acc};transform:rotate({rnd.choice([-9, -7, 7, 9])}deg);z-index:15;opacity:.95"></div>')
        g.append(shard(820, 380, 140, WH, rnd, 16))
        g.append(f'<div class="geo" style="left:64px;right:40px;bottom:72px;height:var(--h);background:{acc if bg != acc else ink};z-index:24;transform:translate(18px,18px)"></div>')
        g.append(f'<div class="geo card" style="left:46px;right:58px;bottom:90px;height:var(--h);background:{bg};z-index:25"></div>')
        tx = "left:96px;right:110px;bottom:140px"
    elif lay == "number":
        g.append(f'<div class="ph" style="left:540px;top:150px;width:476px;height:560px;border-radius:24px;z-index:6;{pos}"></div>')
        g.append(f'<div class="geo" style="left:556px;top:166px;width:476px;height:560px;border-radius:24px;border:8px solid {acc};z-index:5;transform:translate(18px,18px)"></div>')
        g.append(stripes(64, 600, 300, 90, acc))
        g.append(blob(-160, 120, 520, acc if bg != acc else ink, rnd, 2, irr=.25))
        g.append(band(rnd.randint(1265, 1290), 26, rnd.choice([-3, 3]), acc if bg != acc else ink, 3))
        tx = "left:64px;right:64px;bottom:120px"
        num_size = 200
    elif lay == "end":
        g.append(blob(300, 110, 480, acc, rnd, 4))
        g.append(band(1180, 40, -5, acc, 3))
        g.append(f'<div class="ph" style="left:370px;top:180px;width:340px;height:340px;border-radius:50%;z-index:6;{pos}"></div>')
        g.append(ring(300, 110, 480, 6, ink, 7))
        g.append(dots(64, 150, 4, 4, 34, 6, acc))
        g.append(stripes(800, 420, 216, 100, acc))
        tx = "left:64px;right:64px;top:640px;text-align:center"
    if cut and lay in ("split", "card", "cover"):
        pass
    # ------------------------------------------------ testo
    parts = []
    if s.get("number") and kind == "slide":
        nb = acc if lay != "card" else acc
        parts.append(f'<div class="n" style="font-size:{num_size}px;color:{nb}">{esc(s["number"])}</div>')
    if title:
        parts.append(f'<h1 class="big" style="font-size:{title_size(title, kind)}px">{hl(title, word, em_bg, em_fg)}</h1>')
    if s.get("text") and kind != "cover":
        parts.append(f'<div class="body">{esc(s["text"])}</div>')
    if kind == "cover":
        parts.append(f'<div class="swipe" style="color:{acc if bg != R else K}">SCORRI →</div>')
    if kind == "end":
        parts.append(f'<div class="follow" style="background:{acc};color:{WH}">SEGUI @FREESBEEIT</div>')
    rub = esc(spec.get("rubrica", "").upper())
    css = (CSS.replace("FONT1", (render.FONTS / "archivo-latin-wdth-normal.woff2").as_uri())
           .replace("FONT2", (render.FONTS / "archivo-latin-ext-standard-normal.woff2").as_uri()))
    bcls = "brand onph" if brand_on_photo else "brand"
    bcol = "" if brand_on_photo else f"color:{ink}"
    script = ""
    if lay == "card":   # il riquadro del testo segue l'altezza delle scritte
        script = ("<script>const t=document.querySelector('.txt').getBoundingClientRect();"
                  "document.getElementById('f').style.setProperty('--h',(t.height+100)+'px');</script>")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div id="f" style="background:{bg};color:{ink}">{''.join(g)}
<div class="txt" style="{tx}">{''.join(parts)}</div><div class="grain"></div>
<div class="{bcls}" style="{bcol}">FREES<b style="{'color:' + K if bg == R and not brand_on_photo else ''}">BEE</b><i>{rub}</i></div>
<div class="prog" style="width:{(i + 1) / n * 100:.1f}%;background:{acc}"></div>
<div class="num" style="color:{ink if lay not in ('card',) else ink}">{i + 1}/{n}</div></div>{script}</body></html>"""


def check(page) -> list[str]:
    """Avvisi: scritte che escono dalla slide o che finiscono sotto il marchio in alto."""
    return page.evaluate("""() => {
      const out = [], r = document.querySelector('.txt').getBoundingClientRect();
      if (r.top < 120) out.push('le scritte arrivano troppo in alto (sotto il marchio)');
      const ph = [...document.querySelectorAll('.ph')].map(e => e.getBoundingClientRect());
      if (r.bottom > 1300) out.push('le scritte escono in basso');
      document.querySelectorAll('.big,.body,.n').forEach(e => { if (e.scrollWidth > e.clientWidth + 2) out.push('una parola è troppo lunga per la riga'); });
      return out;
    }""")


def render_cinema_carousel(spec: dict, base: Path, out: Path) -> list[str]:
    from playwright.sync_api import sync_playwright
    if len(spec["slides"]) > 10:
        raise SystemExit("Instagram accetta al massimo 10 slide")
    tmp = Path(tempfile.mkdtemp())
    photos = spec.get("photos", {})
    names = []
    bgs = render.backgrounds(spec)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for i, s in enumerate(spec["slides"]):
            ph = photos.get(s["photo"], {"file": s["photo"]})
            src = prepare((base / ph["file"]).resolve(), s.get("look", "full"), s.get("focus"), tmp, f"p{i}",
                          s.get("tone", spec.get("tone", "colore")))
            f = tmp / f"s{i}.html"
            f.write_text(slide_html(spec, i, s, src, bgs[i]), "utf-8")
            page.goto(f.as_uri())
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(250)
            for w in check(page):
                print(f"[attenzione] slide {i + 1}: {w}")
            png = tmp / f"s{i}.png"
            page.screenshot(path=str(png))
            name = f"{i + 1:02d}.jpg"
            Image.open(png).convert("RGB").save(out / name, quality=92)
            names.append(name)
        browser.close()
    shutil.rmtree(tmp)
    return names


def main(argv: list[str]) -> int:
    spec_path = Path(argv[0]).resolve()
    spec = json.loads(spec_path.read_text("utf-8"))
    out = Path(argv[argv.index("--out") + 1]).resolve() if "--out" in argv else ROOT / "queue" / spec["id"]
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    media = render_cinema_carousel(spec, spec_path.parent, out)
    post = {"type": "carousel", "caption": spec["caption"], "media": media, "publish_after": spec["publish_after"]}
    (out / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False), "utf-8")
    (out / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), "utf-8")
    print(f"Pronto: {out} (carousel, {len(media)} file)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
