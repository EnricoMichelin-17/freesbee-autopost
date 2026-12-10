#!/usr/bin/env python3
"""Mostra lo stato delle bozze inviate a TikTok (publish_id salvati in published/*/published.json)."""
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from publish import PUBLISHED, TT, tiktok_access_token  # noqa: E402

token = tiktok_access_token()
info = requests.post(f"{TT}/user/info/?fields=open_id,display_name,username", timeout=60,
                     headers={"Authorization": f"Bearer {token}"}).json()
if not info.get("data"):
    info = requests.get(f"{TT}/user/info/?fields=open_id,display_name", timeout=60,
                        headers={"Authorization": f"Bearer {token}"}).json()
print("Account collegato:", json.dumps(info.get("data", info), ensure_ascii=False))
for f in sorted(PUBLISHED.glob("*/published.json")):
    pid = json.loads(f.read_text()).get("tiktok_id")
    if not pid:
        continue
    r = requests.post(f"{TT}/post/publish/status/fetch/", timeout=60,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"},
                      json={"publish_id": pid}).json()
    print(f.parent.name, "→", json.dumps(r, ensure_ascii=False))
