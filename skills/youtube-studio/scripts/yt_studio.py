#!/usr/bin/env python3
"""YouTube Data API v3 & Analytics API CLI.
Reads YT_CLIENT_ID, YT_CLIENT_SECRET, and YT_REFRESH_TOKEN (or YT_REFRESH_TOKEN_<CHANNEL>
when --channel <name> / YT_CHANNEL is set) from environment.

Usage:
  ~/.venvs/video-pipeline/bin/python scripts/yt_studio.py [--channel NAME] status [--limit 10]
  ~/.venvs/video-pipeline/bin/python scripts/yt_studio.py [--channel NAME] apply <video_id> <publish_md> [--next-slot | --schedule ISO_UTC | --keep-privacy] [--thumbnail PATH] [--dry-run]
  ~/.venvs/video-pipeline/bin/python scripts/yt_studio.py [--channel NAME] analytics [--start YYYY-MM-DD] [--end YYYY-MM-DD]
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_API = "https://www.googleapis.com/youtube/v3"
YT_UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
YT_ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"

CATEGORY_MAP = {
    "film & animation": "1",
    "autos & vehicles": "2",
    "music": "10",
    "pets & animals": "15",
    "sports": "17",
    "travel & events": "19",
    "gaming": "20",
    "people & blogs": "22",
    "comedy": "23",
    "entertainment": "24",
    "news & politics": "25",
    "howto & style": "26",
    "education": "27",
    "science & technology": "28",
    "nonprofits & activism": "29",
}

LANG_MAP = {
    "english": "en",
    "en": "en",
}


def refresh_token_env_name(channel=None):
    ch = (channel or os.environ.get("YT_CHANNEL", "")).strip()
    if not ch:
        return "YT_REFRESH_TOKEN"
    norm = re.sub(r"[^A-Za-z0-9]+", "_", ch).strip("_").upper()
    return f"YT_REFRESH_TOKEN_{norm}"


def get_access_token(channel=None):
    cid = os.environ.get("YT_CLIENT_ID", "").strip()
    csec = os.environ.get("YT_CLIENT_SECRET", "").strip()
    rtok_var = refresh_token_env_name(channel)
    rtok = os.environ.get(rtok_var, "").strip()
    missing = [k for k, v in [("YT_CLIENT_ID", cid), ("YT_CLIENT_SECRET", csec), (rtok_var, rtok)] if not v]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
    r = requests.post(
        TOKEN_URL,
        data={
            "client_id": cid,
            "client_secret": csec,
            "refresh_token": rtok,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if r.status_code != 200:
        raise RuntimeError(f"OAuth token exchange failed (HTTP {r.status_code}): {r.text[:400]}")
    return r.json()["access_token"]


def api_headers(token):
    return {"Authorization": f"Bearer {token}"}


def next_slot_utc(hour_utc=23, min_lead_seconds=900):
    now = dt.datetime.now(dt.timezone.utc)
    candidate = now.replace(hour=hour_utc, minute=0, second=0, microsecond=0)
    if (candidate - now).total_seconds() < min_lead_seconds:
        candidate += dt.timedelta(days=1)
    return candidate.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_publish_md(path):
    text = open(path, encoding="utf-8").read()
    title_m = re.search(r"^- \*\*Title:\*\*\s*(.+)$", text, re.M)
    if not title_m:
        raise ValueError(f"Missing '- **Title:**' in {path}")
    title = title_m.group(1).strip().strip("`").strip()

    desc_m = re.search(r"^## Description\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not desc_m:
        raise ValueError(f"Missing '## Description' section in {path}")
    description = desc_m.group(1).strip()

    settings_m = re.search(r"^## Upload Settings\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    settings = settings_m.group(1) if settings_m else text

    def get_setting(label):
        m = re.search(rf"^- \*\*{re.escape(label)}:\*\*\s*(.+)$", settings, re.M)
        return m.group(1).strip() if m else ""

    raw_tags = get_setting("Tags")
    tags = []
    total_tag_chars = 0
    for t in [x.strip() for x in raw_tags.split(",") if x.strip()]:
        cost = len(t) + (2 if " " in t else 0) + (1 if tags else 0)
        if total_tag_chars + cost <= 500:
            tags.append(t)
            total_tag_chars += cost

    raw_cat = get_setting("Category")
    if raw_cat.isdigit():
        category_id = raw_cat
    else:
        category_id = CATEGORY_MAP.get(raw_cat.lower(), "19")

    raw_ai = get_setting("AI Disclosure").lower()
    contains_synthetic = raw_ai.startswith("yes") or raw_ai == "true"

    raw_kids = get_setting("Made for Kids").lower()
    made_for_kids = raw_kids.startswith("yes") or raw_kids == "true"

    raw_lang = get_setting("Language").lower()
    lang = LANG_MAP.get(raw_lang, raw_lang[:2] if raw_lang else "en")

    return {
        "title": title,
        "description": description,
        "tags": tags,
        "categoryId": category_id,
        "containsSyntheticMedia": contains_synthetic,
        "selfDeclaredMadeForKids": made_for_kids,
        "defaultLanguage": lang,
        "defaultAudioLanguage": lang,
    }


def cmd_status(args):
    hdr = api_headers(get_access_token(args.channel))
    ch = requests.get(
        f"{YT_API}/channels",
        headers=hdr,
        params={"part": "snippet,statistics,contentDetails", "mine": "true"},
        timeout=20,
    )
    ch.raise_for_status()
    items = ch.json().get("items", [])
    if not items:
        print("No channel returned for authorized account.")
        return
    c = items[0]
    sn, st = c["snippet"], c["statistics"]
    uploads_pl = c["contentDetails"]["relatedPlaylists"]["uploads"]
    print(f"Channel: {sn['title']} ({sn.get('customUrl')}) | ID={c['id']} | Subs={st.get('subscriberCount')} | Views={st.get('viewCount')} | Videos={st.get('videoCount')}")

    pl = requests.get(
        f"{YT_API}/playlistItems",
        headers=hdr,
        params={"part": "contentDetails", "playlistId": uploads_pl, "maxResults": args.limit},
        timeout=20,
    )
    pl.raise_for_status()
    vids = [x["contentDetails"]["videoId"] for x in pl.json().get("items", [])]
    if not vids:
        print("No uploads found.")
        return

    vd = requests.get(
        f"{YT_API}/videos",
        headers=hdr,
        params={"part": "snippet,status,statistics,contentDetails", "id": ",".join(vids)},
        timeout=20,
    )
    vd.raise_for_status()
    print(f"\nLatest {len(vd.json().get('items', []))} videos:")
    for v in vd.json().get("items", []):
        vsn, vst, vs, vc = v["snippet"], v["status"], v.get("statistics", {}), v["contentDetails"]
        print(
            f"- {v['id']} | priv={vst.get('privacyStatus')} pubAt={vst.get('publishAt')} | "
            f"AI={vst.get('containsSyntheticMedia')} kids={vst.get('selfDeclaredMadeForKids')} | "
            f"cat={vsn.get('categoryId')} tags={len(vsn.get('tags', []))} desc={len(vsn.get('description', ''))}c | "
            f"dur={vc.get('duration')} views={vs.get('viewCount')} | {vsn['title']}"
        )


def cmd_apply(args):
    meta = parse_publish_md(args.publish_md)
    hdr = api_headers(get_access_token(args.channel))

    cur_r = requests.get(
        f"{YT_API}/videos",
        headers=hdr,
        params={"part": "snippet,status", "id": args.video_id},
        timeout=20,
    )
    cur_r.raise_for_status()
    cur_items = cur_r.json().get("items", [])
    if not cur_items:
        raise RuntimeError(f"Video {args.video_id} not found on authorized channel.")
    cur = cur_items[0]
    cur_status = cur.get("status", {})

    new_status = {
        "privacyStatus": cur_status.get("privacyStatus", "private"),
        "selfDeclaredMadeForKids": meta["selfDeclaredMadeForKids"],
        "containsSyntheticMedia": meta["containsSyntheticMedia"],
        "license": cur_status.get("license", "youtube"),
        "embeddable": cur_status.get("embeddable", True),
        "publicStatsViewable": cur_status.get("publicStatsViewable", True),
    }
    if args.next_slot:
        new_status["privacyStatus"] = "private"
        new_status["publishAt"] = next_slot_utc(hour_utc=getattr(args, "slot_hour_utc", 23))
    elif args.schedule:
        new_status["privacyStatus"] = "private"
        new_status["publishAt"] = args.schedule
    elif cur_status.get("publishAt") and new_status["privacyStatus"] == "private":
        new_status["publishAt"] = cur_status["publishAt"]

    payload = {
        "id": args.video_id,
        "snippet": {
            "title": meta["title"],
            "description": meta["description"],
            "tags": meta["tags"],
            "categoryId": meta["categoryId"],
            "defaultLanguage": meta["defaultLanguage"],
            "defaultAudioLanguage": meta["defaultAudioLanguage"],
        },
        "status": new_status,
    }

    if args.dry_run:
        print("=== DRY RUN PAYLOAD ===")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    upd = requests.put(
        f"{YT_API}/videos",
        headers={**hdr, "Content-Type": "application/json"},
        params={"part": "snippet,status"},
        json=payload,
        timeout=30,
    )
    print("PUT videos.update HTTP:", upd.status_code)
    if upd.status_code != 200:
        print("Error:", upd.text[:800])
        sys.exit(1)
    uresp = upd.json()
    print("Update response status:", json.dumps(uresp.get("status", {}), ensure_ascii=False))

    if args.thumbnail:
        ext = os.path.splitext(args.thumbnail)[1].lower()
        mime = "image/png" if ext == ".png" else "image/jpeg"
        with open(args.thumbnail, "rb") as tf:
            tr = requests.post(
                f"{YT_UPLOAD}/thumbnails/set",
                headers={**hdr, "Content-Type": mime},
                params={"videoId": args.video_id},
                data=tf.read(),
                timeout=30,
            )
        print("POST thumbnails.set HTTP:", tr.status_code)
        if tr.status_code != 200:
            print("Thumbnail error:", tr.text[:400])
            sys.exit(1)

    import time
    time.sleep(4)
    chk = requests.get(
        f"{YT_API}/videos",
        headers=hdr,
        params={"part": "snippet,status", "id": args.video_id},
        timeout=20,
    )
    chk.raise_for_status()
    v = chk.json()["items"][0]
    if (meta["tags"] and not v["snippet"].get("tags")) or (meta["description"] and not v["snippet"].get("description")):
        upd2 = requests.put(
            f"{YT_API}/videos",
            headers={**hdr, "Content-Type": "application/json"},
            params={"part": "snippet"},
            json={"id": args.video_id, "snippet": payload["snippet"]},
            timeout=30,
        )
        upd2.raise_for_status()
        time.sleep(4)
        chk = requests.get(
            f"{YT_API}/videos",
            headers=hdr,
            params={"part": "snippet,status", "id": args.video_id},
            timeout=20,
        )
        chk.raise_for_status()
        v = chk.json()["items"][0]
    vsn, vst = v["snippet"], v["status"]
    print("\n=== VERIFIED READ-BACK ===")
    print("ID:", v["id"])
    print("Title:", vsn["title"])
    print("Desc chars:", len(vsn.get("description", "")))
    print("Desc head:", repr(vsn.get("description", "")[:120]))
    print("Desc tail:", repr(vsn.get("description", "")[-120:]))
    print(f"Tags ({len(vsn.get('tags', []))}):", vsn.get("tags", []))
    print(f"Category: {vsn.get('categoryId')} | Lang: {vsn.get('defaultLanguage')}/{vsn.get('defaultAudioLanguage')}")
    print("Status:", json.dumps(vst, ensure_ascii=False))
    print("Thumbnails:", list(vsn.get("thumbnails", {}).keys()))


def cmd_analytics(args):
    hdr = api_headers(get_access_token(args.channel))
    end_d = args.end or dt.date.today().isoformat()
    start_d = args.start or (dt.date.today() - dt.timedelta(days=28)).isoformat()

    ch = requests.get(f"{YT_API}/channels", headers=hdr, params={"part": "contentDetails", "mine": "true"}, timeout=20).json()
    uploads_pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl = requests.get(f"{YT_API}/playlistItems", headers=hdr, params={"part": "contentDetails", "playlistId": uploads_pl, "maxResults": 15}, timeout=20).json()
    vids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
    vinfo = {}
    if vids:
        vd = requests.get(f"{YT_API}/videos", headers=hdr, params={"part": "snippet,statistics,contentDetails,status", "id": ",".join(vids)}, timeout=20).json()
        for it in vd.get("items", []):
            vinfo[it["id"]] = it

    an = requests.get(
        YT_ANALYTICS,
        headers=hdr,
        params={
            "ids": "channel==MINE",
            "startDate": start_d,
            "endDate": end_d,
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained",
            "dimensions": "video",
            "sort": "-views",
            "maxResults": 25,
        },
        timeout=20,
    )
    if an.status_code != 200:
        raise RuntimeError(f"YouTube Analytics API error (HTTP {an.status_code}): {an.text[:400]}")
    ad = an.json()
    print(f"Analytics {start_d} .. {end_d}:")
    print(f"{'ID':12s} | {'PubViews':>8s} | {'AnViews':>7s} | {'WatchMin':>8s} | {'AVD(s)':>6s} | {'Avg%':>6s} | {'Likes':>5s} | {'Subs':>4s} | Title")
    print("-" * 110)
    seen = set()
    for row in ad.get("rows", []):
        vid, av, wm, avd, apct, likes, subs = row
        seen.add(vid)
        info = vinfo.get(vid, {})
        pub_v = info.get("statistics", {}).get("viewCount", "-")
        title = info.get("snippet", {}).get("title", "")[:45]
        print(f"{vid:12s} | {str(pub_v):>8s} | {av:>7} | {wm:>8} | {avd:>6} | {apct:>5.2f}% | {likes:>5} | {subs:>4} | {title}")
    for vid in vids:
        if vid not in seen:
            info = vinfo[vid]
            pub_v = info.get("statistics", {}).get("viewCount", "-")
            priv = info.get("status", {}).get("privacyStatus", "")
            title = info.get("snippet", {}).get("title", "")[:40]
            print(f"{vid:12s} | {str(pub_v):>8s} | {'0':>7s} | {'0':>8s} | {'0':>6s} | {'0.00%':>6s} | {'0':>5s} | {'0':>4s} | [{priv}] {title}")


def main():
    p = argparse.ArgumentParser(description="YouTube Data & Analytics CLI")
    p.add_argument(
        "--channel",
        default="",
        help="Optional channel alias to use YT_REFRESH_TOKEN_<CHANNEL> (also reads YT_CHANNEL env var)",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("status", help="List channel summary and latest uploads")
    ps.add_argument("--limit", type=int, default=10)
    ps.set_defaults(func=cmd_status)

    pa = sub.add_parser("apply", help="Update video metadata, AI disclosure, and schedule from publish.md")
    pa.add_argument("video_id")
    pa.add_argument("publish_md")
    sched = pa.add_mutually_exclusive_group()
    sched.add_argument("--next-slot", action="store_true", help="Schedule for next daily UTC slot (default 23:00:00Z; override with --slot-hour-utc)")
    sched.add_argument("--schedule", help="Schedule ISO UTC timestamp, e.g. 2026-12-07T23:00:00Z")
    sched.add_argument("--keep-privacy", action="store_true", help="Keep current privacyStatus & publishAt")
    pa.add_argument("--slot-hour-utc", type=int, default=23, help="UTC hour (0-23) used by --next-slot (default: 23)")
    pa.add_argument("--thumbnail", help="Optional custom thumbnail JPEG/PNG path")
    pa.add_argument("--dry-run", action="store_true")
    pa.set_defaults(func=cmd_apply)

    pan = sub.add_parser("analytics", help="Pull YouTube Analytics report by video")
    pan.add_argument("--start", help="YYYY-MM-DD (default 28d ago)")
    pan.add_argument("--end", help="YYYY-MM-DD (default today)")
    pan.set_defaults(func=cmd_analytics)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
