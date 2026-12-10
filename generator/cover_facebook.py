#!/usr/bin/env python3
"""Immagine di copertina della pagina Facebook Freesbee (1640x624, 2x di 820x312).
Uso: python generator/cover_facebook.py out.jpg"""
import sys
from playwright.sync_api import sync_playwright
from render import FONTS, R, K, W, logo_svg, load

CSS = f"""
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-wdth-normal.woff2').as_uri()});font-weight:100 900;font-stretch:62% 125%}}
@font-face{{font-family:W;src:url({(FONTS / 'archivo-latin-ext-standard-normal.woff2').as_uri()});font-weight:100 900;unicode-range:U+0100-024F}}
body{{margin:0}}
.c{{position:relative;width:1640px;height:624px;background:{R};overflow:hidden;font-family:W;font-weight:900;font-stretch:125%;color:{W}}}
.f{{position:absolute}}
.brand{{position:absolute;left:0;right:0;top:150px;text-align:center;font-size:150px;letter-spacing:-4px;line-height:1}}
.tag{{position:absolute;left:50%;top:340px;transform:translateX(-50%);background:{K};color:{W};
  font-size:29px;letter-spacing:1px;padding:14px 28px;border-radius:18px;white-space:nowrap}}
.tag b{{color:{R}}}
.rub{{position:absolute;left:0;right:0;top:438px;text-align:center;font-size:21px;letter-spacing:2px;white-space:nowrap}}
.rub span{{display:inline-block;margin:0 14px}}
.rub i{{font-style:normal;color:{K}}}
"""


def html() -> str:
    top_big = logo_svg(430, R, "top")
    top_mid = logo_svg(250, R, "top")
    top_sm = logo_svg(130, R, "top")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="c" id="c">
 <div class="f" style="right:-230px;top:-200px">{top_big}</div>
 <div class="f" style="left:-110px;bottom:-120px">{top_mid}</div>
 <div class="f" style="left:60px;top:60px">{top_sm}</div>
 <div class="brand">FREESBEE</div>
 <div class="tag">CURIOSITÀ · NOTIZIE · SOLDI <b>—</b> SPIEGATI FACILE</div>
 <div class="rub"><span><i>08:00</i> LO SAPEVI?</span><span><i>13:00</i> SPIEGATO FACILE</span><span><i>19:00</i> SOLDI IN TASCA</span></div>
</div></body></html>"""


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "copertina_facebook.jpg"
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        p = b.new_page(viewport={"width": 1640, "height": 624})
        load(p, html())
        p.wait_for_timeout(300)
        p.locator("#c").screenshot(path=out, type="jpeg", quality=95)
        b.close()
    print(out)
