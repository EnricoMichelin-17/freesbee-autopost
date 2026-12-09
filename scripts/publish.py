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
    media_id = api("POST", f"{ig_id}/media_publish", token, creation_id=cid)["id"]
    try:
        permalink = api("GET", media_id, token, fields="permalink").get("permalink")
    except PublishError:
        permalink = None
    return {"media_id": media_id, "permalink": permalink}


# ---------------------------------------------------------------- Facebook

def publish_facebook(folder_name: str, post: dict, base_url: str, token: str) -> dict:
    """Pubblica lo stesso post sulla pagina Facebook collegata (serve pages_manage_posts)."""
    url = lambda name: f"{base_url}/published/{folder_name}/{name}"  # noqa: E731
    page_id = api("GET", "me", token, fields="id")["id"]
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

    try:
        result = publish(folder, post, base_url.rstrip("/"), ig_id, token, ai_label)
    except (PublishError, requests.RequestException) as exc:
        attempts_file = folder / "attempts.json"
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
            info["facebook_attempts"] = info.get("facebook_attempts", 0) + 1
            info["facebook_error"] = str(exc)
            print(f"[avviso] Facebook {folder.name}: {exc}")
        record(folder, "published.json", info)
        changed += 1
        break  # uno per giro
    return 0


if __name__ == "__main__":
    if "--facebook" in sys.argv:
        sys.exit(facebook_pending())
    sys.exit(main(sys.argv[1:]))
