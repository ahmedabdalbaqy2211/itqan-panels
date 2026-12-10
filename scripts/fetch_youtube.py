#!/usr/bin/env python3
"""Fetch YouTube channel + video stats and Analytics data, write data/youtube.json.

Reads credentials from env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Read-only scopes: youtube.readonly + yt-analytics.readonly.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
OUT_PATH = "data/youtube.json"


def post_form(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def public_export(doc):
    def fields(row, names):
        return {k: row[k] for k in names.split() if k in row}
    def public_now(v):
        try:
            return (v.get("privacy") == "public" and not v.get("publish_at")
                    and datetime.fromisoformat(v["published_at"].replace("Z", "+00:00"))
                    <= datetime.now(timezone.utc))
        except (KeyError, ValueError, TypeError):
            return False
    return {
        "generated_at": doc["generated_at"], "source": "youtube-apis", "public_only": True,
        "channel": fields(doc.get("channel", {}), "title handle views subscribers public_videos"),
        "videos": [fields(v, "title published_at views likes") for v in doc.get("videos", []) if public_now(v)],
        "analytics_daily": [fields(d, "date views") for d in doc.get("analytics_daily", [])],
    }


def main():
    cid = os.environ.get("YT_CLIENT_ID")
    secret = os.environ.get("YT_CLIENT_SECRET")
    refresh = os.environ.get("YT_REFRESH_TOKEN")
    if not (cid and secret and refresh):
        print("missing credentials in env", file=sys.stderr)
        return 1

    tok = post_form(TOKEN_URL, {
        "client_id": cid,
        "client_secret": secret,
        "refresh_token": refresh,
        "grant_type": "refresh_token",
    })
    at = tok.get("access_token")
    if not at:
        print("no access_token returned", file=sys.stderr)
        return 1

    out = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "youtube-apis",
        "channel": {},
        "videos": [],
        "analytics_daily": [],
        "errors": [],
    }

    # Channel
    try:
        ch = get_json(API + "/channels?part=snippet,statistics,contentDetails&mine=true", at)
        it = ch["items"][0]
        st = it["statistics"]
        out["channel"] = {
            "id": it["id"],
            "title": it["snippet"]["title"],
            "handle": it["snippet"].get("customUrl"),
            "created_at": it["snippet"].get("publishedAt"),
            "views": int(st.get("viewCount", 0)),
            "subscribers": int(st.get("subscriberCount", 0)),
            "public_videos": int(st.get("videoCount", 0)),
        }
        uploads = it["contentDetails"]["relatedPlaylists"]["uploads"]
    except Exception as e:  # noqa: BLE001
        out["errors"].append("channels: %s" % e)
        uploads = None

    # Videos (all uploads, newest first)
    if uploads:
        try:
            ids = []
            page = None
            while True:
                url = API + "/playlistItems?part=contentDetails&maxResults=50&playlistId=" + uploads
                if page:
                    url += "&pageToken=" + urllib.parse.quote(page)
                d = get_json(url, at)
                ids += [i["contentDetails"]["videoId"] for i in d.get("items", [])]
                page = d.get("nextPageToken")
                if not page:
                    break
            for i in range(0, len(ids), 50):
                chunk = ids[i:i + 50]
                v = get_json(API + "/videos?part=snippet,statistics,status&id=" + ",".join(chunk), at)
                for x in v.get("items", []):
                    sn, stt, stt2 = x["snippet"], x["statistics"], x["status"]
                    out["videos"].append({
                        "id": x["id"],
                        "title": sn["title"],
                        "published_at": sn.get("publishedAt"),
                        "privacy": stt2.get("privacyStatus"),
                        "publish_at": stt2.get("publishAt"),
                        "views": int(stt.get("viewCount", 0)),
                        "likes": int(stt.get("likeCount", 0)),
                        "comments": int(stt.get("commentCount", 0)),
                        "url": "https://www.youtube.com/watch?v=" + x["id"],
                    })
            out["videos"].sort(key=lambda z: z["published_at"] or "", reverse=True)
        except Exception as e:  # noqa: BLE001
            out["errors"].append("videos: %s" % e)

    # Analytics, last 30 days
    try:
        end = datetime.now(timezone.utc).date()
        start = end - timedelta(days=29)
        q = urllib.parse.urlencode({
            "ids": "channel==MINE",
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "metrics": "views,estimatedMinutesWatched,averageViewDuration",
            "dimensions": "day",
            "sort": "day",
        })
        d = get_json(ANALYTICS + "?" + q, at)
        for row in d.get("rows", []):
            out["analytics_daily"].append({
                "date": row[0],
                "views": row[1],
                "minutes_watched": row[2],
                "avg_view_seconds": row[3],
            })
    except Exception as e:  # noqa: BLE001
        out["errors"].append("analytics: %s" % e)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(public_export(out), f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("wrote %s: %d videos, %d analytics days, %d errors" % (
        OUT_PATH, len(out["videos"]), len(out["analytics_daily"]), len(out["errors"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
