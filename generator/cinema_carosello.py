#!/usr/bin/env python3
"""Caroselli in stile "cinema", lo stesso look dei reel (deciso da Enrico il 28/12/2026):
foto vere in bianco e nero a tutto schermo, look scuro con grana e vignettatura, titoli
giganti con la parola chiave su riquadro rosso, soggetti scontornati su cerchio rosso.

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


def prepare(src: Path, look: str, focus, tmp: Path, name: str) -> str:
    im = Image.open(src).convert("RGB")
    if look == "cutout":
        from rembg import new_session, remove
        im.thumbnail((1400, 1400))
        g = ImageOps.grayscale(im)
        g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.25).convert("RGB")
        cut = remove(im, session=new_session("u2net")).getchannel("A")
        out = g.copy()
        out.putalpha(cut)
        bbox = cut.point(lambda v: 255 if v > 40 else 0).getbbox()
        if bbox:
            out = out.crop(bbox)
        p = tmp / f"{name}.png"
        out.save(p)
        return p.as_uri()
    fx, fy = focus or (0.5, 0.5)
    ar = W / H
    w, h = im.size
    cw, ch = (w, w / ar) if w / h < ar else (h * ar, h)
    x = min(max(0, fx * w - cw / 2), w - cw)
    y = min(max(0, fy * h - ch / 2), h - ch)
    im = im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.LANCZOS)
    g = ImageOps.grayscale(im)
    g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.3)
    if min(cw, ch) < 700:
        print(f"[attenzione] {src.name}: ritaglio piccolo ({int(cw)}x{int(ch)} px), la foto si vedrà sgranata")
    p = tmp / f"{name}.jpg"
    g.convert("RGB").save(p, quality=92)
    return p.as_uri()


CSS = """
@font-face{font-family:W;src:url(FONT1);font-weight:100 900;font-stretch:62% 125%}
@font-face{font-family:W;src:url(FONT2);font-weight:100 900;unicode-range:U+0100-024F}
*{box-sizing:border-box}
body{margin:0;background:#000}
#f{position:relative;width:1080px;height:1350px;overflow:hidden;font-family:W;color:#fff;background:#0a0606}
.bg{position:absolute;inset:0;background:radial-gradient(110% 70% at 50% 40%,#3a0905 0%,#160403 45%,#050101 100%)}
.ph{position:absolute;inset:0;background-size:cover;background-position:center}
.shade{position:absolute;inset:0}
.low .shade{background:linear-gradient(180deg,rgba(0,0,0,.55),rgba(0,0,0,.05) 22%,rgba(0,0,0,.15) 45%,rgba(0,0,0,.82) 75%,rgba(0,0,0,.92) 100%)}
.top .shade{background:linear-gradient(180deg,rgba(0,0,0,.92),rgba(0,0,0,.8) 30%,rgba(0,0,0,.15) 58%,rgba(0,0,0,.05) 80%,rgba(0,0,0,.55) 100%)}
.disc{position:absolute;border-radius:50%;background:#E3170A}
.disc.ring{background:none;border:6px solid #E3170A}
.cut{position:absolute;background-size:contain;background-repeat:no-repeat;background-position:center bottom}
.grain{position:absolute;inset:-60px;opacity:.16;mix-blend-mode:screen;pointer-events:none;z-index:50;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.4 0'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")}
.vig{position:absolute;inset:0;z-index:40;pointer-events:none;background:radial-gradient(90% 70% at 50% 45%,transparent 50%,rgba(0,0,0,.75) 100%)}
.leak{position:absolute;z-index:41;pointer-events:none;mix-blend-mode:screen;width:1100px;height:1100px;
 background:radial-gradient(closest-side,rgba(255,60,20,.55),rgba(227,23,10,.2) 45%,transparent 75%)}
.brand{position:absolute;left:64px;top:64px;z-index:60;font-weight:900;font-stretch:125%;font-size:30px;letter-spacing:3px;text-shadow:0 2px 16px rgba(0,0,0,.6)}
.brand b{color:#E3170A}
.brand i{font-style:normal;opacity:.78;font-weight:600;margin-left:12px;letter-spacing:2px}
.prog{position:absolute;left:0;top:0;height:10px;background:#E3170A;z-index:60}
.num{position:absolute;right:64px;bottom:52px;z-index:60;font-weight:800;font-stretch:110%;font-size:26px;letter-spacing:2px;opacity:.8}
.txt{position:absolute;left:64px;right:64px;z-index:30;text-shadow:0 6px 40px rgba(0,0,0,.85)}
.low .txt{bottom:120px}
.top .txt{top:150px}
.big{font-weight:900;font-stretch:110%;line-height:.98;letter-spacing:-2px;margin:0}
.big em{font-style:normal;background:#E3170A;padding:0 16px 6px;border-radius:12px;text-shadow:none;
 -webkit-box-decoration-break:clone;box-decoration-break:clone}
.n{display:inline-block;font-weight:900;font-stretch:110%;font-size:190px;line-height:1;letter-spacing:-6px;
 background:#E3170A;padding:6px 30px 20px;border-radius:14px;text-shadow:none;margin-bottom:26px}
.body{font-weight:500;font-stretch:100%;font-size:42px;line-height:1.22;margin-top:26px;color:rgba(255,255,255,.95);
 text-shadow:0 0 18px rgba(0,0,0,.95),0 4px 30px rgba(0,0,0,.9)}
.cover .txt{text-align:center}
.cover .big{font-size:118px;letter-spacing:-3px}
.swipe{display:inline-block;margin-top:34px;font-weight:800;font-stretch:115%;font-size:28px;letter-spacing:4px;opacity:.85}
.end .txt{text-align:center}
.follow{display:inline-block;margin-top:34px;background:#E3170A;border-radius:40px;padding:14px 34px;font-weight:900;
 font-stretch:115%;font-size:30px;letter-spacing:2px}
.oncut .n,.oncut .big em{background:#0a0606}
"""


def esc(s: str) -> str:
    return html.escape(s or "").replace(" €", "\u00a0€").replace(" %", "\u00a0%")


def hl(title: str, word: str | None) -> str:
    t = esc(title)
    if word and esc(word) in t:
        t = t.replace(esc(word), f"<em>{esc(word)}</em>", 1)
    return t


def title_size(title: str, kind: str) -> int:
    n = len(title)
    if kind == "cover":
        return 118 if n <= 26 else 104 if n <= 36 else 92
    return 96 if n <= 22 else 84 if n <= 32 else 74


def slide_html(spec: dict, i: int, s: dict, src: str) -> str:
    n = len(spec["slides"])
    kind = "cover" if i == 0 else s.get("kind", "slide")
    pos = s.get("text_pos", "low")
    look = s.get("look", "full")
    if look == "cutout":
        pic = (f'<div class="disc" style="width:760px;height:760px;left:160px;top:{230 if pos == "low" else 470}px"></div>'
               f'<div class="disc ring" style="width:880px;height:880px;left:100px;top:{170 if pos == "low" else 410}px"></div>'
               f'<div class="cut" style="left:90px;right:90px;top:{150 if pos == "low" else 400}px;height:{820 if pos == "low" else 860}px;background-image:url({src})"></div>')
    else:
        pic = f'<div class="ph" style="background-image:url({src})"></div>'
    leak = [("-420px", "-380px"), ("380px", "-460px"), ("-500px", "640px"), ("420px", "560px")][i % 4]
    title = spec.get("title", "") if kind == "cover" else s.get("title", "")
    word = spec.get("highlight") if kind == "cover" else s.get("highlight")
    parts = []
    if s.get("number") and kind == "slide":
        parts.append(f'<div class="n">{esc(s["number"])}</div>')
    if title:
        parts.append(f'<h1 class="big" style="font-size:{title_size(title, kind)}px">{hl(title, word)}</h1>')
    if s.get("text") and kind != "cover":
        parts.append(f'<div class="body">{esc(s["text"])}</div>')
    if kind == "cover":
        parts.append('<div class="swipe">SCORRI →</div>')
    if kind == "end":
        parts.append('<div class="follow">SEGUI @FREESBEEIT</div>')
    rub = esc(spec.get("rubrica", "").upper())
    css = (CSS.replace("FONT1", (render.FONTS / "archivo-latin-wdth-normal.woff2").as_uri())
           .replace("FONT2", (render.FONTS / "archivo-latin-ext-standard-normal.woff2").as_uri()))
    cls = f"{kind} {pos} {'oncut' if look == 'cutout' else ''}"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div id="f" class="{cls}"><div class="bg"></div>{pic}<div class="shade"></div>
<div class="leak" style="left:{leak[0]};top:{leak[1]}"></div>
<div class="txt">{''.join(parts)}</div><div class="vig"></div><div class="grain"></div>
<div class="brand">FREES<b>BEE</b><i>{rub}</i></div><div class="prog" style="width:{(i + 1) / n * 100:.1f}%"></div>
<div class="num">{i + 1}/{n}</div></div></body></html>"""


def check(page) -> list[str]:
    """Avvisi: scritte che escono dalla slide o che finiscono sotto il marchio in alto."""
    return page.evaluate("""() => {
      const out = [], r = document.querySelector('.txt').getBoundingClientRect();
      if (r.top < 120) out.push('le scritte arrivano troppo in alto (sotto il marchio)');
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
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for i, s in enumerate(spec["slides"]):
            ph = photos.get(s["photo"], {"file": s["photo"]})
            src = prepare((base / ph["file"]).resolve(), s.get("look", "full"), s.get("focus"), tmp, f"p{i}")
            f = tmp / f"s{i}.html"
            f.write_text(slide_html(spec, i, s, src), "utf-8")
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
