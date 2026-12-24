#!/usr/bin/env python3
"""Cerca e scarica foto con licenza libera per i reel in stile cinema.

Uso:
  python generator/foto.py cerca "apollo 8 launch"            # NASA + Library of Congress (+ Wikimedia se risponde)
  python generator/foto.py cerca "venice canal" --fonte loc
  python generator/foto.py prendi <codice> <cartella>/foto/nome.jpg   # codice dalla ricerca (es. nasa:S68-56050)

Ogni risultato riporta fonte, codice, titolo, data e licenza. Usa solo foto in pubblico
dominio o con licenza libera, e scrivi il credito nello spec ("photos") e nella didascalia.
Fonti:
- nasa: images.nasa.gov, pubblico dominio (spazio, Terra vista dall'alto, scienza, aerei, razzi)
- loc:  Library of Congress, solo foto "no known restrictions" (storia, città, mestieri, oggetti d'epoca);
        risponde a singhiozzo: "prendi" verifica i diritti e rifiuta le foto non libere
- wiki: Wikimedia Commons (tutto), spesso blocca le richieste da qui: se risponde 429 usa le altre
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

UA = "FreesbeeBot/1.0 (https://github.com/EnricoMichelin-17/freesbee-autopost)"


def get(url: str, raw: bool = False, tries: int = 4):
    """Scarica con qualche nuovo tentativo: Library of Congress e Wikimedia ogni tanto rispondono 503/429."""
    import time
    err = None
    for n in range(tries):
        try:
            req = urllib.request.Request(url.replace("http://", "https://"), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data if raw else json.loads(data)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (n + 1))
    raise err


def nasa(q: str, n: int = 12) -> list[dict]:
    d = get("https://images-api.nasa.gov/search?media_type=image&q=" + urllib.parse.quote(q))
    out = []
    for it in d["collection"]["items"][:n]:
        m = it["data"][0]
        out.append({"code": "nasa:" + m["nasa_id"], "title": m.get("title", ""), "date": m.get("date_created", "")[:10],
                    "license": "Pubblico dominio (NASA)", "credit": "NASA " + m["nasa_id"]})
    return out


def loc(q: str, n: int = 12) -> list[dict]:
    """La ricerca non dice la licenza: si controlla elemento per elemento in "prendi"."""
    d = get("https://www.loc.gov/photos/?fo=json&at=results&c=30&q=" + urllib.parse.quote(q))
    return [{"code": "loc:" + r["id"], "title": str(r.get("title", ""))[:90], "date": str(r.get("date", "")),
             "license": "da verificare (prendi lo controlla)", "credit": "Library of Congress"}
            for r in d.get("results", []) if r.get("image_url")][:n]


def loc_item(ident: str) -> tuple[str, str]:
    """URL della foto più grande e avviso sui diritti; rifiuta se non è "no known restrictions"."""
    D = get(ident.rstrip("/") + "/?fo=json")
    ra = D.get("item", {}).get("rights_advisory", "") or ""
    rights = ra if isinstance(ra, str) else " ".join(ra)
    if "no known restrictions" not in rights.lower():
        raise SystemExit(f"[no] diritti non liberi o non chiari: «{rights or 'nessuna indicazione'}». Scegli un'altra foto.")
    urls = [u.split("#")[0] for u in D.get("item", {}).get("image_url", []) if ".jpg" in u]
    return urls[-1], rights


def wiki(q: str, n: int = 12) -> list[dict]:
    d = get("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
            f"&gsrlimit={n}&prop=imageinfo&iiprop=url|extmetadata&gsrsearch=" + urllib.parse.quote(q))
    out = []
    for p in d.get("query", {}).get("pages", {}).values():
        ii = p["imageinfo"][0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "?")
        if not any(k in lic.lower() for k in ("public domain", "cc0", "cc by", "pd")) or "nc" in lic.lower():
            continue
        artist = md.get("Artist", {}).get("value", "")
        out.append({"code": "wiki:" + p["title"], "title": p["title"][5:90], "date": "", "license": lic,
                    "credit": f"{artist} / Wikimedia Commons ({lic})"})
    return out


def best_url(code: str) -> str:
    src, ident = code.split(":", 1)
    if src == "nasa":
        hs = [i["href"] for i in get(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(ident)}")["collection"]["items"]]
        jp = [h for h in hs if h.lower().endswith((".jpg", ".jpeg"))]
        for tag in ("~large", "~orig", "~medium"):
            for h in jp:
                if tag in h:
                    return h
        return jp[0]
    if src == "loc":
        url, rights = loc_item(ident)
        print(f"Diritti: {rights}")
        return url
    if src == "wiki":
        d = get("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url"
                "&iiurlwidth=2000&titles=" + urllib.parse.quote(ident))
        return next(iter(d["query"]["pages"].values()))["imageinfo"][0]["thumburl"]
    raise ValueError(f"fonte sconosciuta: {src}")


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "cerca":
        q = argv[1]
        fonti = [argv[argv.index("--fonte") + 1]] if "--fonte" in argv else ["nasa", "loc", "wiki"]
        for f in fonti:
            try:
                res = {"nasa": nasa, "loc": loc, "wiki": wiki}[f](q)
            except Exception as e:  # una fonte che non risponde non blocca le altre
                print(f"[{f}] non disponibile: {e}")
                continue
            for r in res:
                print(f"{r['code']} | {r['title']} | {r['date']} | {r['license']}")
        return 0
    if len(argv) == 3 and argv[0] == "prendi":
        url = best_url(argv[1])
        dest = Path(argv[2])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(get(url, raw=True))
        from PIL import Image
        im = Image.open(dest)
        print(f"Salvata {dest} ({im.width}x{im.height}) da {url}")
        if min(im.size) < 1000:
            print("[attenzione] foto piccola: a tutto schermo si vedrà sgranata, meglio una più grande o \"look\": \"cutout\"")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
