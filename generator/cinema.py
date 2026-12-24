#!/usr/bin/env python3
"""Reel in stile "cinema": foto vere in bianco e nero, parole giganti a tempo di voce,
look scuro con grana e accenti rossi, tutto dentro una finta schermata di montaggio
in prospettiva (a sinistra la chat di Claude che spiega cosa sta facendo, sotto la
timeline con la forma d'onda e la testina rossa).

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
     "note": "lancio, «Luna» in grande"}                    # riga nella chat di Claude (facoltativa)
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
PV_W, PV_H = 600, 900          # area di anteprima dentro la schermata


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
    im = im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((PV_W * 2, PV_H * 2), Image.LANCZOS)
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
#f{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:W;color:#fff;
 background:radial-gradient(120% 60% at 50% 0%,#5a0b06 0%,#250504 38%,#090202 70%,#000 100%)}
#f:before{content:"";position:absolute;left:0;right:0;top:300px;height:1400px;
 background:linear-gradient(180deg,transparent,rgba(227,23,10,.10) 50%,transparent);filter:blur(30px)}
.grain{position:absolute;inset:-100px;opacity:.13;mix-blend-mode:screen;pointer-events:none;z-index:50;
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.4 0'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")}
.vig{position:absolute;inset:0;z-index:49;pointer-events:none;
 background:radial-gradient(90% 70% at 50% 45%,transparent 55%,rgba(0,0,0,.75) 100%)}
.hdr{position:absolute;left:70px;right:70px;top:120px;z-index:10}
.brand{font-weight:900;font-stretch:125%;font-size:30px;letter-spacing:3px}
.brand b{color:#E3170A}
.brand i{font-style:normal;opacity:.65;font-weight:600;margin-left:14px;letter-spacing:2px}
.ttl{margin-top:22px;font-weight:600;font-stretch:100%;font-size:68px;line-height:1.06;letter-spacing:-.5px}
.ttl em{font-style:normal;color:#E3170A;font-weight:800}
.stage{position:absolute;left:-40px;top:370px;width:1160px;height:1200px;perspective:1700px;z-index:5}
.scr{position:absolute;left:70px;top:0;width:1070px;height:1170px;border-radius:26px;
 background:#141010;border:2px solid rgba(255,255,255,.10);
 transform:rotateY(-17deg) rotateX(4deg) rotateZ(-1.5deg);transform-origin:20% 50%;
 box-shadow:0 60px 120px rgba(0,0,0,.8),0 0 0 1px rgba(227,23,10,.25),0 0 90px rgba(227,23,10,.18);overflow:hidden}
.top{position:absolute;left:0;right:0;top:0;height:46px;border-bottom:1px solid rgba(255,255,255,.08);
 display:flex;align-items:center;padding:0 20px;gap:10px;font:600 17px W;color:rgba(255,255,255,.55)}
.dot{width:12px;height:12px;border-radius:50%;background:#3a3434}
.top .tc{margin-left:auto;font-family:monospace;font-size:18px;color:rgba(255,255,255,.7)}
.top .ed{color:#E3170A;font-weight:800;letter-spacing:2px;font-size:14px;margin-left:16px}
.thumbs{position:absolute;left:14px;top:62px;width:96px;bottom:176px;display:flex;flex-direction:column;gap:10px;overflow:hidden}
.thumbs div{height:76px;border-radius:8px;background-size:cover;background-position:center;filter:grayscale(1) contrast(1.2);
 border:2px solid transparent;opacity:.55;flex:none}
.thumbs div.on{border-color:#E3170A;opacity:1}
.chat{position:absolute;left:124px;top:62px;width:280px;bottom:176px;border-radius:14px;background:#1d1818;
 padding:16px 16px;font:500 16px/1.38 W;font-stretch:100%;color:rgba(255,255,255,.82);overflow:hidden}
.chat .who{font-weight:800;font-size:17px;color:#fff;display:flex;align-items:center;gap:8px;margin-bottom:12px}
.chat .who span{width:16px;height:16px;border-radius:4px;background:#d97757}
.chat .who small{margin-left:auto;font-weight:600;color:rgba(255,255,255,.4);font-size:13px}
.msgs{position:absolute;left:16px;right:16px;bottom:64px;display:flex;flex-direction:column;gap:9px}
.m{opacity:0}
.m.u{align-self:flex-end;background:#2c2525;border-radius:12px;padding:8px 12px;max-width:92%}
.m.c .tag{display:inline-block;font-size:12px;font-weight:700;color:#E3170A;letter-spacing:1px;margin-right:6px}
.m.on{opacity:1}
.reply{position:absolute;left:16px;right:16px;bottom:14px;height:40px;border-radius:10px;border:1px solid rgba(255,255,255,.1);
 font-size:14px;color:rgba(255,255,255,.35);padding:10px 12px}
.pv{position:absolute;left:420px;top:62px;width:PVWpx;height:PVHpx;border-radius:10px;overflow:hidden;background:#0a0a0a}
.pv .lab{position:absolute;left:14px;top:10px;font:800 13px W;letter-spacing:2px;color:#E3170A;z-index:6}
.ph{position:absolute;inset:0;background-size:cover;background-position:center;will-change:transform}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.25),rgba(0,0,0,.05) 35%,rgba(0,0,0,.65) 100%)}
.disc{position:absolute;border-radius:50%;background:#E3170A}
.cut{position:absolute;background-size:contain;background-repeat:no-repeat;background-position:center bottom}
.words{position:absolute;left:20px;right:70px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;
 align-items:center;text-align:center;z-index:5;text-shadow:0 4px 30px rgba(0,0,0,.7)}
.ln{display:flex;flex-wrap:wrap;justify-content:center;line-height:1}
.w{display:inline-block;opacity:0;will-change:transform;margin-left:.13em !important;margin-right:.13em !important}
.w.s{font-weight:300;font-stretch:100%;font-size:54px;color:rgba(255,255,255,.9);margin:6px 0}
.w.b{font-weight:900;font-stretch:110%;font-size:134px;letter-spacing:-3px;margin:-4px 0}
.w.m{font-weight:800;font-stretch:105%;font-size:76px;letter-spacing:-1px}
.w.b.red{background:#E3170A;color:#fff;padding:4px 22px 14px;border-radius:10px;text-shadow:none;margin-top:8px;margin-bottom:8px}
.flash{position:absolute;inset:0;background:#fff;opacity:0;z-index:7;pointer-events:none}
.side{position:absolute;left:420px;top:PVBOTpx;width:PVWpx;height:0}
.tl{position:absolute;left:14px;right:14px;bottom:14px;height:150px;border-radius:12px;background:#1a1515;overflow:hidden}
.tl .raw{position:absolute;left:14px;top:12px;font:800 12px W;letter-spacing:2px;color:rgba(255,255,255,.45)}
.clips{position:absolute;left:14px;right:14px;top:34px;height:44px;display:flex;gap:4px}
.clips div{height:100%;border-radius:6px;background-size:cover;background-position:center;filter:grayscale(1);opacity:.75;flex:none}
.wave{position:absolute;left:14px;right:14px;top:88px;height:46px;display:flex;align-items:center;gap:2px}
.wave i{display:block;flex:1;background:#E3170A;opacity:.7;border-radius:2px}
.head{position:absolute;top:26px;bottom:8px;width:3px;background:#E3170A;box-shadow:0 0 12px #E3170A}
.head:before{content:"";position:absolute;left:-7px;top:-8px;width:17px;height:12px;background:#E3170A;border-radius:3px}
.prog{position:absolute;left:0;top:0;height:8px;background:#E3170A;z-index:60}
.cover .words .w{opacity:1 !important;transform:none !important}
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
  pv.querySelectorAll('.ph,.disc,.cut,.shade').forEach(e => e.remove());
  if (S.look === 'cutout') {
    const d = document.createElement('div'); d.className = 'disc';
    const r = PVW * 0.86; d.style.cssText = `width:${r}px;height:${r}px;left:${(PVW - r) / 2}px;top:${PVH * 0.30}px`;
    const c = document.createElement('div'); c.className = 'cut';
    c.style.cssText = `left:30px;right:30px;top:${PVH * 0.22}px;bottom:30px;background-image:url(${S.src})`;
    pv.prepend(c); pv.prepend(d);
  } else {
    const p = document.createElement('div'); p.className = 'ph'; p.style.backgroundImage = `url(${S.src})`;
    const sh = document.createElement('div'); sh.className = 'shade';
    pv.prepend(sh); pv.prepend(p);
  }
  document.querySelectorAll('.thumbs div').forEach((t, n) => t.classList.toggle('on', n === i));
  const th = $('.thumbs'); th.scrollTop = Math.max(0, (i - 4) * 86);
}
function renderGroup(G) {
  if (!G) { wordsEl.innerHTML = ''; return; }
  const hasBig = G.w.some(w => w.b);
  // parole piccole prima della grande su una riga, la grande da sola, il resto sotto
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
  if (i !== cur) { buildScene(i); cur = i; curG = -2; }
  const local = ms - S.start, v = local - D.lead;
  // foto: zoom lento (Ken Burns), il soggetto scontornato sale e il disco rosso cresce
  const p = local / S.dur;
  const ph = pv.querySelector('.ph');
  if (ph) { const z = 1.04 + 0.12 * p, dx = (i % 2 ? -1 : 1) * 14 * p; ph.style.transform = `scale(${z}) translate(${dx}px,${-8 * p}px)`; }
  const disc = pv.querySelector('.disc'), cut = pv.querySelector('.cut');
  if (disc) disc.style.transform = `scale(${0.6 + 0.4 * back(local / 600)})`;
  if (cut) cut.style.transform = `translateY(${(1 - ease(local / 700)) * 120 - 10 * p}px) scale(${1 + 0.05 * p})`;
  // stacco: lampo bianco e "pugno" di zoom a ogni cambio scena
  flash.style.opacity = i > 0 ? Math.max(0, 0.55 - local / 260).toFixed(3) : 0;
  pv.style.transform = `scale(${1 + 0.05 * Math.max(0, 1 - local / 300)})`;
  // parole
  let g = -1;
  for (let n = 0; n < S.groups.length; n++) if (v >= S.groups[n].s - 60) g = n;
  if (D.cover && i === 0) g = -1;
  if (g !== curG) { renderGroup(S.groups[g]); curG = g; }
  if (g >= 0) {
    const G = S.groups[g];
    wordsEl.querySelectorAll('.w').forEach(el => {
      const w = G.w[+el.dataset.n], q = (v - w.s + 60) / 220;
      el.style.opacity = Math.min(1, Math.max(0, q * 1.6)).toFixed(3);
      const sc = el.classList.contains('b') ? 0.4 + 0.6 * back(q) : 0.85 + 0.15 * ease(q);
      el.style.transform = `translateY(${(1 - ease(q)) * 26}px) scale(${sc})`;
      el.style.filter = q < 1 ? `blur(${(1 - ease(q)) * 8}px)` : '';
    });
  }
  // chat di Claude: i messaggi compaiono man mano
  document.querySelectorAll('.m').forEach(m => m.classList.toggle('on', ms >= +m.dataset.t));
  // timeline e timecode
  const f = ms / D.total;
  $('.head').style.left = (14 + f * (D.tlw - 28)) + 'px';
  $('.prog').style.width = (f * 100).toFixed(2) + '%';
  const s = Math.floor(ms / 1000), fr = Math.floor((ms % 1000) / (1000 / 30));
  $('.tc').textContent = '00:' + String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0') + ':' + String(fr).padStart(2, '0');
  grain.style.transform = `translate(${(ms * 7.3) % 90 - 45}px,${(ms * 3.1) % 70 - 35}px)`;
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
    thumbs = "".join(f'<div style="background-image:url({s["src_thumb"]})"></div>' for s in scenes)
    tlw = 1070 - 28
    clipw = (tlw - 28 - 4 * (len(scenes) - 1))
    clips = "".join(f'<div style="width:{clipw * s["dur"] / (total * 1000):.1f}px;background-image:url({s["src_thumb"]})"></div>'
                    for s in scenes)
    import random
    rnd = random.Random(spec["id"])
    wave = "".join(f'<i style="height:{rnd.uniform(.15, 1) * 100:.0f}%"></i>' for _ in range(150))
    # chat: richiesta di Enrico, poi Claude che racconta il montaggio scena per scena
    msgs = [f'<div class="m u" data-t="0">Fammi un reel: {esc(spec.get("title", ""))}</div>']
    for n, s in enumerate(scenes):
        note = s.get("note") or ""
        msgs.append(f'<div class="m c" data-t="{s["start"] + 200}"><span class="tag">SCENA {n + 1}</span>{esc(note)}</div>')
    msgs = msgs[-7:] if cover else msgs
    rub = esc(spec.get("rubrica", "").upper())
    data = {"scenes": [{k: s[k] for k in ("start", "dur", "groups", "look", "src")} for s in scenes],
            "lead": 350, "total": total * 1000, "tlw": tlw, "cover": cover}
    css = (CSS.replace("FONT1", (render.FONTS / "archivo-latin-wdth-normal.woff2").as_uri())
           .replace("FONT2", (render.FONTS / "archivo-latin-ext-standard-normal.woff2").as_uri())
           .replace("PVBOT", str(62 + PV_H)).replace("PVW", str(PV_W)).replace("PVH", str(PV_H)))
    js = JS.replace("DATA", json.dumps(data, ensure_ascii=False)).replace("PVW", str(PV_W)).replace("PVH", str(PV_H))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div id="f" class="{'cover' if cover else ''}">
 <div class="hdr"><div class="brand">FREES<b>BEE</b><i>{rub}</i></div><div class="ttl">{title}</div></div>
 <div class="stage"><div class="scr">
  <div class="top"><span class="dot"></span><span class="dot"></span><span class="dot"></span>
   <span style="margin-left:12px">freesbee_reel.mp4</span><span class="ed">EDITED</span><span class="tc">00:00:00:00</span></div>
  <div class="thumbs">{thumbs}</div>
  <div class="chat"><div class="who"><span></span>Claude<small>sta montando</small></div>
   <div class="msgs">{''.join(msgs)}</div><div class="reply">Rispondi…</div></div>
  <div class="pv"><div class="lab">ANTEPRIMA</div><div class="words"></div><div class="flash"></div></div>
  <div class="tl"><div class="raw">TIMELINE</div><div class="clips">{clips}</div><div class="wave">{wave}</div><div class="head"></div></div>
 </div></div>
 <div class="vig"></div><div class="grain"></div><div class="prog"></div>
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
                       "src": src, "src_thumb": thumb.as_uri(), "note": sc.get("note", "")})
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
