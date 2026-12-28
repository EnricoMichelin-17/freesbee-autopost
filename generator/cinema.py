#!/usr/bin/env python3
"""Reel in stile "cinema": foto vere nei loro colori, parole giganti a tempo di voce, pannelli
bianchi/neri/rossi e forme fluide come nei caroselli (impaginazioni full/split/blob/cutout scelte
da sole, o "layout" nella scena), parola chiave su riquadro rosso. "tone": "bn" per il bianco e nero.

Uso:  python generator/render.py spec.json --preview anteprima.jpg   (render.py lo chiama da solo)
      python generator/cinema.py spec.json [--out cartella]            (di default queue/<id>/)
Le foto si cercano e si scaricano con generator/foto.py; i percorsi "file" sono relativi
alla cartella dello spec. Dipendenze in più: pip install "rembg[cpu]" kokoro-onnx soundfile.

spec.json:
{
  "id": "...", "rubrica": "Lo sapevi?", "type": "reel", "style": "cinema",
  "publish_after": "...", "caption": "...",
  "title": "La foto che nessuno aveva previsto", "highlight": "nessuno",   # titolo della copertina (sulla prima foto)
  "photos": {"luna": {"file": "foto/luna.jpg", "credit": "NASA", "license": "Pubblico dominio"}},
  "scenes": [
    {"photo": "luna", "look": "full" | "cutout", "focus": [0.5, 0.4],
     "voice": "Tre astronauti partono per la *Luna*.",    # *parola* = parola gigante
     "words": "center" | "low",                             # low = parole in basso, se il soggetto sta al centro
     "transition": "whip" | "whipv" | "zoom" | "redwipe" | "glitch" | "shutter",   # facoltativa: di default cambia da sola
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

def prepare_photo(src: Path, look: str, focus, tmp: Path, name: str, tone: str = "colore") -> str:
    im = Image.open(src).convert("RGB")
    gray = (lambda x: ImageOps.grayscale(x).convert("RGB")) if tone == "bn" else (lambda x: x)
    if look == "cutout":
        from rembg import new_session, remove
        im.thumbnail((1200, 1200))
        g = gray(im)
        g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.15).convert("RGB")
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
    g = gray(im)
    g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.15)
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


# ------------------------------------------------------------------ pannelli e forme (stesso stile dei caroselli)

PANELS = [render.W, render.K, R]


def scene_layout(spec: dict, n: int, sc: dict, look: str):
    """Impaginazione della scena: "full" (foto a tutto schermo), "split" (foto sopra con bordo ondulato o
    diagonale, pannello pieno sotto per le parole), "blob" (foto dentro una macchia fluida su pannello),
    "cutout" (soggetto scontornato su macchia rossa). Pannelli bianchi/neri/rossi alternati senza ripetizioni."""
    import random
    import cinema_carosello as cc
    rnd = random.Random(f"{spec['id']}-{n}")
    order = random.Random(spec["id"])
    seq, last = [], None
    for _ in range(len(spec["scenes"])):
        c = order.choice([p for p in PANELS if p != last])
        seq.append(c)
        last = c
    bg = seq[n]
    ink, acc = cc.INK[bg]
    if look == "cutout":
        lay = "cutout"
    elif n == 0:
        lay = "full"
    else:
        lay = sc.get("layout") or ["split", "full", "blob", "split", "blob", "full"][(n - 1) % 6]
    win, deco = "", []
    if lay == "split":
        clip = cc.wave_edge(1080, 1200, "bottom", rnd, amp=70) if rnd.random() < .65 else "polygon(0 0,100% 0,100% 88%,0 100%)"
        win = f"left:0;top:0;width:1080px;height:1200px;clip-path:{clip}"
        deco.append(cc.blob(rnd.choice([-80, 800]), 980, 340, acc, rnd, 3))
        deco.append(cc.dots(rnd.choice([64, 840]), 1780, 5, 2, 34, 6, acc))
    elif lay == "blob":
        win = f"left:90px;top:250px;width:900px;height:900px;clip-path:path('{cc.blob_d(450, 450, 430, rnd, irr=.12)}')"
        deco.append(cc.blob(20, 180, 1040, acc, rnd, 1, irr=.16))
        deco.append(cc.ring(60, 200, 960, 6, ink, 2))
        deco.append(cc.band(1840, 34, rnd.choice([-4, 4]), acc, 2))
    elif lay == "cutout":
        deco.append(cc.blob(40, 560, 1000, acc, rnd, 1, irr=.14))
        deco.append(cc.dots(64, 1700, 5, 3, 34, 6, ink))
    else:  # full: una fascia diagonale e un anello sopra la foto
        if n > 0:
            deco.append(cc.band(rnd.randint(1500, 1640), 40, rnd.choice([-7, 7]), R, 3))
            deco.append(cc.ring(rnd.choice([700, 80]), 220, 300, 10, render.W, 3))
    return lay, bg, win, "".join(deco)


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
.vig{position:absolute;inset:0;z-index:40;pointer-events:none;opacity:.55;
 background:radial-gradient(85% 65% at 50% 45%,transparent 50%,rgba(0,0,0,.8) 100%)}
.pv{position:absolute;inset:0;overflow:hidden}
.ph{position:absolute;inset:0;background-size:cover;background-position:center;will-change:transform}
.shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.45),rgba(0,0,0,.15) 30%,rgba(0,0,0,.25) 60%,rgba(0,0,0,.75) 100%)}
.disc{position:absolute;border-radius:50%;background:#E3170A}
.cut{position:absolute;background-size:contain;background-repeat:no-repeat;background-position:center bottom}
.words{position:absolute;left:100px;right:130px;top:330px;height:880px;display:flex;flex-direction:column;justify-content:center;
 align-items:center;text-align:center;z-index:30;text-shadow:0 6px 40px rgba(0,0,0,.8)}
.ln{display:flex;flex-wrap:wrap;justify-content:center;line-height:1}
.w{display:inline-block;opacity:0;will-change:transform;margin-left:.12em !important;margin-right:.12em !important}
.w.s{font-weight:300;font-stretch:100%;font-size:84px;color:rgba(255,255,255,.92);margin:8px 0}
.w.b{font-weight:900;font-stretch:110%;font-size:200px;letter-spacing:-6px;margin:-6px 0;white-space:nowrap}
.w .l{display:inline-block;will-change:transform}
.w.m{font-weight:800;font-stretch:105%;font-size:120px;letter-spacing:-2px;margin:4px 0}
.oncut .w.b.red{background:#0a0606}
.w.s,.w.m{text-shadow:0 0 18px rgba(0,0,0,.95),0 4px 40px rgba(0,0,0,.9)}
.w.b.red{background:#E3170A;color:#fff;padding:6px 34px 22px;border-radius:14px;text-shadow:none;margin-top:14px;margin-bottom:14px}
.flash{position:absolute;inset:0;background:#fff;opacity:0;z-index:45;pointer-events:none}
.brand{position:absolute;left:70px;top:110px;z-index:60;font-weight:900;font-stretch:125%;font-size:34px;letter-spacing:3px;
 text-shadow:0 2px 16px rgba(0,0,0,.6)}
.brand b{color:#E3170A}
.brand i{font-style:normal;opacity:.75;font-weight:600;margin-left:14px;letter-spacing:2px}
.prog{position:absolute;left:0;top:0;height:10px;background:#E3170A;z-index:60}
.ttl{position:absolute;left:70px;right:70px;top:420px;z-index:30;text-align:center;font-weight:900;font-stretch:110%;text-transform:uppercase;
 font-size:112px;line-height:.98;letter-spacing:-3px;text-shadow:0 6px 40px rgba(0,0,0,.8);display:none}
.ttl em{font-style:normal;background:#E3170A;padding:0 18px 8px;border-radius:12px;text-shadow:none;
 -webkit-box-decoration-break:clone;box-decoration-break:clone}
.cover .ttl{display:block}
#cam{position:absolute;inset:0}
#layers{position:absolute;inset:0}
.disc.ring{background:none;border:6px solid #E3170A}
.geo{position:absolute;pointer-events:none}
.win{position:absolute;overflow:hidden;z-index:5}
.pv .cut{z-index:5}
.win .ph{inset:0}
.words.pW .w.s,.words.pW .w.m,.words.pW .w.b:not(.red){color:#0B0B0B;text-shadow:none}
.words.pK .w.s,.words.pK .w.m,.words.pR .w.s,.words.pR .w.m{text-shadow:none}
.words.pR .w.b.red,.words.oncut.pR .w.b.red{background:#0B0B0B}
.words.oncut:not(.pR) .w.b.red{background:#E3170A}
.wipe{position:absolute;top:-10%;height:120%;left:0;width:70%;background:#E3170A;z-index:44;pointer-events:none;
 box-shadow:-120px 0 0 #0a0606,-160px 0 0 #E3170A}
.bar{position:absolute;left:0;right:0;height:0;background:#050101;z-index:44}
.bar.t{top:0}.bar.b{bottom:0}
.leak{position:absolute;left:-200px;top:200px;width:1400px;height:1400px;z-index:41;pointer-events:none;opacity:0;mix-blend-mode:screen;
 background:radial-gradient(closest-side,rgba(255,60,20,.85),rgba(227,23,10,.35) 45%,transparent 75%)}
"""

JS = """
const D = DATA;
const $ = s => document.querySelector(s);
const layers = $('#layers'), wordsEl = $('.words'), flash = $('.flash'), grain = $('.grain'),
      cam = $('#cam'), wipe = $('.wipe'), barT = $('.bar.t'), barB = $('.bar.b'), leak = $('.leak');
const TR = ['whip', 'zoom', 'redwipe', 'glitch', 'shutter', 'whipv', 'zoom', 'redwipe'];
const TDUR = 380;
let curG = -2, curScene = -1;
const clamp = p => Math.min(1, Math.max(0, p));
const ease = p => 1 - Math.pow(1 - clamp(p), 3);
const inout = p => { p = clamp(p); return p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; };
const back = p => { p = clamp(p); const c = 2.4; p -= 1; return 1 + (c + 1) * p * p * p + c * p * p; };
const rnd = n => { const x = Math.sin(n * 12.9898) * 43758.5453; return x - Math.floor(x); };
// ogni scena ha il suo livello, così nelle transizioni si vedono la vecchia e la nuova insieme
const els = D.scenes.map((S, i) => {
  const el = document.createElement('div'); el.className = 'pv'; el.style.visibility = 'hidden';
  if (S.lay === 'cutout') {
    el.style.background = S.bg;
    el.innerHTML = S.deco + `<div class="cut" style="left:60px;right:60px;top:520px;bottom:300px;background-image:url(${S.src})"></div>`;
  } else if (S.lay === 'split' || S.lay === 'blob') {
    el.style.background = S.bg;
    el.innerHTML = S.deco + `<div class="win" style="${S.win}"><div class="ph" style="background-image:url(${S.src})"></div></div>`;
  } else {
    el.innerHTML = `<div class="ph" style="background-image:url(${S.src})"></div><div class="shade"></div>` + S.deco;
  }
  layers.appendChild(el);
  // tagli interni: un salto di inquadratura ogni ~1,7 s, agganciato all'inizio di un gruppo di parole
  const cuts = [0]; let last = 0;
  S.groups.forEach(g => { const t = g.s + D.lead; if (t - last > 1600 && S.dur - t > 900) { cuts.push(t); last = t; } });
  S.cuts = cuts;
  return el;
});
// inquadrature dei tagli: zoom e punto diversi a ogni salto
const FR = [[1.06, 0, 0], [1.32, -60, 40], [1.18, 70, -30], [1.42, 30, 90], [1.12, -40, -60]];
function sceneStyle(i, local) {
  const S = D.scenes[i], el = els[i], p = local / S.dur;
  let k = 0; for (let n = 0; n < S.cuts.length; n++) if (local >= S.cuts[n]) k = n;
  const sinceCut = local - S.cuts[k];
  const ph = el.querySelector('.ph');
  if (ph) {
    const [z, x, y] = FR[(k + i) % FR.length];
    const drift = sinceCut / 1000;
    const punch = k > 0 ? 0.06 * Math.max(0, 1 - sinceCut / 220) : 0;   // piccolo colpo di zoom al taglio
    ph.style.transform = `scale(${z + 0.03 * drift + punch}) translate(${x + (i % 2 ? -1 : 1) * 10 * drift}px,${y - 6 * drift}px)`;
  }
  const discs = el.querySelectorAll('.disc'), cut = el.querySelector('.cut');
  if (discs.length) {
    discs[0].style.transform = `scale(${0.5 + 0.5 * back(local / 650) + 0.04 * p + (k > 0 ? 0.05 * Math.max(0, 1 - sinceCut / 250) : 0)})`;
    discs[1].style.transform = `scale(${0.6 + 0.5 * ease((local - 150) / 900)})`;
    discs[1].style.opacity = (0.6 * (1 - ease((local - 150) / 900))).toFixed(3);
  }
  if (cut) {
    const zk = [1, 1.14, 1.06][k % 3];
    cut.style.transform = `translateY(${(1 - ease(local / 700)) * 260 - 24 * p}px) scale(${zk + 0.05 * p}) rotate(${(1 - ease(local / 700)) * -4}deg)`;
  }
}
function fitWords() {
  const W = wordsEl.clientWidth, H = wordsEl.clientHeight;
  wordsEl.querySelectorAll('.ln').forEach(ln => {
    if (ln.scrollWidth > W) {
      const f = W / ln.scrollWidth * 0.98;
      ln.querySelectorAll('.w').forEach(w => { w.style.fontSize = (parseFloat(getComputedStyle(w).fontSize) * f) + 'px'; });
    }
  });
  if (wordsEl.scrollHeight > H) {
    const f = H / wordsEl.scrollHeight * 0.98;
    wordsEl.querySelectorAll('.w').forEach(w => { w.style.fontSize = (parseFloat(getComputedStyle(w).fontSize) * f) + 'px'; });
  }
}
function renderGroup(G, i) {
  if (!G) { wordsEl.innerHTML = ''; return; }
  const hasBig = G.w.some(w => w.b);
  let html = '', line = [];
  const flush = () => { if (line.length) { html += '<div class="ln">' + line.join('') + '</div>'; line = []; } };
  G.w.forEach((w, n) => {
    const t = w.t.replace(/[<>&*]/g, '');
    const cls = hasBig ? (w.b ? 'b' + (w.red ? ' red' : '') : 's') : 'm';
    const inner = w.b ? [...t].map((c, j) => `<span class="l" data-j="${j}">${c}</span>`).join('') : t;
    const span = `<span class="w ${cls}" data-n="${n}">${inner}</span>`;
    if (w.b) { flush(); line.push(span); flush(); } else line.push(span);
  });
  flush();
  wordsEl.innerHTML = html;
  fitWords();
}
window.setT = (ms) => {
  let i = 0;
  for (let n = 0; n < D.scenes.length; n++) if (ms >= D.scenes[n].start) i = n;
  const S = D.scenes[i], local = ms - S.start, v = local - D.lead;
  if (i !== curScene) {
    curScene = i; curG = -2;
    const pos = (S.lay === 'split' || S.lay === 'blob') ? ['1230px', '560px'] : S.pos === 'low' ? ['980px', '560px'] : S.look === 'cutout' ? ['200px', '430px'] : ['', ''];
    wordsEl.style.top = pos[0]; wordsEl.style.height = pos[1];
    wordsEl.classList.toggle('oncut', S.look === 'cutout');
    const pan = S.lay === 'full' ? '' : ({'#FFFFFF': 'pW', '#0B0B0B': 'pK', '#E3170A': 'pR'}[S.bg] || '');
    wordsEl.classList.remove('pW', 'pK', 'pR'); if (pan) wordsEl.classList.add(pan);
    $('.vig').style.opacity = S.lay === 'full' ? '' : '0';
    const onW = S.lay !== 'full' && S.bg === '#FFFFFF';
    $('.brand').style.color = onW ? '#0B0B0B' : ''; $('.brand').style.textShadow = onW ? 'none' : '';
  }
  // --- livelli e transizione
  const tr = D.cover || i === 0 ? 'none' : (S.tr || TR[(i - 1) % TR.length]);
  const tp = local / TDUR, inTr = tr !== 'none' && tp < 1;
  els.forEach((el, n) => {
    el.style.visibility = (n === i || (inTr && n === i - 1)) ? 'visible' : 'hidden';
    el.style.transform = ''; el.style.filter = ''; el.style.clipPath = ''; el.style.opacity = ''; el.style.zIndex = n === i ? 2 : 1;
  });
  sceneStyle(i, local);
  if (inTr) sceneStyle(i - 1, ms - D.scenes[i - 1].start);
  const cur = els[i], prev = els[i - 1], e = inout(tp);
  wipe.style.transform = 'translateX(-200%)'; barT.style.height = barB.style.height = '0px';
  let fl = 0;
  if (inTr) {
    const blur = Math.sin(Math.PI * clamp(tp)) * 34;
    if (tr === 'whip' || tr === 'whipv') {
      const ax = tr === 'whip' ? 'X' : 'Y', L = tr === 'whip' ? 1080 : 1920;
      prev.style.transform = `translate${ax}(${-e * L}px)`; cur.style.transform = `translate${ax}(${(1 - e) * L}px)`;
      prev.style.filter = cur.style.filter = `blur(${blur}px)`;
    } else if (tr === 'zoom') {
      prev.style.transform = `scale(${1 + 2.2 * e})`; prev.style.opacity = 1 - e; prev.style.filter = `blur(${blur}px)`;
      cur.style.transform = `scale(${0.6 + 0.4 * e})`; cur.style.filter = `blur(${blur * .6}px)`;
      prev.style.zIndex = 3;
    } else if (tr === 'redwipe') {
      wipe.style.transform = `translateX(${-150 + 300 * e}%) skewX(-18deg)`;
      cur.style.clipPath = `inset(0 ${100 - clamp(e * 1.6 - .3) * 100}% 0 0)`;
    } else if (tr === 'glitch') {
      const j = Math.floor(local / 40);
      const dx = (rnd(j) - .5) * 120, show = rnd(j + 7) > .45 ? cur : prev;
      prev.style.visibility = show === prev ? 'visible' : 'hidden';
      show.style.transform = `translateX(${dx}px)`;
      show.style.filter = `drop-shadow(${18 * (1 - tp)}px 0 0 rgba(227,23,10,.9)) drop-shadow(${-18 * (1 - tp)}px 0 0 rgba(0,220,255,.55))`;
      const a = rnd(j + 3) * 80, b = a + 6 + rnd(j + 5) * 18;
      show.style.clipPath = rnd(j + 11) > .5 ? 'none' : `polygon(0 0,100% 0,100% ${a}%,0 ${a}%,0 ${b}%,100% ${b}%,100% 100%,0 100%)`;
    } else if (tr === 'shutter') {
      const h = (tp < .5 ? inout(tp * 2) : 1 - inout((tp - .5) * 2)) * 960;
      barT.style.height = barB.style.height = h + 'px';
      if (tp < .5) prev.style.zIndex = 3;
    }
    fl = tr === 'zoom' ? 0.35 * Math.sin(Math.PI * clamp(tp)) : 0;
  }
  flash.style.opacity = fl.toFixed(3);
  // luce rossa che passa a ogni cambio scena
  const lp = i > 0 ? local / 900 : 1;
  leak.style.opacity = (lp < 1 ? 0.55 * Math.sin(Math.PI * lp) : 0).toFixed(3);
  leak.style.transform = `translateX(${-300 + 600 * clamp(lp)}px)`;
  // --- parole
  let g = -1;
  for (let n = 0; n < S.groups.length; n++) if (v >= S.groups[n].s - 60) g = n;
  if (D.cover) g = -1;
  if (g !== curG) { renderGroup(S.groups[g], i); curG = g; }
  let shake = 0;
  if (g >= 0) {
    const G = S.groups[g];
    wordsEl.querySelectorAll('.w').forEach(el => {
      const w = G.w[+el.dataset.n], q = (v - w.s + 60) / 220;
      const big = el.classList.contains('b');
      if (big) {
        el.style.opacity = q > 0 ? 1 : 0;
        el.style.transform = `scale(${0.75 + 0.25 * back(q * .8)})`;
        el.querySelectorAll('.l').forEach(l => {
          const lq = (v - w.s + 60 - 28 * +l.dataset.j) / 200;
          l.style.opacity = clamp(lq * 2).toFixed(3);
          l.style.transform = `translateY(${(1 - back(lq)) * 90}px) scale(${0.5 + 0.5 * back(lq)})`;
        });
        if (q > 0 && q < 1.3) shake = Math.max(shake, 1 - q / 1.3);
      } else {
        el.style.opacity = clamp(q * 1.6).toFixed(3);
        el.style.transform = `translateY(${(1 - ease(q)) * 50}px) scale(${0.85 + 0.15 * ease(q)})`;
        el.style.filter = q < 1 ? `blur(${(1 - ease(q)) * 12}px)` : '';
      }
    });
    // alla fine del gruppo le parole escono veloci verso l'alto
    const next = S.groups[g + 1], end = next ? next.s - 60 : S.dur - D.lead - 120;
    const out = clamp((v - (end - 120)) / 120);
    wordsEl.style.transform = out > 0 ? `translateY(${-60 * out}px)` : '';
    wordsEl.style.opacity = (1 - out).toFixed(3);
  } else { wordsEl.style.transform = ''; wordsEl.style.opacity = 1; }
  // camera a mano + scossa quando arriva la parola grande
  const hx = Math.sin(ms / 530) * 4 + Math.sin(ms / 1370) * 3, hy = Math.cos(ms / 610) * 4;
  const sx = shake * (rnd(Math.floor(ms / 33)) - .5) * 26, sy = shake * (rnd(Math.floor(ms / 33) + 9) - .5) * 26;
  cam.style.transform = `translate(${hx + sx}px,${hy + sy}px) scale(1.02)`;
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
    data = {"scenes": [{k: s.get(k) for k in ("start", "dur", "groups", "look", "src", "pos", "tr", "lay", "bg", "win", "deco")} for s in scenes],
            "lead": 350, "total": total * 1000, "cover": cover}
    css = (CSS.replace("FONT1", (render.FONTS / "archivo-latin-wdth-normal.woff2").as_uri())
           .replace("FONT2", (render.FONTS / "archivo-latin-ext-standard-normal.woff2").as_uri()))
    js = JS.replace("DATA", json.dumps(data, ensure_ascii=False))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div id="f" class="{'cover' if cover else ''}">
 <div class="bg"></div><div id="cam"><div id="layers"></div>
 <div class="words"></div><div class="ttl" style="{'top:1130px' if scenes[0].get('pos') == 'low' else ''}">{title}</div><div class="flash"></div></div><div class="wipe"></div><div class="bar t"></div><div class="bar b"></div><div class="leak"></div>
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
        src = prepare_photo(src_path, look, sc.get("focus"), tmp, f"p{n}", sc.get("tone", spec.get("tone", "colore")))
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
        lay, bg, win, deco = scene_layout(spec, n, sc, look)
        scenes.append({"start": round(t * 1000), "dur": round(dur * 1000), "groups": groups, "look": look,
                       "src": src, "src_thumb": thumb.as_uri(), "pos": sc.get("words", "center"), "tr": sc.get("transition"),
                       "lay": lay, "bg": bg, "win": win, "deco": deco})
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
