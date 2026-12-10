#!/usr/bin/env python3
"""Fetch TikTok channel + video stats and write data/tiktok.json.

Credentials come from env:
  TIKTOK_CLIENT_KEY     app client key (sandbox)
  TIKTOK_CLIENT_SECRET  app client secret
  TIKTOK_TOKEN_KEY      base64 of a 32-byte AES key

TikTok invalidates a refresh token as soon as it is used, so the live refresh
token is kept encrypted in data/tiktok_token.enc and rewritten on every run.
The AES key never leaves GitHub Actions secrets, so the encrypted file is safe
to keep in the repo.

Scopes used: user.info.basic, user.info.stats, video.list (read-only).
"""
import base64
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
    LOCAL_TZ = ZoneInfo("Africa/Cairo")
except Exception:  # noqa: BLE001
    from datetime import timedelta
    LOCAL_TZ = timezone(timedelta(hours=2))

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
USER_URL = "https://open.tiktokapis.com/v2/user/info/"
VIDEO_URL = "https://open.tiktokapis.com/v2/video/list/"
TOKEN_FILE = os.environ.get("TIKTOK_TOKEN_FILE", "data/tiktok_token.enc")
OUT_PATH = "data/tiktok.json"
AAD = b"tiktok-token-v1"
# The connected account. The API scope does not expose the username field.
HANDLE = os.environ.get("TIKTOK_HANDLE", "itqan.finish")


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def post_form(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def api_get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def api_post(url, token, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def load_token(key):
    with open(TOKEN_FILE) as f:
        blob = json.load(f)
    raw = AESGCM(key).decrypt(
        base64.b64decode(blob["nonce"]), base64.b64decode(blob["ct"]), AAD
    )
    return json.loads(raw.decode())


def save_token(key, data):
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, json.dumps(data).encode(), AAD)
    tmp = TOKEN_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(
            {
                "v": 1,
                "nonce": base64.b64encode(nonce).decode(),
                "ct": base64.b64encode(ct).decode(),
            },
            f,
            indent=1,
        )
        f.write("\n")
    os.replace(tmp, TOKEN_FILE)


def export_fields(row, names):
    return {k: row[k] for k in names.split() if k in row}


def already_published(value, as_of):
    try:
        stamp = value.replace("Z", "+00:00")
        if len(stamp) >= 5 and stamp[-5] in "+-" and stamp[-4:].isdigit():
            stamp = stamp[:-2] + ":" + stamp[-2:]
        return datetime.fromisoformat(stamp) <= datetime.fromisoformat(as_of.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return False


def public_export(doc):
    return {
        "generated_at": doc["generated_at"], "source": "tiktok-apis",
        "channel": export_fields(doc.get("channel", {}), "followers subscribers likes public_videos"),
        "totals": export_fields(doc.get("totals", {}), "views"),
        "videos": [export_fields(row, "title published_at views likes comments shares id url")
                   for row in doc.get("videos", [])
                   if row.get("privacy") in (None, "public") and not row.get("publish_at")
                   and already_published(row.get("published_at"), doc["generated_at"])],
    }


def main():
    cid = os.environ.get("TIKTOK_CLIENT_KEY")
    secret = os.environ.get("TIKTOK_CLIENT_SECRET")
    key_b64 = os.environ.get("TIKTOK_TOKEN_KEY")
    if not (cid and secret and key_b64):
        print("missing credentials in env", file=sys.stderr)
        return 1
    key = base64.b64decode(key_b64)

    stored = load_token(key)
    tok = post_form(
        TOKEN_URL,
        {
            "client_key": cid,
            "client_secret": secret,
            "grant_type": "refresh_token",
            "refresh_token": stored["refresh_token"],
        },
    )
    at = tok.get("access_token")
    if not at:
        print("no access_token returned", file=sys.stderr)
        return 1

    # Persist the rotated refresh token before anything else: the old one is dead.
    save_token(
        key,
        {
            "refresh_token": tok["refresh_token"],
            "open_id": tok.get("open_id") or stored.get("open_id"),
            "rotated_at": now_iso(),
        },
    )

    out = {
        "generated_at": now_iso(),
        "source": "tiktok-apis",
        "channel": {},
        "videos": [],
        "errors": [],
    }

    # Profile fields and stat fields are requested separately: asking for both in
    # one call returns 401 scope_not_authorized on this app.
    # Only these three profile fields are allowed for this app's scope;
    # username / profile_deep_link / is_verified answer 401 Unauthorized.
    basic, stats = {}, {}
    try:
        d = api_get(USER_URL + "?fields=open_id,display_name,avatar_url", at)
        basic = d.get("data", {}).get("user", {}) or {}
        err = d.get("error") or {}
        if err.get("code") not in (None, "ok"):
            out["errors"].append("user.basic: %s" % err.get("code"))
    except Exception as e:  # noqa: BLE001
        out["errors"].append("user.basic: %s" % e)
    try:
        d = api_get(
            USER_URL + "?fields=follower_count,following_count,likes_count,video_count",
            at,
        )
        stats = d.get("data", {}).get("user", {}) or {}
        err = d.get("error") or {}
        if err.get("code") not in (None, "ok"):
            out["errors"].append("user.stats: %s" % err.get("code"))
    except Exception as e:  # noqa: BLE001
        out["errors"].append("user.stats: %s" % e)

    followers = stats.get("follower_count")
    out["channel"] = {
        "id": basic.get("open_id"),
        "title": basic.get("display_name"),
        # The API scope does not expose the username; the handle is the account
        # connected as this app's sandbox target user.
        "handle": HANDLE,
        "created_at": None,
        "avatar_url": basic.get("avatar_url"),
        "profile_url": "https://www.tiktok.com/@" + HANDLE,
        "followers": followers,
        "subscribers": followers,
        "following": stats.get("following_count"),
        "likes": stats.get("likes_count"),
        "public_videos": stats.get("video_count"),
    }

    fields = (
        "id,title,video_description,duration,create_time,cover_image_url,"
        "share_url,view_count,like_count,comment_count,share_count"
    )
    cursor = None
    try:
        while True:
            payload = {"max_count": 20}
            if cursor:
                payload["cursor"] = cursor
            d = api_post(VIDEO_URL + "?fields=" + fields, at, payload)
            err = d.get("error") or {}
            if err.get("code") not in (None, "ok"):
                out["errors"].append("video.list: %s" % err.get("code"))
                break
            data = d.get("data", {})
            for v in data.get("videos", []):
                out["videos"].append(
                    {
                        "id": v.get("id"),
                        "title": v.get("title") or v.get("video_description"),
                        "published_at": (
                            datetime.fromtimestamp(v["create_time"], timezone.utc)
                            .astimezone(LOCAL_TZ)
                            .isoformat(timespec="seconds")
                            if v.get("create_time")
                            else None
                        ),
                        # video/list does not return a privacy field
                        "privacy": None,
                        "publish_at": None,
                        "duration": v.get("duration"),
                        "views": v.get("view_count", 0),
                        "likes": v.get("like_count", 0),
                        "comments": v.get("comment_count", 0),
                        "shares": v.get("share_count", 0),
                        "cover": v.get("cover_image_url"),
                        "url": v.get("share_url") or (
                            "https://www.tiktok.com/@" + HANDLE + "/video/" + (v.get("id") or "")
                        ),
                    }
                )
            if not data.get("has_more"):
                break
            cursor = data.get("cursor")
            if not cursor:
                break
    except Exception as e:  # noqa: BLE001
        out["errors"].append("video.list: %s" % e)

    out["videos"].sort(key=lambda z: z["published_at"] or "", reverse=True)
    out["channel"]["views"] = sum(v["views"] for v in out["videos"])
    out["totals"] = {
        "videos": len(out["videos"]),
        "views": sum(v["views"] for v in out["videos"]),
        "likes": sum(v["likes"] for v in out["videos"]),
        "comments": sum(v["comments"] for v in out["videos"]),
        "shares": sum(v["shares"] for v in out["videos"]),
    }

    with open(OUT_PATH, "w") as f:
        json.dump(public_export(out), f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote %s: %s videos" % (OUT_PATH, len(out["videos"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
