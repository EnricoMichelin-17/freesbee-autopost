#!/usr/bin/env python3
"""Anteprima veloce di un post, senza voce e senza video: per controllare la grafica prima di generare.

Uso:  python generator/anteprima.py spec.json anteprima.jpg

- carosello: tutte le slide affiancate;
- reel: la copertina e un fotogramma di ogni scena come apparirà nel video
  (sottotitoli compresi, con tempi stimati dalla lunghezza del testo letto).
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

import render

CHARS_PER_SEC = 17.0


def estimated_groups(text: str) -> tuple[float, list[dict]]:
    """Gruppi di sottotitoli come in render.speak_timed, ma con tempi stimati."""
    groups, t = [], 0.0
    for sent in [p for p in re.split(r"(?<=[.!?:;])\s+", text.strip()) if p] or [text]:
        dur = len(sent) / CHARS_PER_SEC
        words = sent.split()
        weights = [len(w) + 3 for w in words]
        tot, acc, group = sum(weights), 0.0, []
        for w, wt in zip(words, weights):
            start = (t + dur * acc / tot) * 1000
            acc += wt
            if group and (len(group) >= 3 or sum(len(x["t"]) for x in group) + len(w) > 16):
                groups.append({"s": round(group[0]["s"]), "w": group})
                group = []
            group.append({"t": w, "s": round(start)})
            if re.search(r"[,.!?:;]$", w):
                groups.append({"s": round(group[0]["s"]), "w": group})
                group = []
        if group:
            groups.append({"s": round(group[0]["s"]), "w": group})
        t += dur + .14
    return t, groups


def main(argv: list[str]) -> int:
    spec = json.loads(Path(argv[0]).read_text("utf-8"))
    target = Path(argv[1])
    slides, bgs = spec["slides"], render.backgrounds(spec)
    fig = render.cover_figure(spec)
    tmp = Path(tempfile.mkdtemp())
    shots: list[Path] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if spec["type"] == "carousel":
            page = browser.new_page(viewport={"width": 1080, "height": 1350})
            for i, s in enumerate(slides):
                render.load(page, render.doc(render.slide_html(s, i, len(slides), spec["rubrica"], bgs[i], None,
                                                               1080, 1350, False, "", fig=fig if i == 0 else None)))
                page.wait_for_timeout(250)
                shots.append(tmp / f"{i:02d}.png")
                page.screenshot(path=str(shots[-1]))
        else:
            page = browser.new_page(viewport={"width": 1080, "height": 1920})
            render.load(page, render.doc(render.slide_html(slides[0], 0, len(slides), spec["rubrica"], bgs[0], None,
                                                           1080, 1920, False, "", fig=fig)))
            page.wait_for_timeout(250)
            shots.append(tmp / "cover.png")
            page.screenshot(path=str(shots[-1]))
            lead, durs = .35, []
            for s in slides:
                vdur, groups = estimated_groups(render.voice_text(s))
                durs.append((max(render.read_seconds(s) * .7, lead + vdur + .35), groups, vdur))
            total, offset = sum(d[0] for d in durs), 0.0
            for i, s in enumerate(slides):
                secs, groups, vdur = durs[i]
                inner = render.slide_html(s, i, len(slides), spec["rubrica"], bgs[i], bgs[i - 1] if i else None,
                                          1080, 1920 if i == 0 else render.KIN_H, True, "circle", pace=vdur,
                                          fig=fig if i == 0 else None)
                html_, js = render.kinetic_scene(inner, bgs[i], [] if i == 0 else groups, lead, offset, total)
                offset += secs
                render.load(page, render.doc(html_, anim=True, extra_js=js))
                page.wait_for_timeout(150)
                page.evaluate(f"setT({min(secs * 1000 * .55, 3500):.0f})")
                shots.append(tmp / f"s{i:02d}.png")
                page.screenshot(path=str(shots[-1]))
            print(f"Durata stimata: {total:.0f} s, {len(slides)} scene")
        browser.close()
    thumbs = [Image.open(p).convert("RGB") for p in shots]
    tw = 300
    thumbs = [t.resize((tw, int(tw * t.height / t.width))) for t in thumbs]
    cols = min(6, len(thumbs))
    rows = -(-len(thumbs) // cols)
    th = max(t.height for t in thumbs)
    sheet = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 10) + 10), "#777")
    for n, t in enumerate(thumbs):
        sheet.paste(t, (10 + (n % cols) * (tw + 10), 10 + (n // cols) * (th + 10)))
    sheet.save(target, quality=88)
    for p in shots:
        p.unlink()
    print(f"Anteprima: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
