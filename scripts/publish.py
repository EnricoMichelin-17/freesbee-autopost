#!/usr/bin/env python3
"""Pubblica su Instagram il prossimo post pronto nella cartella queue/.

Ogni post è una cartella in queue/ con dentro:
  post.json   -> {"type": "carousel" | "reel" | "image",
                  "caption": "...",
                  "media": ["01.jpg", "02.jpg", ...],   # per i reel: ["video.mp4"]
                  "cover": "cover.jpg",                  # facoltativo, solo reel
                  "publish_after": "2026-12-10T08:00:00+01:00"}
  i file elencati in "media"

Dopo la pubblicazione la cartella viene spostata in published/ (o in failed/
dopo MAX_ATTEMPTS tentativi falliti). Uso: python scripts/publish.py [--dry-run]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
QUEUE, PUBLISHED, FAILED = ROOT / "queue", ROOT / "published", ROOT / "failed"
MAX_ATTEMPTS = 3
MAX_CAROUSEL = 10

API_VERSION = os.environ.get("IG_API_VERSION", "v27.0")
GRAPH = os.environ.get("IG_GRAPH_URL", f"https://graph.facebook.com/{API_VERSION}")


class PublishError(Exception):
    pass


# ---------------------------------------------------------------- coda

def load_post(folder: Path) -> dict:
    post = json.loads((folder / "post.json").read_text(encoding="utf-8"))
    kind = post.get("type")
    media = post.get("media") or []
    if kind not in {"carousel", "reel", "image"}:
        raise PublishError(f"tipo non valido: {kind!r}")
    if not media:
        raise PublishError("nessun file in 'media'")
    if kind == "carousel" and not 2 <= len(media) <= MAX_CAROUSEL:
        raise PublishError(f"un carosello vuole da 2 a {MAX_CAROUSEL} immagini")
    if kind in {"reel", "image"} and len(media) != 1:
        raise PublishError(f"un post '{kind}' vuole un solo file")
    for name in media + ([post["cover"]] if post.get("cover") else []):
        if not (folder / name).is_file():
            raise PublishError(f"file mancante: {name}")
    if len(post.get("caption", "")) > 2200:
        raise PublishError("didascalia oltre 2200 caratteri")
    return post


def due_time(post: dict) -> dt.datetime:
    raw = post.get("publish_after")
    if not raw:
        return dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    t = dt.datetime.fromisoformat(raw)
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def next_due(now: dt.datetime) -> Path | None:
    """La cartella più vecchia (in ordine di nome) con publish_after già passato."""
    if not QUEUE.is_dir():
        return None
    for folder in sorted(p for p in QUEUE.iterdir() if p.is_dir()):
        try:
            if due_time(json.loads((folder / "post.json").read_text("utf-8"))) <= now:
                return folder
        except (OSError, ValueError) as exc:  # post.json rotto: lo gestisce publish
            print(f"[avviso] {folder.name}: {exc}")
            return folder
    return None


# ---------------------------------------------------------------- API

def api(method: str, path: str, token: str, **params) -> dict:
    params["access_token"] = token
    r = requests.request(method, f"{GRAPH}/{path}", params=params, timeout=60)
    data = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in data:
        msg = data.get("error", {}).get("message", r.text[:300])
        raise PublishError(f"{method} {path}: {r.status_code} {msg}")
    return data


def create_container(ig_id: str, token: str, ai_label: bool, **params) -> str:
    if ai_label:
        params["is_ai_generated"] = "true"
    try:
        return api("POST", f"{ig_id}/media", token, **params)["id"]
    except PublishError as exc:
        # Se la versione dell'API non accetta l'etichetta IA, riprova senza.
        if ai_label and "is_ai_generated" in str(exc):
            params.pop("is_ai_generated")
            print("[avviso] etichetta IA non accettata, pubblico senza")
            return api("POST", f"{ig_id}/media", token, **params)["id"]
        raise


def wait_ready(container_id: str, token: str, timeout_s: int = 600) -> None:
    deadline = time.time() + timeout_s
    while True:
        status = api("GET", container_id, token, fields="status_code,status").get("status_code")
        if status in {"FINISHED", "PUBLISHED"}:
            return
        if status in {"ERROR", "EXPIRED"}:
            raise PublishError(f"container {container_id}: {status}")
        if time.time() > deadline:
            raise PublishError(f"container {container_id}: ancora {status} dopo {timeout_s}s")
        time.sleep(10)


def find_music(ig_id: str, token: str, query: str) -> str | None:
    """Cerca un brano nella libreria musicale di Instagram (Audio API). None se non disponibile."""
    for audio_type in ("MUSIC", "music"):
        try:
            data = api("GET", "ig_audio", token, audio_type=audio_type, user_id=ig_id,
                       search_query=query).get("data", [])
        except PublishError as exc:
            print(f"[avviso] ricerca musica ({audio_type}): {exc}")
            continue
        if data:
            return str(data[0].get("id") or data[0].get("audio_id"))
    return None


def _norm(text: str) -> str:
    return " ".join((text or "").split())[:150]


def find_published(ig_id: str, token: str, caption: str) -> dict | None:
    """Cerca tra gli ultimi post dell'account uno con la stessa didascalia.
    Serve a non ripubblicare un post che Instagram ha già messo online.
    Solleva PublishError se non riesce a controllare."""
    data = api("GET", f"{ig_id}/media", token, fields="id,caption,permalink,timestamp",
               limit="20").get("data", [])
    key = _norm(caption)
    for m in data:
        if key and _norm(m.get("caption", "")) == key:
            return {"media_id": m["id"], "permalink": m.get("permalink")}
    return None


def publish(folder: Path, post: dict, base_url: str, ig_id: str, token: str,
            ai_label: bool) -> dict:
    url = lambda name: f"{base_url}/queue/{folder.name}/{name}"  # noqa: E731
    caption = post.get("caption", "")
    kind, media = post["type"], post["media"]

    if kind == "image":
        cid = create_container(ig_id, token, ai_label, image_url=url(media[0]), caption=caption)
    elif kind == "reel":
        extra = {"cover_url": url(post["cover"])} if post.get("cover") else {}
        music = find_music(ig_id, token, post["music"]) if post.get("music") else None
        if music:
            extra["audio_configuration"] = json.dumps(
                {"audio_id": music, "audio_volume": 22, "video_volume": 100})
            print(f"Musica Instagram: {music}")
        try:
            cid = create_container(ig_id, token, ai_label, media_type="REELS",
                                   video_url=url(media[0]), caption=caption,
                                   share_to_feed="true", **extra)
        except PublishError as exc:
            if "audio_configuration" not in extra:
                raise
            print(f"[avviso] musica rifiutata, pubblico senza: {exc}")
            extra.pop("audio_configuration")
            cid = create_container(ig_id, token, ai_label, media_type="REELS",
                                   video_url=url(media[0]), caption=caption,
                                   share_to_feed="true", **extra)
    else:
        children = []
        for name in media:
            child = api("POST", f"{ig_id}/media", token, image_url=url(name),
                        is_carousel_item="true")["id"]
            children.append(child)
        for child in children:
            wait_ready(child, token, timeout_s=120)
        cid = create_container(ig_id, token, ai_label, media_type="CAROUSEL",
                               children=",".join(children), caption=caption)

    wait_ready(cid, token)
    try:
        media_id = api("POST", f"{ig_id}/media_publish", token, creation_id=cid)["id"]
    except (PublishError, requests.RequestException) as exc:
        # Instagram a volte pubblica davvero e risponde lo stesso con un errore
        # (es. "Application request limit reached"): prima di dire che è fallito, controlla.
        print(f"[avviso] media_publish ha risposto con un errore, controllo se il post è uscito: {exc}")
        time.sleep(30)
        try:
            found = find_published(ig_id, token, caption)
        except (PublishError, requests.RequestException):
            found = None
        if found:
            print("Il post era uscito davvero: nessun nuovo tentativo.")
            return found
        raise
    try:
        permalink = api("GET", media_id, token, fields="permalink").get("permalink")
    except PublishError:
        permalink = None
    return {"media_id": media_id, "permalink": permalink}


# ---------------------------------------------------------------- Facebook

def publish_facebook(folder_name: str, post: dict, base_url: str, token: str) -> dict:
    """Pubblica lo stesso post sulla pagina Facebook collegata (serve pages_manage_posts)."""
    url = lambda name: f"{base_url}/published/{folder_name}/{name}"  # noqa: E731
    me = api("GET", "me", token, fields="id,name")
    # Controllo sull'ID della pagina Freesbee (non sul nome, così si può rinominare)
    expected = os.environ.get("FB_PAGE_ID", "1405795612628196")
    if str(me.get("id")) != expected:
        raise PublishError(f"il token è della pagina '{me.get('name')}', non di Freesbee: nessun post Facebook")
    page_id = me["id"]
    caption = post.get("caption", "")
    if post["type"] == "reel":
        start = api("POST", f"{page_id}/video_reels", token, upload_phase="start")
        r = requests.post(f"https://rupload.facebook.com/video-upload/{API_VERSION}/{start['video_id']}",
                          headers={"Authorization": f"OAuth {token}", "file_url": url(post["media"][0])},
                          timeout=300)
        if r.status_code >= 400:
            raise PublishError(f"upload reel Facebook: {r.status_code} {r.text[:200]}")
        api("POST", f"{page_id}/video_reels", token, upload_phase="finish", video_id=start["video_id"],
            video_state="PUBLISHED", description=caption)
        cover = PUBLISHED / folder_name / post.get("cover", "")
        if post.get("cover") and cover.is_file():  # copertina del reel anche su Facebook
            try:
                with cover.open("rb") as fh:
                    t = requests.post(f"{GRAPH}/{start['video_id']}/thumbnails",
                                      data={"access_token": token, "is_preferred": "true"},
                                      files={"source": ("cover.jpg", fh, "image/jpeg")}, timeout=120)
                if t.status_code >= 400:
                    print(f"[avviso] copertina reel Facebook: {t.status_code} {t.text[:200]}")
            except requests.RequestException as exc:
                print(f"[avviso] copertina reel Facebook: {exc}")
        return {"facebook_id": start["video_id"]}
    photos = [api("POST", f"{page_id}/photos", token, url=url(m), published="false")["id"]
              for m in post["media"]]
    params = {f"attached_media[{n}]": json.dumps({"media_fbid": pid}) for n, pid in enumerate(photos)}
    res = api("POST", f"{page_id}/feed", token, message=caption, **params)
    return {"facebook_id": res["id"]}


# ---------------------------------------------------------------- main

def record(folder: Path, name: str, data: dict) -> None:
    (folder / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")


def move(folder: Path, dest: Path) -> Path:
    dest.mkdir(exist_ok=True)
    target = dest / folder.name
    if target.exists():
        shutil.rmtree(target)
    shutil.move(str(folder), str(target))
    return target


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    now = dt.datetime.now(dt.timezone.utc)
    folder = next_due(now)
    if folder is None:
        print("Nessun post da pubblicare adesso.")
        return 0
    print(f"Prossimo post: {folder.name}")

    try:
        post = load_post(folder)
    except (PublishError, OSError, ValueError) as exc:
        print(f"[errore] post non valido: {exc}")
        if not dry:
            record(folder, "error.json", {"error": str(exc), "at": now.isoformat()})
            move(folder, FAILED)
        return 1

    if dry:
        print(f"[dry-run] pubblicherei un {post['type']} con {len(post['media'])} file")
        return 0

    token, ig_id = os.environ["IG_ACCESS_TOKEN"], os.environ["IG_USER_ID"]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    base_url = os.environ.get("MEDIA_BASE_URL") or f"https://raw.githubusercontent.com/{repo}/{branch}"
    ai_label = os.environ.get("AI_LABEL", "true").lower() == "true"

    attempts_file = folder / "attempts.json"
    if attempts_file.exists():
        # C'è già stato un tentativo: se il post è comunque uscito non va ripubblicato.
        try:
            found = find_published(ig_id, token, post.get("caption", ""))
        except (PublishError, requests.RequestException) as exc:
            # Senza conferma non si ripubblica (rischio doppione): conta come tentativo e si riprova dopo.
            attempts = json.loads(attempts_file.read_text())
            attempts.append({"error": f"controllo doppioni: {exc}", "at": now.isoformat()})
            record(folder, "attempts.json", attempts)
            print(f"[avviso] non riesco a controllare se il post è già uscito ({exc}): riprovo al prossimo giro")
            if len(attempts) >= MAX_ATTEMPTS:
                move(folder, FAILED)
            return 1
        if found:
            found["published_at"] = now.isoformat()
            found["note"] = "trovato già online dopo un errore di Instagram"
            record(folder, "published.json", found)
            move(folder, PUBLISHED)
            print(f"Già pubblicato: {found.get('permalink') or found['media_id']}")
            return 0

    try:
        result = publish(folder, post, base_url.rstrip("/"), ig_id, token, ai_label)
    except (PublishError, requests.RequestException) as exc:
        attempts = json.loads(attempts_file.read_text()) if attempts_file.exists() else []
        attempts.append({"error": str(exc), "at": now.isoformat()})
        record(folder, "attempts.json", attempts)
        print(f"[errore] tentativo {len(attempts)}/{MAX_ATTEMPTS}: {exc}")
        if len(attempts) >= MAX_ATTEMPTS:
            move(folder, FAILED)
            print("Spostato in failed/: passo al prossimo post al giro successivo.")
        return 1

    result["published_at"] = now.isoformat()
    record(folder, "published.json", result)
    move(folder, PUBLISHED)
    print(f"Pubblicato: {result.get('permalink') or result['media_id']}")
    print("::notice::PUBLISHED_TO_PUSH")
    return 0


def facebook_pending() -> int:
    """Ripubblica su Facebook i post già usciti su Instagram e non ancora su Facebook.
    Gira dopo il push, così i file sono già raggiungibili in published/."""
    if os.environ.get("FACEBOOK", "false").lower() != "true":
        return 0
    token = os.environ["IG_ACCESS_TOKEN"]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    base_url = (os.environ.get("MEDIA_BASE_URL") or f"https://raw.githubusercontent.com/{repo}/{branch}").rstrip("/")
    changed = 0
    for folder in sorted(PUBLISHED.iterdir()) if PUBLISHED.is_dir() else []:
        info_file = folder / "published.json"
        if not info_file.exists():
            continue
        info = json.loads(info_file.read_text("utf-8"))
        if "facebook_id" in info or info.get("facebook_attempts", 0) >= 3 or info.get("facebook") == "skip":
            continue
        post = json.loads((folder / "post.json").read_text("utf-8"))
        try:
            info.update(publish_facebook(folder.name, post, base_url, token))
            print(f"Facebook: pubblicato {folder.name}")
        except (PublishError, requests.RequestException) as exc:
            if "il token è della pagina" in str(exc):
                print(f"[avviso] {exc}")
                return 0  # token sbagliato: non consuma tentativi, si riprova quando è corretto
            info["facebook_attempts"] = info.get("facebook_attempts", 0) + 1
            info["facebook_error"] = str(exc)
            print(f"[avviso] Facebook {folder.name}: {exc}")
        record(folder, "published.json", info)
        changed += 1
    return 0


# ---------------------------------------------------------------- TikTok

TT = "https://open.tiktokapis.com/v2"


def tiktok_access_token() -> str:
    """Rinnova l'access token TikTok (24 h) e salva il nuovo refresh token nel secret."""
    r = requests.post(f"{TT}/oauth/token/", timeout=60, data={
        "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
        "grant_type": "refresh_token", "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"]})
    data = r.json()
    if "access_token" not in data:
        raise PublishError(f"token TikTok: {data.get('error_description') or data}")
    new_rt = data.get("refresh_token")
    if new_rt and new_rt != os.environ["TIKTOK_REFRESH_TOKEN"] and os.environ.get("GH_TOKEN"):
        print(f"::add-mask::{new_rt}")
        subprocess.run(["gh", "secret", "set", "TIKTOK_REFRESH_TOKEN", "--repo",
                        os.environ.get("GITHUB_REPOSITORY", "")], input=new_rt.encode(), check=False)
    print(f"::add-mask::{data['access_token']}")
    return data["access_token"]


def tiktok_upload_draft(video: Path, token: str) -> str:
    """Invia il video nelle bozze (inbox) dell'account TikTok collegato."""
    size = video.stat().st_size
    r = requests.post(f"{TT}/post/publish/inbox/video/init/", timeout=60,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"},
                      json={"source_info": {"source": "FILE_UPLOAD", "video_size": size,
                                            "chunk_size": size, "total_chunk_count": 1}})
    data = r.json()
    if data.get("error", {}).get("code") not in (None, "ok"):
        raise PublishError(f"init TikTok: {data['error']}")
    up = requests.put(data["data"]["upload_url"], data=video.read_bytes(), timeout=600,
                      headers={"Content-Type": "video/mp4", "Content-Length": str(size),
                               "Content-Range": f"bytes 0-{size - 1}/{size}"})
    if up.status_code >= 400:
        raise PublishError(f"upload TikTok: {up.status_code} {up.text[:200]}")
    return data["data"]["publish_id"]


TT_HEADERS = lambda token: {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}  # noqa: E731
# Le foto dei caroselli TikTok le scarica da un indirizzo verificato: la pagina GitHub del progetto
TT_PHOTO_BASE = os.environ.get("TIKTOK_PHOTO_BASE", "https://enricomichelin-17.github.io/freesbee-autopost/tt")
TT_PHOTO_DIR = ROOT / "docs" / "tt"


def tiktok_privacy(token: str) -> str:
    """Visibilità da usare con la pubblicazione diretta: pubblica se TikTok lo permette.
    Finché TikTok non ha approvato l'app (audit), permette solo "SELF_ONLY" (post privato)."""
    r = requests.post(f"{TT}/post/publish/creator_info/query/", timeout=60, headers=TT_HEADERS(token)).json()
    if r.get("error", {}).get("code") not in (None, "ok"):
        raise PublishError(f"creator_info TikTok: {r['error']}")
    opts = r.get("data", {}).get("privacy_level_options", [])
    if "PUBLIC_TO_EVERYONE" in opts:
        return "PUBLIC_TO_EVERYONE"
    print(f"[avviso] TikTok permette solo {opts}: il post uscirà privato finché l'app non è approvata")
    return opts[0] if opts else "SELF_ONLY"


def tiktok_check(data: dict, what: str) -> dict:
    if data.get("error", {}).get("code") not in (None, "ok"):
        raise PublishError(f"{what} TikTok: {data['error']}")
    return data["data"]


def tiktok_post_video(video: Path, caption: str, token: str) -> str:
    """Pubblica subito il video sul profilo (serve il permesso video.publish)."""
    size = video.stat().st_size
    ai = os.environ.get("AI_LABEL", "true").lower() == "true"
    data = tiktok_check(requests.post(f"{TT}/post/publish/video/init/", timeout=60, headers=TT_HEADERS(token), json={
        "post_info": {"title": caption[:2200], "privacy_level": tiktok_privacy(token), "disable_duet": False,
                      "disable_comment": False, "disable_stitch": False, "video_cover_timestamp_ms": 0,
                      "is_aigc": ai},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}}).json(),
        "init video")
    up = requests.put(data["upload_url"], data=video.read_bytes(), timeout=600,
                      headers={"Content-Type": "video/mp4", "Content-Length": str(size),
                               "Content-Range": f"bytes 0-{size - 1}/{size}"})
    if up.status_code >= 400:
        raise PublishError(f"upload TikTok: {up.status_code} {up.text[:200]}")
    return data["publish_id"]


def tiktok_post_photos(urls: list[str], caption: str, token: str, direct: bool) -> str:
    """Carosello come post di foto: pubblicato subito (direct) o mandato nelle bozze."""
    first = caption.strip().split("\n")[0]
    info = {"title": first[:90], "description": caption[:4000], "disable_comment": False, "auto_add_music": True}
    if direct:
        info["privacy_level"] = tiktok_privacy(token)
    data = tiktok_check(requests.post(f"{TT}/post/publish/content/init/", timeout=60, headers=TT_HEADERS(token), json={
        "post_info": info,
        "source_info": {"source": "PULL_FROM_URL", "photo_cover_index": 0, "photo_images": urls[:35]},
        "post_mode": "DIRECT_POST" if direct else "MEDIA_UPLOAD", "media_type": "PHOTO"}).json(), "init foto")
    return data["publish_id"]


def tiktok_stage() -> int:
    """Copia su docs/tt/<id>/ le foto dei caroselli usciti da mandare a TikTok (il workflow poi le pubblica
    sulla pagina GitHub, l'indirizzo verificato da cui TikTok le scarica)."""
    photos_since = os.environ.get("TIKTOK_PHOTOS_SINCE", "2026-12-28T11:00")
    for folder in sorted(PUBLISHED.iterdir()) if PUBLISHED.is_dir() else []:
        info_file, post_file = folder / "published.json", folder / "post.json"
        if not info_file.exists() or not post_file.exists():
            continue
        info, post = json.loads(info_file.read_text("utf-8")), json.loads(post_file.read_text("utf-8"))
        if post["type"] != "carousel" or "tiktok_id" in info or info.get("published_at", "") < photos_since:
            continue
        stage = TT_PHOTO_DIR / folder.name
        if not stage.exists():
            stage.mkdir(parents=True)
            for m in post["media"]:
                if m.lower().endswith((".jpg", ".jpeg")):
                    shutil.copy(folder / m, stage / m)
            print(f"TikTok: foto di {folder.name} pronte su docs/tt")
    return 0


def tiktok_pending() -> int:
    """Manda su TikTok i post già usciti su Instagram e non ancora inviati.
    Reel → video; caroselli → post di foto (le foto vanno prima su docs/tt/<id>/, cioè sulla pagina
    GitHub verificata da TikTok, e si inviano al giro dopo, quando sono online).
    TIKTOK_DIRECT=true → pubblicati subito sul profilo; altrimenti nelle bozze (inbox) dell'app."""
    if not os.environ.get("TIKTOK_REFRESH_TOKEN"):
        return 0
    direct = os.environ.get("TIKTOK_DIRECT", "false").lower() == "true"
    photos_since = os.environ.get("TIKTOK_PHOTOS_SINCE", "2026-12-28T11:00")
    token = None
    for folder in sorted(PUBLISHED.iterdir()) if PUBLISHED.is_dir() else []:
        info_file, post_file = folder / "published.json", folder / "post.json"
        if not info_file.exists() or not post_file.exists():
            continue
        info, post = json.loads(info_file.read_text("utf-8")), json.loads(post_file.read_text("utf-8"))
        if "tiktok_id" in info or info.get("tiktok_attempts", 0) >= 3:
            continue
        published_at = info.get("published_at", "")
        if published_at < os.environ.get("TIKTOK_SINCE", "2026-12-09T17:00"):
            continue  # niente post vecchi di prima del collegamento
        caption = post.get("caption", "")
        try:
            if post["type"] == "reel":
                token = token or tiktok_access_token()
                video = folder / post["media"][0]
                if direct:
                    info["tiktok_id"] = tiktok_post_video(video, caption, token)
                    info["tiktok_mode"] = "direct"
                else:
                    info["tiktok_id"] = tiktok_upload_draft(video, token)
                    info["tiktok_mode"] = "draft"
            elif post["type"] == "carousel":
                if published_at < photos_since:
                    continue
                stage = TT_PHOTO_DIR / folder.name
                names = [m for m in post["media"] if m.lower().endswith((".jpg", ".jpeg"))]
                urls = [f"{TT_PHOTO_BASE}/{folder.name}/{m}" for m in names]
                if not stage.exists():
                    stage.mkdir(parents=True)
                    for m in names:
                        shutil.copy(folder / m, stage / m)
                    print(f"TikTok: foto di {folder.name} messe online, si inviano al prossimo giro")
                    continue
                for _ in range(16):   # la pagina GitHub si aggiorna in 1–3 minuti dopo il push
                    if requests.head(urls[0], timeout=30).status_code == 200:
                        break
                    time.sleep(15)
                else:
                    print(f"TikTok: foto di {folder.name} non ancora online, riprovo al prossimo giro")
                    continue
                token = token or tiktok_access_token()
                info["tiktok_id"] = tiktok_post_photos(urls, caption, token, direct)
                info["tiktok_mode"] = "direct" if direct else "draft"
            else:
                continue
            print(f"TikTok: {info['tiktok_mode']} {folder.name}")
            info.pop("tiktok_error", None)
        except (PublishError, requests.RequestException, KeyError) as exc:
            # indirizzo delle foto non ancora verificato su TikTok: non è colpa del post, si riprova
            # quando Enrico l'avrà verificato (senza consumare i 3 tentativi)
            if "url_ownership_unverified" not in str(exc):
                info["tiktok_attempts"] = info.get("tiktok_attempts", 0) + 1
            info["tiktok_error"] = str(exc)
            print(f"[avviso] TikTok {folder.name}: {exc}")
        record(folder, "published.json", info)
    return 0


if __name__ == "__main__":
    if "--tiktok-stage" in sys.argv:
        sys.exit(tiktok_stage())
    if "--tiktok" in sys.argv:
        sys.exit(tiktok_pending())
    if "--facebook" in sys.argv:
        sys.exit(facebook_pending())
    sys.exit(main(sys.argv[1:]))
