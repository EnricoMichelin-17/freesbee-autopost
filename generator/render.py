#!/usr/bin/env python3
"""Trasforma uno spec.json in un post pronto per la coda (queue/<id>/).

Uso:  python generator/render.py spec.json [--preview anteprima.jpg]

spec.json:
{
  "id": "2026-12-10_0800_perche-il-ghiaccio-galleggia",   # cartella in queue/
  "rubrica": "Lo sapevi?",          # "Lo sapevi?" | "Spiegato facile" | "Soldi in tasca"
  "type": "carousel",               # "carousel" (1080x1350, JPEG) | "reel" (1080x1920, MP4)
  "publish_after": "2026-12-10T08:00:00+01:00",
  "caption": "Testo della didascalia… Fonte: …",
  "slides": [
    {"kind": "cover",  "title": "Il ghiaccio infrange una regola", "highlight": "regola", "subtitle": "…"},
    {"kind": "text",   "title": "Titolo breve", "body": "Due o tre frasi semplici."},
    {"kind": "number", "number": "+9%", "label": "il volume dell'acqua quando gela"},
    {"kind": "list",   "title": "In pratica", "items": ["…", "…", "…"]},
    {"kind": "end",    "title": "Ti è servito?", "body": "Salvalo e mandalo a chi deve saperlo"}
  ]
}
Stile: piatto, solo rosso #E3170A, bianco e nero, font Archivo largo in maiuscolo.
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
R, K, W = "#E3170A", "#0B0B0B", "#FFFFFF"
# Schema colori delle slide a rotazione: (sfondo, testo, accento)
THEMES = [(K, W, R), (R, W, K), (W, K, R)]


def esc(s: str) -> str:
    # Spazio non separabile prima di € e % così non vanno a capo da soli
    return html.escape(s or "").replace(" €", "\u00a0€").replace(" %", "\u00a0%").replace("-", "-\u2060")


def title_html(title: str, highlight: str | None, accent: str) -> str:
    t = esc(title)
    if highlight and highlight in title:
        h = esc(highlight)
        t = t.replace(h, f'<span style="color:{accent}">{h}</span>', 1)
    return t


def fit(text: str, base: int, per_char: float, lo: int) -> int:
    """Riduce la dimensione del titolo per i testi lunghi."""
    return max(lo, int(base - per_char * max(0, len(text) - 18)))


def slide_html(s: dict, i: int, total: int, rubrica: str, w: int, h: int, anim: bool) -> str:
    bg, fg, ac = THEMES[0] if s["kind"] in ("cover",) else THEMES[i % 3]
    if s["kind"] == "end":
        bg, fg, ac = THEMES[2]
    tall = h > 1500
    top = 420 if tall else 220
    a = (lambda d: f"animation:in .6s cubic-bezier(.2,.8,.2,1) {d}s both;") if anim else (lambda d: "")
    disc = ""
    body = ""
    k = s["kind"]
    if k == "cover":
        size = fit(s["title"], 150 if tall else 132, 2.2, 78)
        disc = f'<div class="disc" style="width:520px;height:520px;right:-140px;top:-120px;background:{R};{a(0)}"></div>'
        body = (f'<div class="t" style="top:{h*0.38:.0f}px;font-size:{size}px;{a(.15)}">{title_html(s["title"], s.get("highlight"), ac)}</div>'
                f'<div class="bar" style="bottom:{h*0.24:.0f}px;background:{ac};{a(.35)}"></div>'
                f'<div class="p" style="bottom:{h*0.12:.0f}px;{a(.45)}">{esc(s.get("subtitle", ""))}</div>')
    elif k == "text":
        size = fit(s["title"], 96, 1.6, 60)
        body = (f'<div class="t" style="top:{top}px;font-size:{size}px;{a(.05)}">{title_html(s["title"], s.get("highlight"), ac)}</div>'
                f'<div class="p big" style="top:{top + 380 + (120 if tall else 0)}px;{"font-size:62px;" if tall else ""}{a(.3)}">{esc(s.get("body", ""))}</div>')
    elif k == "number":
        body = (f'<div class="t" style="top:{h*0.25:.0f}px;font-size:{max(140, min(300, int(1350 / max(1, len(s["number"])))))}px;line-height:.8;color:{ac if bg != R else W};{a(.05)}">{esc(s["number"])}</div>'
                f'<div class="t" style="top:{h*0.52:.0f}px;font-size:{fit(s.get("label", ""), 84, 1.1, 54)}px;{a(.3)}">{esc(s.get("label", ""))}</div>')
    elif k == "list":
        items = "".join(f'<div style="{a(.25 + n * .2)}">→ {esc(x)}</div>' for n, x in enumerate(s.get("items", [])))
        body = (f'<div class="t" style="top:{top}px;font-size:{fit(s["title"], 110, 2, 70)}px;{a(.05)}">{title_html(s["title"], s.get("highlight"), ac)}</div>'
                f'<div class="box" style="top:{top + 300 + (100 if tall else 0)}px;border-color:{fg if bg == W else K}">{items}</div>')
    elif k == "end":
        disc = f'<div class="disc" style="width:360px;height:360px;left:{(w-360)//2}px;top:{h*0.13:.0f}px;background:{R};{a(0)}"></div>'
        body = (f'<div class="t c" style="top:{h*0.45:.0f}px;font-size:{fit(s.get("title", ""), 104, 2, 64)}px;{a(.15)}">{title_html(s.get("title", ""), s.get("highlight"), ac)}</div>'
                f'<div class="p c" style="top:{h*0.66:.0f}px;{a(.3)}">{esc(s.get("body", ""))}</div>'
                f'<div class="c" style="position:absolute;left:0;right:0;top:{h*0.78:.0f}px;{a(.45)}"><span class="pill">SEGUI @FREESBEEIT</span></div>')
    else:
        raise ValueError(f"slide sconosciuta: {k}")

    page = f"{i + 1}/{total}" if not anim else ""
    logo_bee = W if bg == R else R
    logo_free = K if bg == R else fg
    return f"""
<div class="s" style="width:{w}px;height:{h}px;background:{bg};color:{fg}">
 {disc}
 <div class="logo" style="color:{logo_free}">FREES<span style="color:{logo_bee}">BEE</span></div>
 <div class="rub" style="color:{logo_free}">{esc(rubrica.upper())}</div>
 {body}
 <div class="n" style="color:{fg};opacity:.6">{page}</div>
</div>"""


CSS = f"""
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-wdth-normal.woff2').as_uri()});font-weight:100 900;font-stretch:62% 125%}}
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-ext-standard-normal.woff2').as_uri()});font-weight:100 900;unicode-range:U+0100-024F}}
body{{margin:0;background:#000}}
.s{{position:relative;overflow:hidden;font-family:W;font-weight:900;font-stretch:125%}}
.logo{{position:absolute;top:66px;left:76px;font-size:36px;letter-spacing:2px}}
.rub{{position:absolute;top:116px;left:76px;font-size:24px;letter-spacing:3px;opacity:.75}}
.t{{position:absolute;left:76px;right:70px;line-height:.9;letter-spacing:-1px;text-transform:uppercase}}
.c{{text-align:center}} .t.c{{left:50px;right:50px}}
.p{{position:absolute;left:76px;right:76px;font-weight:600;font-stretch:100%;font-size:44px;line-height:1.3}}
.p.big{{font-size:52px;line-height:1.32}}
.n{{position:absolute;bottom:60px;right:76px;font-size:26px;letter-spacing:3px}}
.disc{{position:absolute;border-radius:50%}}
.disc:after{{content:"";position:absolute;inset:18%;border-radius:50%;border:14px solid #fff}}
.bar{{position:absolute;left:76px;width:160px;height:14px}}
.box{{position:absolute;left:76px;right:76px;border-radius:40px;border:6px solid;background:#fff;color:{K};padding:44px 54px;font-weight:700;font-stretch:100%;font-size:44px;line-height:1.55}}
.pill{{display:inline-block;padding:16px 40px;border-radius:999px;background:{K};color:#fff;font-size:32px;letter-spacing:2px}}
@keyframes in{{from{{opacity:0;transform:translateY(60px)}}to{{opacity:1;transform:none}}}}
"""


def doc(inner: str) -> str:
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{inner}</body></html>'


def load(page, html_text: str) -> None:
    """Carica l'HTML da file:// così i font locali vengono caricati davvero."""
    f = Path(tempfile.mkstemp(suffix=".html", dir=str(FONTS.parent))[1])
    f.write_text(html_text, "utf-8")
    try:
        page.goto(f.as_uri())
        page.evaluate("document.fonts.ready")
    finally:
        f.unlink()


def scene_seconds(s: dict) -> float:
    words = sum(len(str(s.get(f, "")).split()) for f in ("title", "subtitle", "body", "label", "number"))
    words += sum(len(x.split()) for x in s.get("items", []))
    return min(7.0, max(2.8, 1.2 + words * 0.32))  # tempo per leggere con calma


def render_carousel(spec: dict, out: Path, pw) -> list[str]:
    slides = spec["slides"]
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1080, "height": 1350})
    names = []
    for i, s in enumerate(slides):
        load(page, doc(slide_html(s, i, len(slides), spec["rubrica"], 1080, 1350, False)))
        page.wait_for_timeout(300)
        png = out / f"_{i}.png"
        page.screenshot(path=str(png))
        name = f"{i + 1:02d}.jpg"
        Image.open(png).convert("RGB").save(out / name, quality=92)
        png.unlink()
        names.append(name)
    browser.close()
    return names


def render_reel(spec: dict, out: Path, pw) -> list[str]:
    slides = spec["slides"]
    tmp = Path(tempfile.mkdtemp())
    clips = []
    browser = pw.chromium.launch()
    for i, s in enumerate(slides):
        secs = scene_seconds(s)
        ctx = browser.new_context(viewport={"width": 1080, "height": 1920},
                                  record_video_dir=str(tmp / f"v{i}"),
                                  record_video_size={"width": 1080, "height": 1920})
        page = ctx.new_page()
        load(page, doc(slide_html(s, i, len(slides), spec["rubrica"], 1080, 1920, True)))
        page.wait_for_timeout(int(secs * 1000) + 400)
        ctx.close()
        raw = next((tmp / f"v{i}").glob("*.webm"))
        clip = tmp / f"c{i}.mp4"
        # Taglia il primo istante bianco di caricamento e normalizza a 30 fps
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.35", "-i", str(raw),
                        "-t", f"{secs:.2f}", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "20", "-an", str(clip)], check=True)
        clips.append(clip)
        if i == 0:
            page_shot = browser.new_page(viewport={"width": 1080, "height": 1920})
            load(page_shot, doc(slide_html(s, 0, len(slides), spec["rubrica"], 1080, 1920, False)))
            page_shot.wait_for_timeout(300)
            page_shot.screenshot(path=str(tmp / "cover.png"))
            page_shot.close()
    browser.close()

    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{c}'\n" for c in clips))
    # Concatena e aggiunge una traccia audio silenziosa (alcuni player la richiedono)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out / "video.mp4")], check=True)
    Image.open(tmp / "cover.png").convert("RGB").save(out / "cover.jpg", quality=92)
    shutil.rmtree(tmp)
    return ["video.mp4"]


def main(argv: list[str]) -> int:
    spec = json.loads(Path(argv[0]).read_text("utf-8"))
    out = ROOT / "queue" / spec["id"]
    out.mkdir(parents=True, exist_ok=True)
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
        thumbs = [Image.open(p).resize((360, int(360 * Image.open(p).height / Image.open(p).width))) for p in imgs]
        sheet = Image.new("RGB", (370 * len(thumbs), max(t.height for t in thumbs)), "#777")
        for n, t in enumerate(thumbs):
            sheet.paste(t, (n * 370, 0))
        sheet.save(target, quality=85)
    print(f"Pronto: queue/{spec['id']} ({spec['type']}, {len(media)} file)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
