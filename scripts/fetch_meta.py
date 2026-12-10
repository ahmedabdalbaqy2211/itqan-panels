#!/usr/bin/env python3
"""Fetch Instagram + Facebook numbers for ITQAN panels (official Meta Graph API only).

Two modes, auto-detected from env:

  Facebook Page mode (preferred: the page token does not expire)
    META_PAGE_TOKEN   long-lived Page access token
    META_PAGE_ID      optional; resolved from /me/accounts when missing

  Instagram Login mode (no Facebook Page needed)
    IG_TOKEN          long-lived Instagram User access token (60 days)
    IG_APP_ID / IG_APP_SECRET   optional, only for the token-expiry check

Writes data/instagram.json and data/facebook.json in the same shape as
data/youtube.json. A platform with no credentials gets connected=false plus a
reason, so the panel can say "not connected" instead of showing fake zeros.

Never prints a token or a full response body that could contain one.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

FB = "https://graph.facebook.com/v27.0"
IG = "https://graph.instagram.com/v27.0"
OUT_IG = "data/instagram.json"
OUT_FB = "data/facebook.json"

MEDIA_CAP = 25          # media items we pull per-media insights for (rate limits)
POST_CAP = 25
DAYS = 28               # daily series length


def get_json(url, params):
    """GET with query params. Returns (data, error_string)."""
    full = url + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(full, timeout=45) as r:
            return json.loads(r.read().decode()), None
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()
        except Exception:
            pass
        msg = body
        try:
            j = json.loads(body)
            err = j.get("error") or {}
            msg = "%s %s" % (err.get("code"), err.get("message"))
            if err.get("error_user_msg"):
                msg += " | " + err["error_user_msg"]
        except Exception:
            msg = body[:300]
        return None, "HTTP %s: %s" % (e.code, msg.strip())
    except Exception as e:  # network, timeout, json
        return None, "%s: %s" % (type(e).__name__, e)


def paginate(url, params, key, pages=2):
    out = []
    nxt = None
    for _ in range(pages):
        data, err = get_json(nxt or url, {} if nxt else params)
        if err:
            return out, err
        out.extend(data.get(key, []))
        nxt = (data.get("paging") or {}).get("next")
        if not nxt:
            break
    return out, None


def iso(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d")


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("wrote %s" % path)


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- Instagram
def fetch_instagram(host, token, errors, account_id=None):
    """host: FB for page-token mode, IG for instagram-login mode.

    account_id: the Instagram professional account id. Required for the
    page-token mode, where /me resolves to the Page, not the Instagram account.
    """
    base = host
    acc = {
        "id": None, "user_id": None, "username": None, "name": None,
        "account_type": None, "followers": None, "follows": None,
        "media_count": None, "profile_picture_url": None, "biography": None,
    }
    if host == IG:
        fields = ("user_id,username,name,followers_count,follows_count,"
                  "media_count,profile_picture_url,biography")
    else:
        # account_type is not a field on the IG professional account node in v27;
        # asking for it fails the whole call.
        fields = ("id,username,name,followers_count,follows_count,"
                  "media_count,profile_picture_url,biography")
    url = (base + "/" + str(account_id)) if account_id else (base + "/me")
    me, err = get_json(url, {"fields": fields, "access_token": token})
    if err:
        errors.append("instagram profile: " + err)
        return None
    acc.update({
        "id": me.get("id"), "user_id": me.get("user_id") or me.get("id"),
        "username": me.get("username"), "name": me.get("name"),
        "account_type": me.get("account_type"),
        "followers": me.get("followers_count"), "follows": me.get("follows_count"),
        "media_count": me.get("media_count"),
        "profile_picture_url": me.get("profile_picture_url"),
        "biography": me.get("biography"),
    })
    ig_id = account_id or acc["user_id"]
    acc["user_id"] = ig_id

    # media list
    media, err = paginate(base + "/%s/media" % ig_id, {
        "fields": "id,caption,media_type,media_product_type,permalink,timestamp,"
                  "like_count,comments_count",
        "limit": 50, "access_token": token}, "data")
    if err:
        errors.append("instagram media list: " + err)
        media = []

    out_media = []
    for m in media:
        item = {
            "id": m.get("id"),
            "caption": (m.get("caption") or "").strip(),
            "media_type": m.get("media_type"),
            "media_product_type": m.get("media_product_type"),
            "permalink": m.get("permalink"),
            "timestamp": m.get("timestamp"),
            "likes": m.get("like_count"),
            "comments": m.get("comments_count"),
            "views": None, "reach": None, "saved": None, "shares": None,
            "total_interactions": None, "avg_watch_time_ms": None,
            "watch_time_ms": None,
        }
        out_media.append(item)

    for item in out_media[:MEDIA_CAP]:
        metrics = ["views", "reach", "saved", "shares", "total_interactions"]
        if (item.get("media_product_type") or "").upper() == "REELS":
            metrics += ["ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
        for metric in metrics:
            data, err = get_json(base + "/%s/insights" % item["id"], {
                "metric": metric, "access_token": token})
            if err:
                continue  # metric not valid for this media type: skip quietly
            for row in (data or {}).get("data", []):
                vals = row.get("values") or []
                val = vals[0].get("value") if vals else None
                name = row.get("name")
                if name == "views":
                    item["views"] = val
                elif name == "reach":
                    item["reach"] = val
                elif name == "saved":
                    item["saved"] = val
                elif name == "shares":
                    item["shares"] = val
                elif name == "total_interactions":
                    item["total_interactions"] = val
                elif name == "ig_reels_avg_watch_time":
                    item["avg_watch_time_ms"] = val
                elif name == "ig_reels_video_view_total_time":
                    item["watch_time_ms"] = val
        time.sleep(0.05)

    # daily reach series + lifetime-ish totals over the window
    until = int(time.time())
    since = until - DAYS * 86400
    daily = {}
    data, err = get_json(base + "/%s/insights" % ig_id, {
        "metric": "reach", "period": "day", "metric_type": "time_series",
        "since": since, "until": until, "access_token": token})
    if err:
        errors.append("instagram daily reach: " + err)
    else:
        for row in (data or {}).get("data", []):
            for v in row.get("values", []):
                if v.get("end_time"):
                    daily.setdefault(day_from_end_time(v["end_time"]), {})["reach"] = v.get("value")

    for metric in ("views", "profile_views", "accounts_engaged", "total_interactions"):
        data, err = get_json(base + "/%s/insights" % ig_id, {
            "metric": metric, "period": "day", "metric_type": "total_value",
            "since": since, "until": until, "access_token": token})
        if err:
            errors.append("instagram %s: %s" % (metric, err))
            continue
        for row in (data or {}).get("data", []):
            val = (row.get("total_value") or {}).get("value")
            for d in daily.values():
                d.setdefault("_totals", {})[row.get("name") or metric] = val

    totals = {}
    for d in daily.values():
        totals.update(d.pop("_totals", {}))

    series = [dict(date=k, **v) for k, v in sorted(daily.items())]
    return {
        "connected": True,
        "account": acc,
        "insights_daily": series,
        "window_totals": totals,
        "media": out_media,
        "media_insights_fetched": min(len(out_media), MEDIA_CAP),
    }


def day_from_end_time(end_time):
    """IG returns end_time like 2026-12-09T08:00:00+0000 -> 2026-12-09."""
    return str(end_time)[:10]


# ----------------------------------------------------------------- Facebook
def fetch_facebook(token, page_id, errors):
    # A Page access token has no /me/accounts edge (it 400s), and we already
    # know the Page, so only discover pages when no Page ID was supplied.
    pages, err = (None, None)
    if not page_id:
        pages, err = get_json(FB + "/me/accounts", {
            "fields": "id,name,access_token,instagram_business_account{id}",
            "access_token": token})
    page_token = token
    ig_id = None
    if err:
        errors.append("facebook /me/accounts: " + err)
    else:
        rows = (pages or {}).get("data", [])
        chosen = None
        if page_id:
            chosen = next((p for p in rows if str(p.get("id")) == str(page_id)), None)
        if chosen is None and rows:
            chosen = rows[0]
        if chosen:
            page_id = chosen.get("id")
            page_token = chosen.get("access_token") or token
            ig_id = ((chosen.get("instagram_business_account") or {}).get("id"))

    if not page_id:
        # A Page access token resolves to the Page itself on /me, so the Page ID
        # is never required when the token is a Page token.
        me, err2 = get_json(FB + "/me", {"fields": "id,name", "access_token": token})
        if err2 or not (me or {}).get("id"):
            errors.append("facebook: no page resolved (/me/accounts: %s | /me: %s)"
                          % (err, err2))
            return None
        page_id = me["id"]
        page_token = token

    page, err = get_json(FB + "/%s" % page_id, {
        "fields": "id,name,link,category,fan_count,followers_count,"
                  "instagram_business_account{id,username}",
        "access_token": page_token})
    if err:
        errors.append("facebook page: " + err)
        page = {"id": page_id}
    if not ig_id:
        ig_id = ((page.get("instagram_business_account") or {}).get("id"))

    posts, err = paginate(FB + "/%s/posts" % page_id, {
        "fields": "id,message,created_time,permalink_url,shares,"
                  "reactions.summary(total_count),comments.summary(total_count)",
        "limit": 50, "access_token": page_token}, "data")
    if err:
        # Reading Page posts needs pages_read_user_content, which this app does
        # not hold. Not fatal: the card falls back to Page stats + videos.
        posts = []

    out_posts = []
    for p in posts:
        out_posts.append({
            "id": p.get("id"),
            "message": (p.get("message") or "").strip(),
            "created_time": p.get("created_time"),
            "permalink": p.get("permalink_url"),
            "likes": ((p.get("reactions") or {}).get("summary") or {}).get("total_count"),
            "comments": ((p.get("comments") or {}).get("summary") or {}).get("total_count"),
            "shares": (p.get("shares") or {}).get("count"),
            "views": None,
        })

    videos, err = paginate(FB + "/%s/videos" % page_id, {
        "fields": "id,title,description,created_time,permalink_url,length",
        "limit": 25, "access_token": page_token}, "data")
    if err:
        errors.append("facebook videos: " + err)
        videos = []

    out_videos = []
    for v in videos:
        item = {
            "id": v.get("id"),
            "title": (v.get("title") or v.get("description") or "").strip(),
            "created_time": v.get("created_time"),
            "permalink": v.get("permalink_url"),
            "length": v.get("length"),
            "views": None, "unique_viewers": None, "watch_time_s": None,
        }
        data, err = get_json(FB + "/%s/video_insights" % v["id"], {
            "metric": "total_video_views,total_video_view_total_time,total_video_impressions_unique",
            "access_token": page_token})
        if not err:
            for row in (data or {}).get("data", []):
                vals = row.get("values") or [{}]
                val = vals[0].get("value")
                n = row.get("name")
                if n == "total_video_views":
                    item["views"] = val
                elif n == "total_video_view_total_time":
                    item["watch_time_s"] = val
                elif n == "total_video_impressions_unique":
                    item["unique_viewers"] = val
        out_videos.append(item)
        time.sleep(0.05)

    # page-level daily insights: try each metric alone so one dead metric
    # (Meta removed several in June 2026) does not kill the whole series
    until = int(time.time())
    since = until - DAYS * 86400
    daily = {}
    metrics = ["page_media_view", "page_total_media_view_unique",
               "page_post_engagements", "page_video_views", "page_follows"]
    for metric in metrics:
        data, err = get_json(FB + "/%s/insights" % page_id, {
            "metric": metric, "period": "day", "since": since, "until": until,
            "access_token": page_token})
        if err:
            errors.append("facebook insight %s: %s" % (metric, err))
            continue
        for row in (data or {}).get("data", []):
            for v in row.get("values", []):
                d = day_from_end_time(v.get("end_time"))
                daily.setdefault(d, {})[row.get("name") or metric] = v.get("value")

    return {
        "connected": True,
        "page": {
            "id": page.get("id"), "name": page.get("name"),
            "link": page.get("link"), "category": page.get("category"),
            "followers": page.get("followers_count"),
            "fans": page.get("fan_count"),
        },
        "instagram_business_account_id": ig_id,
        "insights_daily": [dict(date=k, **v) for k, v in sorted(daily.items())],
        "posts": out_posts,
        "videos": out_videos,
    }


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


def public_export(doc, platform):
    d = export_fields(doc, "generated_at source connected")
    if not d.get("connected"):
        d["reason"] = "مفيش أرقام رسمية متاحة دلوقتي"
    if platform == "instagram":
        d["account"] = export_fields(doc.get("account", {}), "followers")
        d["insights_daily"] = [export_fields(row, "date reach") for row in doc.get("insights_daily", [])]
        d["media"] = [dict(export_fields(row, "caption timestamp likes comments views saved shares"),
                           has_permalink=bool(row.get("permalink"))) for row in doc.get("media", [])
                      if row.get("permalink") and already_published(row.get("timestamp"), doc["generated_at"])]
    else:
        d["page"] = export_fields(doc.get("page", {}), "followers")
        d["insights_daily"] = [export_fields(row, "date page_media_view") for row in doc.get("insights_daily", [])
                               if "page_media_view" in row]
        d["posts"] = [export_fields(row, "message created_time likes comments shares views") for row in doc.get("posts", [])
                      if row.get("permalink") and already_published(row.get("created_time"), doc["generated_at"])]
        d["videos"] = [export_fields(row, "title created_time views") for row in doc.get("videos", [])
                       if row.get("permalink") and row.get("published", True) is True
                       and already_published(row.get("created_time"), doc["generated_at"])]
    return d


def main():
    errors = []
    page_token = os.environ.get("META_PAGE_TOKEN")
    ig_token = os.environ.get("IG_TOKEN")
    page_id = os.environ.get("META_PAGE_ID")

    ig_doc = {"generated_at": now_iso(), "source": "meta-graph-api",
              "connected": False, "reason": "no credentials", "errors": []}
    fb_doc = {"generated_at": now_iso(), "source": "meta-graph-api",
              "connected": False, "reason": "no credentials", "errors": []}

    if page_token:
        fb = fetch_facebook(page_token, page_id, errors)
        if fb:
            fb_doc.update(fb)
            if fb.get("instagram_business_account_id"):
                ig = fetch_instagram(FB, page_token, errors,
                                     account_id=fb["instagram_business_account_id"])
                if ig:
                    ig_doc.update(ig)
                    ig_doc["via"] = "page token (does not expire)"
            else:
                ig_doc["reason"] = "no Instagram business account linked to the Facebook Page"
        else:
            fb_doc["reason"] = "page token present but no Page resolved"

    if not ig_doc.get("connected") and ig_token:
        ig = fetch_instagram(IG, ig_token, errors)
        if ig:
            ig_doc.update(ig)
            ig_doc["via"] = "instagram login token (60 days)"

    ig_doc["errors"] = errors
    fb_doc["errors"] = errors
    if not ig_doc.get("connected") and ig_doc.get("reason") == "no credentials":
        ig_doc["reason"] = "IG_TOKEN missing"
    if not fb_doc.get("connected") and fb_doc.get("reason") == "no credentials":
        fb_doc["reason"] = "META_PAGE_TOKEN missing"

    write(OUT_IG, public_export(ig_doc, "instagram"))
    write(OUT_FB, public_export(fb_doc, "facebook"))

    ok = bool(ig_doc.get("connected") or fb_doc.get("connected"))
    print("instagram connected=%s facebook connected=%s errors=%d"
          % (ig_doc.get("connected"), fb_doc.get("connected"), len(errors)))
    for e in errors[:10]:
        print("  ! " + e, file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
