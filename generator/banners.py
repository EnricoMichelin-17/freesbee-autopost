#!/usr/bin/env python3
"""Copertine dei canali Freesbee.

Uso: python generator/banners.py <cartella_di_uscita>
  -> Freesbee_copertina_facebook.jpg  1640x624  (si vede 820x312 da computer; da telefono il centro 16:9)
  -> Freesbee_banner_youtube.jpg      2560x1440 (zona sicura centrale 1546x423: lì nome e scritte)
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from render import FONTS, K, R, W, load, logo_svg
from visuals import icon_svg

FONT_CSS = f"""
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-wdth-normal.woff2').as_uri()});font-weight:100 900;font-stretch:62% 125%}}
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-ext-standard-normal.woff2').as_uri()});font-weight:100 900;unicode-range:U+0100-024F}}
body{{margin:0}}
.c{{position:relative;background:{R};overflow:hidden;font-family:W;font-weight:900;font-stretch:125%;color:{W}}}
.a{{position:absolute;line-height:0}}
.brand{{position:absolute;left:0;right:0;text-align:center;line-height:1;letter-spacing:-4px}}
.tag{{position:absolute;left:50%;transform:translateX(-50%);background:{K};color:{W};white-space:nowrap;border-radius:22px}}
.sub{{position:absolute;left:0;right:0;text-align:center;white-space:nowrap;color:{K}}}
"""


def scatter(items, bg=R):
    """items: (nome icona, x, y, dimensione, rotazione)"""
    out = []
    for name, x, y, size, rot in items:
        svg = logo_svg(size, bg, "top") if name == "frisbee" else icon_svg(name, size, bg, False)
        out.append(f'<div class="a" style="left:{x}px;top:{y}px;transform:rotate({rot}deg)">{svg}</div>')
    return "".join(out)


def facebook() -> tuple[str, int, int]:
    w, h = 1640, 624
    deco = scatter([
        ("frisbee", 1420, -120, 330, 0), ("frisbee", -90, 470, 220, 0),
        ("bulb", 58, 50, 120, -12), ("coin", 90, 250, 100, 0), ("atom", 160, 430, 100, 0),
        ("heart", 1480, 260, 105, 10), ("globe", 1440, 440, 120, 8),
    ])
    body = f"""
 <div class="brand" style="top:140px;font-size:150px">FREESBEE</div>
 <div class="tag" style="top:330px;font-size:30px;letter-spacing:1px;padding:16px 30px">UNO SPAZIO LIBERO PER SCOPRIRE COSE</div>
 <div class="sub" style="top:432px;font-size:24px;letter-spacing:4px">OGNI GIORNO ALLE 8, 13 E 19</div>"""
    return f'<div class="c" id="c" style="width:{w}px;height:{h}px">{deco}{body}</div>', w, h


def youtube() -> tuple[str, int, int]:
    w, h = 2560, 1440
    # zona sicura: x 507–2053, y 508–931 (1546x423). Fuori solo decorazioni (si vedono in TV).
    deco = scatter([
        ("frisbee", 2150, -160, 620, 0), ("frisbee", -180, 1020, 520, 0),
        ("bulb", 180, 140, 230, -12), ("globe", 2180, 980, 260, 8), ("atom", 620, 1080, 210, 0),
        ("heart", 1780, 1100, 200, 10), ("coin", 260, 620, 190, 0), ("pin", 2240, 560, 190, -8),
        ("brain", 1150, 1090, 210, 0), ("clock", 820, 150, 180, 0), ("satellite", 1560, 130, 230, 12),
        ("drop", 1250, 120, 150, 0), ("book", 380, 900, 170, -6),
    ])
    body = f"""
 <div class="brand" style="top:540px;font-size:220px;letter-spacing:-6px">FREESBEE</div>
 <div class="tag" style="top:790px;font-size:44px;letter-spacing:2px;padding:18px 40px;border-radius:28px">UNO SPAZIO LIBERO PER SCOPRIRE COSE</div>"""
    return f'<div class="c" id="c" style="width:{w}px;height:{h}px">{deco}{body}</div>', w, h


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, fn in (("Freesbee_copertina_facebook.jpg", facebook), ("Freesbee_banner_youtube.jpg", youtube)):
            inner, w, h = fn()
            p = b.new_page(viewport={"width": w, "height": h})
            load(p, f'<!doctype html><html><head><meta charset="utf-8"><style>{FONT_CSS}</style></head><body>{inner}</body></html>')
            p.wait_for_timeout(300)
            p.locator("#c").screenshot(path=str(out / name), type="jpeg", quality=93)
            p.close()
            print(out / name)
        b.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
