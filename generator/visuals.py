"""Oggetti illustrati e schemi animati per i post di Freesbee.

- ICONE: disegni piatti (solo rosso/bianco/nero) da aggiungere a qualsiasi slide con "icon": "<nome>".
  Nei reel ogni icona ha il suo movimento (il satellite orbita, il cuore batte, l'orologio gira…).
- SCHEMI (nuovi tipi di slide):
    {"kind": "compare",  "title": "…", "left": {"label": "…", "value": "…", "icon": "…"}, "right": {…}}
    {"kind": "bars",     "title": "…", "unit": "%", "bars": [{"label": "…", "value": 38}, …]}      (2–5 barre)
    {"kind": "steps",    "title": "…", "steps": [{"icon": "…", "text": "…"}, …]}                     (2–4 passi)
    {"kind": "timeline", "title": "…", "events": [{"year": "1881", "text": "…"}, …]}                  (2–5 date)
    {"kind": "ratio",    "title": "…", "value": 3, "of": 10, "label": "italiani su 10 …", "icon": "people"}
- FIGURA SU MISURA (tipo di slide):
    {"kind": "figure", "title": "…", "highlight": "…", "caption": "una riga sotto la figura",
     "viewBox": "0 0 1000 1000", "still": 1500, "svg": "<style>…</style><g>…</g>"}
  "svg" è il contenuto di un <svg> (senza il tag <svg> esterno) disegnato apposta per il post.
  Colori SOLO con i segnaposto {I} tratto, {A} accento, {B} sfondo, {L} ombra chiara, {M} ombra media
  (cambiano con il colore della slide), più colori fissi solo per le figure: {BLU} {AZZURRO} {VERDE}
  {GIALLO} {ARANCIO} {MARRONE} {VIOLA} {ROSA} {GRIGIO} {PELLE} e le versioni chiare {BLU_C}, {VERDE_C}…
  Movimento con @keyframes CSS dentro <style> (o <animate> SMIL):
  nei reel il tempo parte da 0 all'inizio della scena; nei caroselli la figura è fotografata a "still" ms.
  Ogni elemento ha già transform-box:fill-box, quindi transform-origin:center ruota un pezzo sul suo centro.
  Vietati <script>, <foreignObject>, immagini esterne. Area: reel ~960×950 px, carosello ~960×770 px (viewBox con le stesse proporzioni).
Nei reel gli schemi si costruiscono davanti agli occhi (barre che crescono, frecce che si disegnano,
puntini che si accendono); nei caroselli appaiono già completi.
"""
from __future__ import annotations

import html
import re

R, K, W = "#E3170A", "#0B0B0B", "#FFFFFF"


def esc(s) -> str:
    return html.escape(str(s))


# ------------------------------------------------------------------ icone
# Ogni icona: (disegno SVG in un viewBox 200x200, movimento nei reel).
# Segnaposto: {I} = colore del tratto, {A} = colore d'accento, {B} = sfondo.
# Le parti con class="mv" si muovono; class="dr" si disegnano.

S = 'fill="none" stroke="{I}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"'

ICONS: dict[str, tuple[str, str]] = {
    "satellite": (f'''<g class="mv"><rect x="70" y="70" width="60" height="60" rx="8" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <rect x="8" y="76" width="54" height="48" {S}/><rect x="138" y="76" width="54" height="48" {S}/>
 <path d="M35 76v48M165 76v48M8 100h54M138 100h54M100 70V42M80 34a28 28 0 0 1 40 0" {S}/></g>''', "orbit"),
    "phone": (f'''<g class="mv"><rect x="56" y="18" width="88" height="164" rx="18" {S}/>
 <rect x="70" y="40" width="60" height="106" rx="6" fill="{{A}}"/><path d="M92 164h16" {S}/></g>''', "buzz"),
    "clock": (f'''<circle cx="100" cy="100" r="78" {S}/><circle cx="100" cy="100" r="8" fill="{{A}}"/>
 <g class="mv spin-slow"><path d="M100 100V52" {S}/></g><g class="mv spin-fast"><path d="M100 100h40" stroke="{{A}}" stroke-width="10" stroke-linecap="round"/></g>''', "hands"),
    "heart": ('<g class="mv"><path d="M100 168C40 126 22 96 22 70a38 38 0 0 1 78-16a38 38 0 0 1 78 16c0 26-18 56-78 98z" fill="{A}" stroke="{I}" stroke-width="10" stroke-linejoin="round"/></g>', "beat"),
    "coin": (f'''<g class="mv"><circle cx="100" cy="100" r="76" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <path d="M124 70a36 36 0 1 0 0 60M60 92h52M60 110h52" fill="none" stroke="{{B}}" stroke-width="10" stroke-linecap="round"/></g>''', "flip"),
    "bulb": (f'''<path d="M100 26a52 52 0 0 0-30 94c8 6 10 14 10 22h40c0-8 2-16 10-22a52 52 0 0 0-30-94z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M80 162h40M86 180h28" {S}/><g class="mv"><path d="M100 4v10M30 34l8 8M170 34l-8 8M8 96h12M180 96h12" {S}/></g>''', "glow"),
    "globe": (f'''<circle cx="100" cy="100" r="78" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <path d="M22 100h156M34 60h132M34 140h132" fill="none" stroke="{{B}}" stroke-width="7"/>
 <g class="mv"><ellipse cx="100" cy="100" rx="34" ry="78" fill="none" stroke="{{B}}" stroke-width="8"/></g>''', "turn"),
    "wifi": ('''<circle cx="100" cy="160" r="12" fill="{A}"/>
 <path class="mv w1" d="M70 130a42 42 0 0 1 60 0" fill="none" stroke="{I}" stroke-width="12" stroke-linecap="round"/>
 <path class="mv w2" d="M46 104a76 76 0 0 1 108 0" fill="none" stroke="{I}" stroke-width="12" stroke-linecap="round"/>
 <path class="mv w3" d="M22 78a110 110 0 0 1 156 0" fill="none" stroke="{I}" stroke-width="12" stroke-linecap="round"/>''', "waves"),
    "battery": (f'''<rect x="20" y="60" width="148" height="80" rx="14" {S}/><path d="M180 88v24" {S}/>
 <g class="mv"><rect x="36" y="76" width="116" height="48" rx="6" fill="{{A}}"/></g>''', "fill"),
    "house": (f'''<g class="mv"><path d="M28 96L100 32l72 64" {S}/><path d="M48 84v88h104V84" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <rect x="84" y="122" width="32" height="50" fill="{{B}}" stroke="{{I}}" stroke-width="8"/></g>''', "float"),
    "calendar": (f'''<g class="mv"><rect x="24" y="38" width="152" height="140" rx="16" {S}/><rect x="24" y="38" width="152" height="40" rx="16" fill="{{A}}"/>
 <path d="M64 22v32M136 22v32" {S}/><path d="M56 108h16M92 108h16M128 108h16M56 144h16M92 144h16" {S}/></g>''', "pop"),
    "brain": (f'''<g class="mv"><path d="M98 30c-18-14-48-4-50 20-22 4-30 32-16 48-12 20 4 46 28 44 6 20 32 26 38 8z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M102 30c18-14 48-4 50 20 22 4 30 32 16 48 12 20-4 46-28 44-6 20-32 26-38 8z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M100 32v118M70 80c10 0 18 6 18 16M130 80c-10 0-18 6-18 16" fill="none" stroke="{{B}}" stroke-width="7" stroke-linecap="round"/></g>''', "beat"),
    "eye": (f'''<path d="M14 100c40-60 132-60 172 0c-40 60-132 60-172 0z" {S}/>
 <g class="mv"><circle cx="100" cy="100" r="32" fill="{{A}}"/><circle cx="100" cy="100" r="12" fill="{{I}}"/></g>''', "look"),
    "sun": (f'''<circle cx="100" cy="100" r="40" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <g class="mv"><path d="M100 14v20M100 166v20M14 100h20M166 100h20M39 39l14 14M147 147l14 14M161 39l-14 14M53 147l-14 14" {S}/></g>''', "spin"),
    "moon": ('<g class="mv"><path d="M130 24a80 80 0 1 0 50 110A64 64 0 0 1 130 24z" fill="{A}" stroke="{I}" stroke-width="10" stroke-linejoin="round"/></g>', "float"),
    # acqua: mai rossa (sembrerebbe sangue) → goccia bianca con contorno e riflesso
    "drop": ('<g class="mv"><path d="M100 18C70 64 46 94 46 124a54 54 0 0 0 108 0c0-30-24-60-54-106z" fill="{WATER}" stroke="{WEDGE}" stroke-width="10" stroke-linejoin="round"/>'
             '<path d="M76 118a28 28 0 0 0 16 30" fill="none" stroke="{WSHINE}" stroke-width="9" stroke-linecap="round"/></g>', "drip"),
    "fire": ('<g class="mv"><path d="M100 184c-40 0-62-28-62-60 0-34 28-48 34-86 22 14 34 34 32 56 10-6 16-16 18-28 18 16 40 40 40 64 0 30-22 54-62 54z" fill="{A}" stroke="{I}" stroke-width="10" stroke-linejoin="round"/></g>', "flicker"),
    "snow": (f'<g class="mv"><path d="M100 16v168M27 58l146 84M27 142l146-84M84 26l16 16 16-16M84 174l16-16 16 16" {S}/></g>', "spin"),
    "tree": (f'''<g class="mv"><path d="M100 16L36 120h128z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M100 56L44 150h112z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/></g><path d="M100 150v36" {S}/>''', "sway"),
    "plane": ('<g class="mv"><path d="M18 108l40-6 32-62h20l-10 58 50-6 18-24h14l-8 34 8 34h-14l-18-24-50-6 10 58H90l-32-62-40-6z" fill="{A}" stroke="{I}" stroke-width="8" stroke-linejoin="round"/></g>', "fly"),
    "car": (f'''<g class="mv bump"><path d="M18 128v-24l22-6 22-36h76l26 36 18 6v24z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M70 70h28v28H56zM108 70h26l16 28h-42z" fill="{{B}}"/></g>
 <g class="mv spin-fast"><circle cx="58" cy="134" r="18" fill="{{I}}"/><path d="M48 134h20" stroke="{{B}}" stroke-width="5"/></g>
 <g class="mv spin-fast"><circle cx="146" cy="134" r="18" fill="{{I}}"/><path d="M136 134h20" stroke="{{B}}" stroke-width="5"/></g>''', "drive"),
    "cart": (f'''<g class="mv"><path d="M14 36h28l20 92h98l16-66H52" {S}/><path d="M60 62h116l-16 66H62z" fill="{{A}}"/>
 <circle cx="76" cy="160" r="14" fill="{{I}}"/><circle cx="148" cy="160" r="14" fill="{{I}}"/></g>''', "roll"),
    "gift": (f'''<rect x="32" y="92" width="136" height="88" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M100 92v88" stroke="{{B}}" stroke-width="12"/>
 <g class="mv"><rect x="22" y="64" width="156" height="30" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M100 64c-10-30-50-34-44-8 4 10 30 8 44 8 14 0 40 2 44-8 6-26-34-22-44 8z" {S}/></g>''', "lid"),
    "lock": (f'''<g class="mv"><path d="M62 92V64a38 38 0 0 1 76 0v28" {S}/></g>
 <rect x="40" y="90" width="120" height="92" rx="14" fill="{{A}}" stroke="{{I}}" stroke-width="10"/><circle cx="100" cy="134" r="12" fill="{{B}}"/>''', "unlock"),
    "chart-up": (f'''<path d="M24 24v152h152" {S}/>
 <path class="dr" d="M40 150l40-40 30 24 56-66" fill="none" stroke="{{A}}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
 <path d="M136 68h30v30" fill="none" stroke="{{A}}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>''', "draw"),
    "chart-down": (f'''<path d="M24 24v152h152" {S}/>
 <path class="dr" d="M40 50l40 40 30-24 56 66" fill="none" stroke="{{A}}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>
 <path d="M136 132h30v-30" fill="none" stroke="{{A}}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>''', "draw"),
    "doc": (f'''<path d="M44 16h76l36 36v132H44z" fill="{{B}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/><path d="M120 16v36h36" {S}/>
 <path class="dr" d="M66 88h68M66 114h68M66 140h44" fill="none" stroke="{{A}}" stroke-width="10" stroke-linecap="round"/>''', "draw"),
    "bank": (f'''<g class="mv"><path d="M18 74L100 24l82 50z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M40 84v68M76 84v68M124 84v68M160 84v68M18 170h164" {S}/></g>''', "pop"),
    "people": (f'''<g class="mv"><circle cx="72" cy="66" r="28" fill="{{A}}" stroke="{{I}}" stroke-width="10"/><path d="M22 176c0-36 22-58 50-58s50 22 50 58z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/></g>
 <g class="mv late"><circle cx="138" cy="74" r="24" {S}/><path d="M132 122c30 0 50 20 50 54h-40" {S}/></g>''', "pop"),
    "pin": (f'''<g class="mv"><path d="M100 186s-62-62-62-106a62 62 0 0 1 124 0c0 44-62 106-62 106z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <circle cx="100" cy="80" r="22" fill="{{B}}" stroke="{{I}}" stroke-width="8"/></g>''', "drop"),
    "question": (f'''<g class="mv"><circle cx="100" cy="100" r="80" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <path d="M74 78a26 26 0 1 1 38 22c-8 4-12 10-12 20" fill="none" stroke="{{B}}" stroke-width="14" stroke-linecap="round"/><circle cx="100" cy="148" r="9" fill="{{B}}"/></g>''', "wobble"),
    "check": ('''<circle cx="100" cy="100" r="80" fill="{A}" stroke="{I}" stroke-width="10"/>
 <path class="dr" d="M60 102l28 28 54-58" fill="none" stroke="{B}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>''', "draw"),
    "cross": ('''<circle cx="100" cy="100" r="80" fill="{A}" stroke="{I}" stroke-width="10"/>
 <path class="dr" d="M68 68l64 64M132 68l-64 64" fill="none" stroke="{B}" stroke-width="16" stroke-linecap="round"/>''', "draw"),
    "bolt": ('<g class="mv"><path d="M118 12L40 116h52l-12 72 80-108h-54z" fill="{A}" stroke="{I}" stroke-width="10" stroke-linejoin="round"/></g>', "flash"),
    "atom": (f'''<circle cx="100" cy="100" r="16" fill="{{A}}"/>
 <g class="mv spin-slow"><ellipse cx="100" cy="100" rx="84" ry="30" {S}/><ellipse cx="100" cy="100" rx="84" ry="30" transform="rotate(60 100 100)" {S}/>
 <ellipse cx="100" cy="100" rx="84" ry="30" transform="rotate(120 100 100)" {S}/></g>''', "hands"),
    "dna": (f'''<g class="mv"><path d="M60 14c0 50 80 60 80 86s-80 36-80 86M140 14c0 50-80 60-80 86s80 36 80 86" {S}/>
 <path d="M76 44h48M100 100h0M76 156h48M66 72h20M114 128h20" stroke="{{A}}" stroke-width="10" stroke-linecap="round"/></g>''', "sway"),
    "book": (f'''<g class="mv"><path d="M100 50c-22-16-52-20-80-16v130c28-4 58 0 80 16 22-16 52-20 80-16V34c-28-4-58 0-80 16z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M100 50v130" stroke="{{B}}" stroke-width="8"/></g>''', "pop"),
    "pizza": (f'''<g class="mv"><path d="M100 186L22 40c50-26 106-26 156 0z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M30 56c46-22 94-22 140 0" stroke="{{I}}" stroke-width="10" fill="none"/><circle cx="84" cy="88" r="11" fill="{{B}}"/><circle cx="118" cy="110" r="11" fill="{{B}}"/><circle cx="100" cy="146" r="9" fill="{{B}}"/></g>''', "pop"),
    "mountain": (f'''<g class="mv"><circle cx="150" cy="48" r="20" fill="{{A}}"/></g>
 <path d="M10 176L76 64l40 64 22-32 52 80z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M58 94l18 12 16-14" fill="none" stroke="{{B}}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>''', "float"),
    "star": ('<g class="mv"><path d="M100 16l24 52 56 6-42 38 12 56-50-28-50 28 12-56-42-38 56-6z" fill="{A}" stroke="{I}" stroke-width="10" stroke-linejoin="round"/></g>', "twinkle"),
    "moneybag": (f'''<g class="mv"><path d="M76 46h48l-10 20c40 14 64 50 64 80 0 24-20 36-78 36s-78-12-78-36c0-30 24-66 64-80z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M76 46l-8-26h64l-8 26" {S}/><path d="M118 104a24 24 0 1 0 0 40M80 118h36M80 132h36" fill="none" stroke="{{B}}" stroke-width="8" stroke-linecap="round"/></g>''', "beat"),
    "bill": (f'''<path d="M44 16h112v168l-18-12-18 12-18-12-18 12-18-12-22 12z" fill="{{B}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path class="dr" d="M70 56h60M70 82h60M70 108h36" fill="none" stroke="{{I}}" stroke-width="9" stroke-linecap="round"/>
 <g class="mv"><circle cx="128" cy="142" r="22" fill="{{A}}"/></g>''', "draw"),
    "thermo": (f'''<path d="M84 128V36a16 16 0 0 1 32 0v92a34 34 0 1 1-32 0z" {S}/>
 <circle cx="100" cy="156" r="20" fill="{{A}}"/><g class="mv rise"><rect x="93" y="56" width="14" height="96" rx="7" fill="{{A}}"/></g>''', "rise"),
    "search": (f'<g class="mv"><circle cx="84" cy="84" r="56" fill="{{A}}" stroke="{{I}}" stroke-width="12"/><path d="M126 126l52 52" stroke="{{I}}" stroke-width="18" stroke-linecap="round"/></g>', "scan"),
    "chat": (f'''<g class="mv"><path d="M24 40h152v104H88l-40 34v-34H24z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/></g>
 <circle class="mv d1" cx="68" cy="92" r="11" fill="{{B}}"/><circle class="mv d2" cx="100" cy="92" r="11" fill="{{B}}"/><circle class="mv d3" cx="132" cy="92" r="11" fill="{{B}}"/>''', "dots"),
    "chip": (f'''<g class="mv"><rect x="48" y="48" width="104" height="104" rx="12" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <rect x="76" y="76" width="48" height="48" rx="6" fill="{{B}}"/></g>
 <path d="M76 18v30M100 18v30M124 18v30M76 152v30M100 152v30M124 152v30M18 76h30M18 100h30M18 124h30M152 76h30M152 100h30M152 124h30" {S}/>''', "beat"),
    "trophy": (f'''<g class="mv"><path d="M56 24h88v52a44 44 0 0 1-88 0z" fill="{{A}}" stroke="{{I}}" stroke-width="10" stroke-linejoin="round"/>
 <path d="M56 40H26c0 30 14 44 34 46M144 40h30c0 30-14 44-34 46M100 120v34M66 176h68l-8-22H74z" {S}/></g>''', "pop"),
    "train": (f'''<g class="mv bump"><rect x="44" y="20" width="112" height="136" rx="22" fill="{{A}}" stroke="{{I}}" stroke-width="10"/>
 <rect x="62" y="42" width="76" height="46" rx="6" fill="{{B}}"/><circle cx="74" cy="124" r="10" fill="{{B}}"/><circle cx="126" cy="124" r="10" fill="{{B}}"/></g>
 <path d="M66 160l-20 26M134 160l20 26" {S}/>''', "drive"),
    "italy": ('''<g class="mv"><path d="M70 14l40 6 20 18-8 22 16 22 24 18 14 4-4 12-18-4-6 18 10 10-4 16-14 6-4-18-12-12-6-20-18-12-16-24-14-18-10-22 6-20z"
 fill="{A}" stroke="{I}" stroke-width="8" stroke-linejoin="round"/><path d="M40 150l22 6 10 14-20 6-16-10zM150 182l18-6 10 8-14 6z" fill="{A}" stroke="{I}" stroke-width="7" stroke-linejoin="round"/></g>''', "pop"),
}
ALIASES = {"euro": "coin", "soldi": "moneybag", "money": "moneybag", "idea": "bulb", "world": "globe",
           "mondo": "globe", "casa": "house", "cuore": "heart", "orologio": "clock", "telefono": "phone",
           "smartphone": "phone", "internet": "wifi", "documento": "doc", "legge": "doc", "persone": "people",
           "acqua": "drop", "fuoco": "fire", "aereo": "plane", "auto": "car", "regalo": "gift", "spesa": "cart",
           "bolletta": "bill", "ai": "chip", "ia": "chip", "computer": "chip", "storia": "book", "luogo": "pin",
           "cibo": "pizza", "temperatura": "thermo", "freddo": "snow", "caldo": "sun", "energia": "bolt",
           "scienza": "atom", "corpo": "heart", "mente": "brain", "vero": "check", "falso": "cross",
           "quiz": "question", "crescita": "chart-up", "calo": "chart-down", "premio": "trophy", "treno": "train",
           "italia": "italy"}


# Icone con il loro colore vero (deciso da Enrico: nelle animazioni si possono usare altri colori).
# I valori sono in EXTRA più sotto; qui i codici per non dipendere dall'ordine nel file.
ICON_COLORS = {
    "sun": "#FFC81A", "bulb": "#FFC81A", "coin": "#FFC81A", "moneybag": "#FFC81A", "star": "#FFC81A",
    "moon": "#FFE08A", "tree": "#1FA34A", "fire": "#FF7A1A", "globe": "#1E6FD9", "drop": "#5EC8F2",
    "snow": "#5EC8F2", "plane": "#9AA3AD", "battery": "#1FA34A",
}


def icon_svg(name: str, size: int, bg: str, anim: bool, delay: float = 0.0) -> str:
    name = ALIASES.get(name, name)
    if name not in ICONS:
        return ""
    ink, acc = {R: (W, K), K: (W, R), W: (K, R)}[bg]
    acc = ICON_COLORS.get(name, acc)   # colori veri per gli oggetti che li hanno (sole giallo, albero verde…)
    body, motion = ICONS[name]
    body = (body.replace("{I}", ink).replace("{A}", acc).replace("{B}", bg)
            .replace("{WATER}", "#5EC8F2").replace("{WEDGE}", W if bg == K else K).replace("{WSHINE}", K))
    cls = f"ico m-{motion}" if anim else "ico"
    st = f"animation:pop .7s cubic-bezier(.2,1.4,.4,1) {delay:.2f}s both;" if anim else ""
    return (f'<svg class="{cls}" style="{st}--d:{delay:.2f}s" width="{size}" height="{size}" viewBox="0 0 200 200" '
            f'overflow="visible">{body}</svg>')


# ------------------------------------------------------------------ schemi

def _count_attr(value: str, anim: bool) -> str:
    m = re.fullmatch(r"([^\d]*)(\d{1,7})([^\d]*)", str(value))
    if anim and m and not re.fullmatch(r"(1[0-9]|20)\d\d", m.group(2)):
        return f' data-count="{m.group(2)}" data-pre="{esc(m.group(1))}" data-post="{esc(m.group(3))}"'
    return ""


def diagram(s: dict, bg: str, w: int, h: int, top: int, anim: bool, D: float) -> str:
    """HTML della parte "schema" di una slide (sotto il titolo)."""
    fg, ac = {K: (W, R), R: (W, K), W: (K, R)}[bg]
    tall = h > 1500
    big = h > 1400   # anche le scene dei reel (alte 1440 sopra i sottotitoli): testi grandi
    a = (lambda d: f"animation:in .6s cubic-bezier(.2,.8,.2,1) {D + d:.2f}s both;") if anim else (lambda d: "")
    k = s["kind"]
    y0 = top + (330 if tall else 250)
    if k == "compare":
        cols = []
        for n, side in enumerate(("left", "right")):
            c = s.get(side, {})
            card_bg, card_fg = (W, K) if bg != W else (K, W)
            if n == 1:
                card_bg = R if bg != R else K
                card_fg = W
            ic = icon_svg(c.get("icon", ""), 230 if tall else 130, card_bg, anim, D + .5 + n * .6)
            val = esc(c.get("value", ""))
            cols.append(f'''<div class="cmp" style="background:{card_bg};color:{card_fg};{a(.3 + n * .6)}">
 <div class="cmp-i">{ic}</div><div class="cmp-v" style="font-size:{min(120 if tall else 84, 540 // max(1, len(str(c.get("value", "")))))}px"{_count_attr(c.get("value", ""), anim)}>{val}</div>
 <div class="cmp-l" style="{"font-size:46px;" if big else ""}">{esc(c.get("label", ""))}</div></div>''')
        vs = f'<div class="vs" style="background:{fg};color:{bg};{a(.6)}">VS</div>'
        hh = 900 if tall else 600
        return f'<div class="cmpw" style="top:{y0}px;height:{hh}px">{cols[0]}{vs}{cols[1]}</div>'
    if k == "bars":
        bars = s.get("bars", [])[:5]
        mx = max([float(b.get("value", 0)) for b in bars] + [1])
        unit = esc(s.get("unit", ""))
        rows = []
        for n, b in enumerate(bars):
            v = float(b.get("value", 0))
            pct = max(4, v / mx * 100)
            col = ac if n == 0 else fg
            grow = f"animation:grow 1.1s cubic-bezier(.2,.8,.2,1) {D + .4 + n * .3:.2f}s both;" if anim else ""
            vtxt = f"{b.get('value')}{s.get('unit', '')}"
            rows.append(f'''<div class="br" style="{"margin-bottom:80px;" if tall else ""}{a(.2 + n * .3)}"><div class="br-l">{esc(b.get("label", ""))}</div>
 <div class="br-t"><div class="br-f" style="{"height:120px;" if tall else ""}width:{pct:.1f}%;background:{col};{grow}"></div>
 <div class="br-v" style="{"font-size:72px;" if big else ""}"{_count_attr(vtxt, anim)}>{esc(vtxt)}</div></div></div>''')
        return f'<div class="brw" style="top:{y0}px;{"font-size:46px;" if big else ""}">{"".join(rows)}</div>'
    if k == "steps":
        steps = s.get("steps", [])[:4]
        n = len(steps)
        isz = 190 if tall else (150 if n <= 3 else 120)
        gap = (h - y0 - 170) / max(1, n)
        out = []
        for j, st in enumerate(steps):
            y = y0 + j * gap
            d = D + .3 + j * .7
            ic = icon_svg(st.get("icon", ""), isz, bg, anim, d) or f'<div class="stn" style="background:{ac};color:{bg if bg != R else W}">{j + 1}</div>'
            out.append(f'''<div class="st" style="top:{y:.0f}px;{a(j * .7 + .2)}"><div class="st-i" style="width:{isz}px">{ic}</div>
 <div class="st-t" style="{"font-size:50px;" if big else ""}">{esc(st.get("text", ""))}</div></div>''')
            if j < n - 1:
                draw = f"animation:dash .6s ease-out {d + .45:.2f}s both;" if anim else ""
                out.append(f'<svg class="st-a" style="top:{y + isz + 6:.0f}px;left:{76 + isz / 2 - 20:.0f}px;{draw}" width="40" height="{max(10, gap - isz - 12):.0f}" '
                           f'viewBox="0 0 40 100" preserveAspectRatio="none"><path d="M20 0V100" stroke="{ac}" stroke-width="8" stroke-dasharray="14 10"/></svg>')
        return "".join(out)
    if k == "timeline":
        ev = s.get("events", [])[:5]
        n = len(ev)
        gap = (h - y0 - 170) / max(1, n)
        line = f"animation:line {0.5 + 0.6 * n:.1f}s linear {D + .2:.2f}s both;" if anim else ""
        out = [f'<div class="tl" style="top:{y0 + 20}px;height:{gap * (n - 1) + 10:.0f}px;background:{fg};{line}"></div>']
        for j, e in enumerate(ev):
            y = y0 + j * gap
            d = .3 + j * .6
            out.append(f'''<div class="tl-d" style="top:{y + 4:.0f}px;background:{ac};border-color:{fg};{('animation:pop .5s cubic-bezier(.2,1.4,.4,1) ' + f'{D + d:.2f}s both;') if anim else ''}"></div>
 <div class="tl-e" style="top:{y - 14:.0f}px;{a(d)}"><div class="tl-y" style="color:{ac if bg != R else W}">{esc(e.get("year", ""))}</div>
 <div class="tl-t" style="{"font-size:46px;" if big else ""}">{esc(e.get("text", ""))}</div></div>''')
        return "".join(out)
    if k == "ratio":
        of = max(1, min(100, int(s.get("of", 10))))
        val = max(0, min(of, int(s.get("value", 0))))
        cols = 10 if of > 10 else of
        if tall and of == 10:
            cols = 5
        size = int((w - 152) / cols) - 10
        size = min(size, 170 if tall else 120)
        icon = s.get("icon", "people")
        cells = []
        for j in range(of):
            on = j < val
            op = "1" if on else ".25"
            d = D + .3 + j * (1.4 / of)
            pop = f"animation:pop .4s cubic-bezier(.2,1.4,.4,1) {d:.2f}s both;" if anim else ""
            ic = icon_svg(icon, size, bg, False)
            cells.append(f'<div class="rc" style="opacity:{op}"><div style="{pop}">{ic or "<div class=dot></div>"}</div></div>')
        head = f'<div class="rt-n" style="{"font-size:170px;" if tall else ""}color:{ac if bg != R else W};{a(.2)}">{val} <span>su</span> {of}</div>'
        return (f'<div class="rt" style="top:{y0 - 20}px">{head}<div class="rg" style="grid-template-columns:repeat({cols},{size}px)">{"".join(cells)}</div>'
                f'<div class="rt-l" style="{a(1.6)}{"font-size:52px;" if big else ""}">{esc(s.get("label", ""))}</div></div>')
    if k == "figure":
        return figure(s, bg, w, h, y0 - (30 if tall else 40), anim, D)
    raise ValueError(f"schema sconosciuto: {k}")


# ------------------------------------------------------------------ figure

def _mix(a: str, b: str, t: float) -> str:
    """Colore a metà strada (t=0 → a, t=1 → b)."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


# Colori in più, SOLO per le figure animate (la grafica del post resta rosso/bianco/nero):
# servono a far capire le cose (acqua blu, foglie verdi, luce gialla, metallo grigio…).
# Ogni colore ha la versione chiara ({BLU_C}) per ombre e riflessi. Toni pieni e piatti,
# sempre con il contorno {I}, così stanno bene su sfondo rosso, nero e bianco.
EXTRA = {
    "BLU": "#1E6FD9", "AZZURRO": "#5EC8F2", "VERDE": "#1FA34A", "GIALLO": "#FFC81A",
    "ARANCIO": "#FF7A1A", "MARRONE": "#8A5A2B", "VIOLA": "#7B4FD6", "ROSA": "#FF8FB1",
    "GRIGIO": "#9AA3AD", "PELLE": "#F2C9A0",
}
EXTRA.update({f"{k}_C": _mix(v, W, .45) for k, v in list(EXTRA.items())})


def figure_colors(bg: str) -> dict[str, str]:
    """Segnaposto colore per le figure: {I} tratto, {A} accento, {B} sfondo, {L}/{M} ombre (25%/50%),
    più i colori di EXTRA ({BLU}, {VERDE}, … e le versioni chiare {BLU_C}, {VERDE_C}, …)."""
    ink, acc = {R: (W, K), K: (W, R), W: (K, R)}[bg]
    return {"I": ink, "A": acc, "B": bg, "L": _mix(bg, ink, .25), "M": _mix(bg, ink, .5), **EXTRA}


def figure_svg(s: dict, bg: str) -> tuple[str, str]:
    """Restituisce (viewBox, contenuto SVG con i colori al posto dei segnaposto) e controlla che sia valido."""
    import xml.etree.ElementTree as ET
    vb = s.get("viewBox", "0 0 1000 1000")
    body = s.get("svg", "")
    for key, col in figure_colors(bg).items():
        body = body.replace("{" + key + "}", col)
    if "<script" in body.lower() or "<foreignobject" in body.lower():
        raise ValueError(f"figura «{s.get('title', '')}»: niente <script> né <foreignObject>, solo SVG e CSS")
    try:
        ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{body}</svg>')
    except ET.ParseError as e:
        raise ValueError(f"figura «{s.get('title', '')}»: SVG non valido ({e})") from e
    return vb, body


def figure(s: dict, bg: str, w: int, h: int, y0: int, anim: bool, D: float) -> str:
    """Figura disegnata su misura (oggetto vero che si muove), sotto il titolo, con didascalia in basso."""
    tall = h > 1500
    big = h > 1400
    vb, body = figure_svg(s, bg)
    a = (lambda d: f"animation:in .6s cubic-bezier(.2,.8,.2,1) {D + d:.2f}s both;") if anim else (lambda d: "")
    cap = s.get("caption", "")
    bottom = (300 if tall else 190) if cap else (190 if tall else 110)
    hh = h - y0 - bottom
    freeze = ""
    if not anim:  # carosello: fotografa la figura nel momento indicato da "still" (ms)
        ms = float(s.get("still", 1500))
        freeze = (f"<script>document.getAnimations().forEach(a=>{{a.pause();a.currentTime={ms:.0f};}});"
                  f"document.querySelectorAll('svg.fig').forEach(v=>{{v.pauseAnimations();v.setCurrentTime({ms / 1000:.3f});}});</script>")
    capd = (f'<div class="fig-c" style="top:{y0 + hh + 24}px;{"font-size:50px;" if big else ""}{a(.5)}">{esc(cap)}</div>'
            if cap else "")
    return (f'<div class="fig-w" style="top:{y0}px;height:{hh}px;{a(.25)}">'
            f'<svg class="fig" viewBox="{vb}" preserveAspectRatio="xMidYMid meet" overflow="visible">{body}</svg></div>'
            f'{capd}{freeze}')


DIAGRAMS = {"compare", "bars", "steps", "timeline", "ratio", "figure"}

CSS = """
.fig-w{position:absolute;left:60px;right:60px;line-height:0}
.fig-w svg.fig{width:100%;height:100%;display:block;overflow:visible}
.fig-w svg.fig *{transform-box:fill-box}
.fig-c{position:absolute;left:76px;right:76px;text-align:center;font-weight:700;font-stretch:100%;font-size:48px;line-height:1.2}
.ico{display:block;overflow:visible}
.ico .mv,.ico .dr{transform-box:fill-box;transform-origin:center}
.m-orbit .mv{animation:orbit 3s linear infinite}
.m-buzz .mv{animation:buzz 1.6s ease-in-out infinite}
.m-hands .spin-slow{transform-box:view-box;transform-origin:100px 100px;animation:spin 6s linear infinite}
.m-hands .spin-fast{transform-box:view-box;transform-origin:100px 100px;animation:spin 1.5s linear infinite}
.m-beat .mv{animation:beat 1s ease-in-out infinite}
.m-flip .mv{animation:flip 1.8s ease-in-out infinite}
.m-glow .mv{animation:glow 1s ease-in-out infinite alternate}
.m-turn .mv{animation:turn 2.4s linear infinite}
.m-waves .w1{animation:fade 1.5s ease-in-out infinite}
.m-waves .w2{animation:fade 1.5s ease-in-out .25s infinite}
.m-waves .w3{animation:fade 1.5s ease-in-out .5s infinite}
.m-fill .mv{transform-origin:left center;animation:fill 2s ease-in-out infinite alternate}
.m-float .mv{animation:float 2.4s ease-in-out infinite}
.m-pop .mv{animation:bob 1.6s ease-in-out infinite}
.m-pop .mv.late{animation-delay:.4s}
.m-look .mv{animation:look 3s ease-in-out infinite}
.m-spin .mv{animation:spin 8s linear infinite}
.m-drip .mv{animation:drip 1.4s ease-in infinite}
.m-flicker .mv{transform-origin:center bottom;animation:flick .35s ease-in-out infinite alternate}
.m-sway .mv{transform-origin:center bottom;animation:sway 2.4s ease-in-out infinite}
.m-fly .mv{animation:flyx 2.6s ease-in-out infinite}
.m-drive .bump{animation:bump .5s ease-in-out infinite}
.m-drive .spin-fast{animation:spin .8s linear infinite}
.m-roll .mv{animation:roll 2s ease-in-out infinite}
.m-lid .mv{animation:lid 1.8s ease-in-out infinite}
.m-unlock .mv{animation:unlock 2s ease-in-out infinite}
.m-draw .dr{stroke-dasharray:420;animation:draw 1.4s ease-out var(--d) both}
.m-drop .mv{animation:pindrop 1.8s cubic-bezier(.3,0,.3,1) infinite}
.m-wobble .mv{animation:wobble 1.6s ease-in-out infinite}
.m-flash .mv{animation:flash 1.2s steps(2) infinite}
.m-twinkle .mv{animation:twinkle 2s ease-in-out infinite}
.m-rise .mv{transform-origin:center bottom;animation:rise 2.2s ease-in-out infinite alternate}
.m-scan .mv{animation:scan 2.4s ease-in-out infinite}
.m-dots .mv{transform-box:fill-box;transform-origin:center}
.m-dots .d1{animation:dotb 1.2s ease-in-out infinite}
.m-dots .d2{animation:dotb 1.2s ease-in-out .2s infinite}
.m-dots .d3{animation:dotb 1.2s ease-in-out .4s infinite}
@keyframes orbit{from{transform:rotate(0) translateX(14px) rotate(0)}to{transform:rotate(360deg) translateX(14px) rotate(-360deg)}}
@keyframes buzz{0%,60%,100%{transform:rotate(0)}64%{transform:rotate(-7deg)}68%{transform:rotate(7deg)}72%{transform:rotate(-7deg)}76%{transform:rotate(7deg)}80%{transform:rotate(0)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes beat{0%,100%{transform:scale(1)}15%{transform:scale(1.12)}30%{transform:scale(1)}45%{transform:scale(1.08)}}
@keyframes flip{0%,100%{transform:scaleX(1)}50%{transform:scaleX(.08)}}
@keyframes glow{from{opacity:.2}to{opacity:1}}
@keyframes turn{0%{transform:scaleX(1)}50%{transform:scaleX(.1)}100%{transform:scaleX(1)}}
@keyframes fade{0%,100%{opacity:.2}50%{opacity:1}}
@keyframes fill{from{transform:scaleX(.1)}to{transform:scaleX(1)}}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-12px)}}
@keyframes bob{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
@keyframes look{0%,100%{transform:translateX(0)}30%{transform:translateX(-18px)}60%{transform:translateX(18px)}}
@keyframes drip{0%{transform:translateY(-20px) scale(.9);opacity:0}30%{opacity:1}80%{transform:translateY(8px) scale(1)}100%{transform:translateY(8px) scale(1.06,.94)}}
@keyframes flick{from{transform:scale(1,1)}to{transform:scale(.93,1.07)}}
@keyframes sway{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}
@keyframes flyx{0%,100%{transform:translate(-14px,6px) rotate(-3deg)}50%{transform:translate(14px,-8px) rotate(3deg)}}
@keyframes bump{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes roll{0%,100%{transform:translateX(-12px)}50%{transform:translateX(12px)}}
@keyframes lid{0%,60%,100%{transform:translateY(0) rotate(0)}75%{transform:translateY(-26px) rotate(-6deg)}}
@keyframes unlock{0%,40%,100%{transform:translateY(0)}55%,85%{transform:translateY(-22px)}}
@keyframes draw{from{stroke-dashoffset:420}to{stroke-dashoffset:0}}
@keyframes pindrop{0%{transform:translateY(-40px)}40%{transform:translateY(0)}55%{transform:translateY(-10px)}70%,100%{transform:translateY(0)}}
@keyframes wobble{0%,100%{transform:rotate(0)}25%{transform:rotate(-8deg)}75%{transform:rotate(8deg)}}
@keyframes flash{0%{opacity:1}100%{opacity:.35}}
@keyframes twinkle{0%,100%{transform:scale(1) rotate(0)}50%{transform:scale(1.12) rotate(18deg)}}
@keyframes rise{from{transform:scaleY(.25)}to{transform:scaleY(1)}}
@keyframes scan{0%,100%{transform:translate(0,0)}33%{transform:translate(14px,-10px)}66%{transform:translate(-10px,8px)}}
@keyframes dotb{0%,100%{transform:translateY(0)}30%{transform:translateY(-12px)}}
@keyframes grow{from{width:0}}
@keyframes dash{from{clip-path:inset(0 0 100% 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes line{from{transform:scaleY(0)}to{transform:scaleY(1)}}
.icon-slot{position:absolute;line-height:0}
.cmpw{position:absolute;left:76px;right:76px;display:flex;gap:28px;align-items:stretch}
.cmp{flex:1;min-width:0;border-radius:40px;padding:40px 30px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:18px}
.cmp-i{line-height:0}
.cmp-v{font-size:84px;line-height:.95;letter-spacing:-1px}
.cmp-l{font-weight:700;font-stretch:100%;font-size:44px;line-height:1.2}
.vs{position:absolute;left:50%;top:50%;width:110px;height:110px;margin:-55px 0 0 -55px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:40px;z-index:2}
.brw{position:absolute;left:76px;right:76px;font-size:46px}
.br{margin-bottom:44px}
.br-l{font-weight:700;font-stretch:100%;margin-bottom:12px}
.br-t{display:flex;align-items:center;gap:20px}
.br-f{height:74px;border-radius:18px;transform-origin:left}
.br-v{font-size:52px;white-space:nowrap}
.st{position:absolute;left:76px;right:76px;display:flex;align-items:center;gap:40px}
.st-i{line-height:0;flex:none;display:flex;justify-content:center}
.st-t{font-weight:700;font-stretch:100%;font-size:48px;line-height:1.25}
.stn{width:110px;height:110px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:60px;line-height:1}
.st-a{position:absolute}
.tl{position:absolute;left:104px;width:10px;transform-origin:top;border-radius:5px}
.tl-d{position:absolute;left:84px;width:50px;height:50px;border-radius:50%;border:8px solid;box-sizing:border-box}
.tl-e{position:absolute;left:172px;right:76px}
.tl-y{font-size:64px;line-height:1}
.tl-t{font-weight:700;font-stretch:100%;font-size:44px;line-height:1.25;margin-top:8px}
.rt{position:absolute;left:76px;right:76px}
.rt-n{font-size:120px;line-height:1;margin-bottom:36px}
.rt-n span{font-size:60px}
.rg{display:grid;gap:10px}
.rc{line-height:0}
.rc .dot{width:100%;aspect-ratio:1;border-radius:50%;background:currentColor}
.rt-l{font-weight:700;font-stretch:100%;font-size:48px;line-height:1.3;margin-top:40px}
"""
