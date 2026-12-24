#!/usr/bin/env python3
"""Reel in stile "cinema": foto vere in bianco e nero a tutto schermo, parole giganti
a tempo di voce, look scuro con grana e accenti rossi (cerchio rosso dietro i soggetti
scontornati, parola chiave su riquadro rosso).

Uso:  python generator/cinema.py spec.json [--out cartella]   (di default queue/<id>/)

spec.json (stesso formato dei reel normali, con "style": "cinema"):
{
  "id": "...", "rubrica": "Lo sapevi?", "type": "reel", "style": "cinema",
  "publish_after": "...", "caption": "...",
  "title": "La foto che nessuno aveva previsto", "highlight": "nessuno",   # testo in alto
  "photos": {"luna": {"file": "foto/luna.jpg", "credit": "NASA", "license": "Pubblico dominio"}},
  "scenes": [
    {"photo": "luna", "look": "full" | "cutout", "focus": [0.5, 0.4],
     "voice": "Tre astronauti partono per la *Luna*.",    # *parola* = parola gigante
     "words": "center" | "low",                             # low = parole in basso, se il soggetto sta al centro
    }
  ]
}
"look": "full" = foto a tutto schermo con zoom lento; "cutout" = soggetto scontornato
(rembg) su un cerchio rosso, come nel video di riferimento.
Le foto devono avere licenza libera (pubblico dominio, CC0, CC BY con credito nella didascalia).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402  (voce, musica, font)

GEN = render.GEN
ROOT = render.ROOT
R = render.R
FPS = 30
PV_W, PV_H = 1080, 1920        # video a tutto schermo


# ------------------------------------------------------------------ foto

def prepare_photo(src: Path, look: str, focus, tmp: Path, name: str) -> str:
    im = Image.open(src).convert("RGB")
    if look == "cutout":
        from rembg import new_session, remove
        im.thumbnail((1200, 1200))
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
    # full: ritaglio al formato dell'anteprima (con margine per lo zoom) attorno al punto di interesse
    fx, fy = focus or (0.5, 0.5)
    ar = PV_W / PV_H
    w, h = im.size
    cw, ch = (w, w / ar) if w / h < ar else (h * ar, h)
    x = min(max(0, fx * w - cw / 2), w - cw)
    y = min(max(0, fy * h - ch / 2), h - ch)
    im = im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((PV_W, PV_H), Image.LANCZOS)
    g = ImageOps.grayscale(im)
    g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.3)
    p = tmp / f"{name}.jpg"
    g.convert("RGB").save(p, quality=90)
    return p.as_uri()


# ------------------------------------------------------------------ voce

def scene_audio(voice: str, wav: Path) -> tuple[float, list[dict]]:
    """Voce della scena + gruppi di parole con i tempi; *parola* = parola gigante."""
    words = voice.split()
    clean = " ".join(w.replace("*", "") for w in words)
    dur, groups = render.speak_timed(clean, wav)
    big = [bool(re.match(r"^\W*\*.+\*\W*$", w)) for w in words]
    n = 0
    for g in groups:
        for w in g["w"]:
            w["b"] = big[n] if n < len(big) else False
            n += 1
    return dur, groups


# ------------------------------------------------------------------ pagina

CSS = """
@font-face{font-family:W;src:url(FONT1);font-weight:100 900;font-stretch:62% 125%}
@font-face{font-family:W;src:url(FONT2);font-weight:100 900;unicode-range:U+0100-024F}
*{box-sizing:border-box}
body{margin:0;background:#000}
#f{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:W;color:#fff;background:#0a0606}
.bg{position:absolute;inset:0;background:radial-gradient(110% 70% at 50% 40%,#3a0905 0%,#160403 45%,#050101 100%)}
.grain{position:absolute;inset:-120px;opacity:.16;mix-blend-mode:screen;pointer-events:none;z-index:50;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.4 0'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")}
.vig{position:absolute;inset:0;z-index:40;pointer-events:none;
 background:radial-gradient(85% 65% at 50% 45%,transparent 50%,rgba(0,0,0,.8) 100%)}
.pv{position:absolute;inset:0;overflow:hidden}
.ph{position:absolute;inset:0;background-size:cover;background-position:center;will-change:transform}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.45),rgba(0,0,0,.15) 30%,rgba(0,0,0,.25) 60%,rgba(0,0,0,.75) 100%)}
.disc{position:absolute;border-radius:50%;background:#E3170A}
.cut{position:absolute;background-size:contain;background-repeat:no-repeat;background-position:center bottom}
.words{position:absolute;left:60px;right:60px;top:330px;height:880px;display:flex;flex-direction:column;justify-content:center;
 align-items:center;text-align:center;z-index:30;text-shadow:0 6px 40px rgba(0,0,0,.8)}
.ln{display:flex;flex-wrap:wrap;justify-content:center;line-height:1}
.w{display:inline-block;opacity:0;will-change:transform;margin-left:.12em !important;margin-right:.12em !important}
.w.s{font-weight:300;font-stretch:100%;font-size:84px;color:rgba(255,255,255,.92);margin:8px 0}
.w.b{font-weight:900;font-stretch:110%;font-size:200px;letter-spacing:-6px;margin:-6px 0}
.w.m{font-weight:800;font-stretch:105%;font-size:120px;letter-spacing:-2px;margin:4px 0}
.w.b.red{background:#E3170A;color:#fff;padding:6px 34px 22px;border-radius:14px;text-shadow:none;margin-top:14px;margin-bottom:14px}
.flash{position:absolute;inset:0;background:#fff;opacity:0;z-index:45;pointer-events:none}
.brand{position:absolute;left:70px;top:110px;z-index:60;font-weight:900;font-stretch:125%;font-size:34px;letter-spacing:3px;
 text-shadow:0 2px 16px rgba(0,0,0,.6)}
.brand b{color:#E3170A}
.brand i{font-style:normal;opacity:.75;font-weight:600;margin-left:14px;letter-spacing:2px}
.prog{position:absolute;left:0;top:0;height:10px;background:#E3170A;z-index:60}
.ttl{position:absolute;left:70px;right:70px;top:420px;z-index:30;text-align:center;font-weight:900;font-stretch:110%;
 font-size:128px;line-height:.98;letter-spacing:-3px;text-shadow:0 6px 40px rgba(0,0,0,.8);display:none}
.ttl em{font-style:normal;background:#E3170A;padding:0 18px 8px;border-radius:12px;text-shadow:none;
 -webkit-box-decoration-break:clone;box-decoration-break:clone}
.cover .ttl{display:block}
"""

JS = """
const D = DATA;
const $ = s => document.querySelector(s);
const pv = $('.pv'), wordsEl = $('.words'), flash = $('.flash'), grain = $('.grain');
let cur = -1, curG = -2;
const ease = p => 1 - Math.pow(1 - Math.min(1, Math.max(0, p)), 3);
const back = p => { p = Math.min(1, Math.max(0, p)); const c = 2.4; p -= 1; return 1 + (c + 1) * p * p * p + c * p * p; };
function buildScene(i) {
  const S = D.scenes[i];
  pv.innerHTML = '';
  if (S.look === 'cutout') {
    const d = document.createElement('div'); d.className = 'disc';
    const r = 900; d.style.cssText = `width:${r}px;height:${r}px;left:${(1080 - r) / 2}px;top:640px`;
    const c = document.createElement('div'); c.className = 'cut';
    c.style.cssText = `left:60px;right:60px;top:520px;bottom:300px;background-image:url(${S.src})`;
    pv.append(d, c);
  } else {
    const p = document.createElement('div'); p.className = 'ph'; p.style.backgroundImage = `url(${S.src})`;
    const sh = document.createElement('div'); sh.className = 'shade';
    pv.append(p, sh);
  }
}
function renderGroup(G) {
  if (!G) { wordsEl.innerHTML = ''; return; }
  const hasBig = G.w.some(w => w.b);
  let html = '', line = [];
  const flush = () => { if (line.length) { html += '<div class="ln">' + line.join('') + '</div>'; line = []; } };
  G.w.forEach((w, n) => {
    const t = w.t.replace(/[<>&*]/g, '');
    const cls = hasBig ? (w.b ? 'b' + (w.red ? ' red' : '') : 's') : 'm';
    const span = `<span class="w ${cls}" data-n="${n}">${t}</span>`;
    if (w.b) { flush(); line.push(span); flush(); } else line.push(span);
  });
  flush();
  wordsEl.innerHTML = html;
}
window.setT = (ms) => {
  let i = 0;
  for (let n = 0; n < D.scenes.length; n++) if (ms >= D.scenes[n].start) i = n;
  const S = D.scenes[i];
  if (i !== cur) { buildScene(i); cur = i; curG = -2; wordsEl.style.top = S.pos === 'low' ? '980px' : ''; wordsEl.style.height = S.pos === 'low' ? '560px' : ''; }
  const local = ms - S.start, v = local - D.lead, p = local / S.dur;
  const ph = pv.querySelector('.ph');
  if (ph) { const z = 1.05 + 0.13 * p, dx = (i % 2 ? -1 : 1) * 24 * p; ph.style.transform = `scale(${z}) translate(${dx}px,${-14 * p}px)`; }
  const disc = pv.querySelector('.disc'), cut = pv.querySelector('.cut');
  if (disc) disc.style.transform = `scale(${0.6 + 0.4 * back(local / 600) + 0.04 * p})`;
  if (cut) cut.style.transform = `translateY(${(1 - ease(local / 700)) * 200 - 20 * p}px) scale(${1 + 0.06 * p})`;
  flash.style.opacity = i > 0 ? Math.max(0, 0.5 - local / 260).toFixed(3) : 0;
  pv.style.transform = `scale(${1 + 0.06 * Math.max(0, 1 - local / 320)})`;
  let g = -1;
  for (let n = 0; n < S.groups.length; n++) if (v >= S.groups[n].s - 60) g = n;
  if (D.cover) g = -1;
  if (g !== curG) { renderGroup(S.groups[g]); curG = g; }
  if (g >= 0) {
    const G = S.groups[g];
    wordsEl.querySelectorAll('.w').forEach(el => {
      const w = G.w[+el.dataset.n], q = (v - w.s + 60) / 220;
      el.style.opacity = Math.min(1, Math.max(0, q * 1.6)).toFixed(3);
      const sc = el.classList.contains('b') ? 0.4 + 0.6 * back(q) : 0.85 + 0.15 * ease(q);
      el.style.transform = `translateY(${(1 - ease(q)) * 40}px) scale(${sc})`;
      el.style.filter = q < 1 ? `blur(${(1 - ease(q)) * 10}px)` : '';
    });
  }
  $('.prog').style.width = (ms / D.total * 100).toFixed(2) + '%';
  grain.style.transform = `translate(${(ms * 7.3) % 110 - 55}px,${(ms * 3.1) % 90 - 45}px)`;
};
"""


def esc(s: str) -> str:
    import html
    return html.escape(s or "")


def page_html(spec: dict, scenes: list[dict], total: float, cover: bool = False) -> str:
    title = esc(spec.get("title", ""))
    hl = spec.get("highlight")
    if hl and esc(hl) in title:
        title = title.replace(esc(hl), f"<em>{esc(hl)}</em>", 1)
    rub = esc(spec.get("rubrica", "").upper())
    data = {"scenes": [{k: s[k] for k in ("start", "dur", "groups", "look", "src", "pos")} for s in scenes],
            "lead": 350, "total": total * 1000, "cover": cover}
    css = (CSS.replace("FONT1", (render.FONTS / "archivo-latin-wdth-normal.woff2").as_uri())
           .replace("FONT2", (render.FONTS / "archivo-latin-ext-standard-normal.woff2").as_uri()))
    js = JS.replace("DATA", json.dumps(data, ensure_ascii=False))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div id="f" class="{'cover' if cover else ''}">
 <div class="bg"></div><div class="pv"></div>
 <div class="words"></div><div class="ttl" style="{'top:1130px' if scenes[0].get('pos') == 'low' else ''}">{title}</div><div class="flash"></div>
 <div class="vig"></div><div class="grain"></div>
 <div class="brand">FREES<b>BEE</b><i>{rub}</i></div><div class="prog"></div>
</div>
<script>{js}window.setT(0);</script></body></html>"""


def load(page, html_text: str) -> None:
    f = Path(tempfile.mkstemp(suffix=".html", dir=str(GEN))[1])
    f.write_text(html_text, "utf-8")
    try:
        page.goto(f.as_uri())
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
    finally:
        f.unlink()


# ------------------------------------------------------------------ render

def render_cinema(spec: dict, base: Path, out: Path) -> None:
    from playwright.sync_api import sync_playwright
    import numpy as np
    import soundfile as sf
    tmp = Path(tempfile.mkdtemp())
    photos = spec.get("photos", {})
    scenes, audio, sr, t = [], [], None, 0.0
    lead, tail = 0.35, 0.30
    for n, sc in enumerate(spec["scenes"]):
        ph = photos.get(sc["photo"], {"file": sc["photo"]})
        src_path = (base / ph["file"]).resolve()
        look = sc.get("look", "full")
        src = prepare_photo(src_path, look, sc.get("focus"), tmp, f"p{n}")
        thumb = tmp / f"t{n}.jpg"
        im = Image.open(src_path).convert("L")
        im.thumbnail((240, 240))
        im.save(thumb)
        wav = tmp / f"a{n}.wav"
        vdur, groups = scene_audio(sc["voice"], wav)
        if vdur > 8:
            print(f"[attenzione] scena {n + 1}: voce di {vdur:.1f}s, accorciala")
        # parola gigante rossa: una per scena (la prima marcata), le altre bianche
        reds = 0
        for g in groups:
            for w in g["w"]:
                if w["b"] and reds == 0 and sc.get("red", True):
                    w["red"] = True
                    reds = 1
        dur = lead + vdur + tail
        data, rate = sf.read(str(wav), dtype="float32", always_2d=True)
        sr = sr or rate
        data = data.mean(axis=1)
        pad = lambda s: np.zeros(int(sr * s), dtype="float32")  # noqa: E731
        seg = np.concatenate([pad(lead), data, pad(tail)])[: int(sr * dur)]
        seg = np.concatenate([seg, pad(max(0, dur - len(seg) / sr))])
        audio.append(seg)
        scenes.append({"start": round(t * 1000), "dur": round(dur * 1000), "groups": groups, "look": look,
                       "src": src, "src_thumb": thumb.as_uri(), "pos": sc.get("words", "center")})
        t += len(seg) / sr
    total = t
    max_total = 40 if render.rubric_key(spec["rubrica"]) == "losapevi" else 60
    print(f"Durata: {total:.1f}s (massimo {max_total}s)")
    voice = tmp / "voice.wav"
    sf.write(str(voice), np.concatenate(audio), sr)

    silent = tmp / "silent.mp4"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        # copertina: prima scena con la foto ferma e il titolo
        load(page, page_html(spec, scenes, total, cover=True))
        page.evaluate(f"setT({min(scenes[0]['dur'] - 100, 1800)})")
        page.screenshot(path=str(tmp / "cover.png"))
        load(page, page_html(spec, scenes, total))
        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
             "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
             "-maxrate", "7M", "-bufsize", "14M", str(silent)],
            stdin=subprocess.PIPE)
        frames = int(total * FPS)
        for f in range(frames):
            page.evaluate(f"setT({f * 1000 / FPS:.1f})")
            enc.stdin.write(page.screenshot(type="jpeg", quality=90))
            if f % 150 == 0:
                print(f"  fotogramma {f}/{frames}", flush=True)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg ha fallito")
        browser.close()
    # copertina come primo fotogramma, poi il video con la voce
    still = tmp / "still.mp4"
    render.ff("-loop", "1", "-framerate", str(FPS), "-t", "0.2", "-i", str(tmp / "cover.png"), "-vf", "format=yuv420p",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(still))
    lst = tmp / "l.txt"
    lst.write_text(f"file '{still}'\nfile '{silent}'\n")
    joined_v = tmp / "jv.mp4"
    render.ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined_v))
    joined = tmp / "joined.mp4"
    render.ff("-i", str(joined_v), "-i", str(voice), "-filter_complex",
              "[1:a]adelay=200|200,aresample=44100,aformat=channel_layouts=stereo[a]",
              "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(joined))
    render.add_music(spec, joined, out / "video.mp4")
    Image.open(tmp / "cover.png").convert("RGB").save(out / "cover.jpg", quality=92)
    shutil.rmtree(tmp)


def main(argv: list[str]) -> int:
    spec_path = Path(argv[0]).resolve()
    spec = json.loads(spec_path.read_text("utf-8"))
    out = Path(argv[argv.index("--out") + 1]).resolve() if "--out" in argv else ROOT / "queue" / spec["id"]
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    render_cinema(spec, spec_path.parent, out)
    post = {"type": "reel", "caption": spec["caption"], "media": ["video.mp4"], "cover": "cover.jpg",
            "publish_after": spec["publish_after"]}
    (out / "post.json").write_text(json.dumps(post, indent=2, ensure_ascii=False), "utf-8")
    (out / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), "utf-8")
    print(f"Pronto: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
