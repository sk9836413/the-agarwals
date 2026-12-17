#!/usr/bin/env python3
"""Stats now for The Agarwals YouTube channel: counts only (this repo is public).

Prints a Markdown report between "=== STATS BEGIN" and "=== STATS END" and appends it to the run summary:
channel totals, the latest uploads (views, likes, comments), and daily views / watch time / subscribers when
the refresh token also has the yt-analytics.readonly scope (otherwise that table is skipped with a note).
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Never prints a token.
"""
import datetime as dt
import json
import os
import urllib.error
import urllib.parse
import urllib.request


def token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", data) as r:
        return json.load(r)["access_token"]


def get(url, at, **params):
    req = urllib.request.Request(f"{url}?{urllib.parse.urlencode(params)}", headers={"Authorization": f"Bearer {at}"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def main():
    at = token()
    yt = "https://www.googleapis.com/youtube/v3"
    ch = get(f"{yt}/channels", at, part="statistics,contentDetails,snippet", mine="true")["items"][0]
    st = ch["statistics"]
    out = [f"## The Agarwals stats now ({dt.datetime.utcnow():%Y-%m-%d %H:%M} UTC)", "",
           "| Subscribers | Total views | Videos |", "| ---: | ---: | ---: |",
           f"| {st.get('subscriberCount', '?')} | {st.get('viewCount', 0)} | {st.get('videoCount', 0)} |", ""]

    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items = get(f"{yt}/playlistItems", at, part="contentDetails", playlistId=uploads, maxResults=25).get("items", [])
    ids = [i["contentDetails"]["videoId"] for i in items]
    if ids:
        vids = get(f"{yt}/videos", at, part="snippet,statistics,status,contentDetails", id=",".join(ids)).get("items", [])
        vids.sort(key=lambda v: v["snippet"]["publishedAt"], reverse=True)
        out += ["**Latest uploads**", "", "| Published (UTC) | Status | Views | Likes | Comments | Title |",
                "| --- | --- | ---: | ---: | ---: | --- |"]
        for v in vids:
            s = v["statistics"]
            title = v["snippet"]["title"].replace("|", "\\|")[:70]
            out.append(f"| {v['snippet']['publishedAt'][:16].replace('T', ' ')} | {v['status']['privacyStatus']} | "
                       f"{s.get('viewCount', 0)} | {s.get('likeCount', 0)} | {s.get('commentCount', 0)} | {title} |")
        out.append("")

    end = dt.date.today()
    try:
        rep = get("https://youtubeanalytics.googleapis.com/v2/reports", at, ids="channel==MINE",
                  startDate=str(end - dt.timedelta(days=13)), endDate=str(end), dimensions="day", sort="day",
                  metrics="views,estimatedMinutesWatched,subscribersGained,subscribersLost")
        rows = rep.get("rows") or []
        out += ["**Per day (YouTube Analytics; lags 2-3 days)**", "", "| Date | Views | Watch minutes | Subs + | Subs - |",
                "| --- | ---: | ---: | ---: | ---: |"] + [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in rows]
        if not rows:
            out.append("| (no rows yet) | | | | |")
    except urllib.error.HTTPError as e:
        out.append(f"Per-day analytics unavailable (HTTP {e.code}): the refresh token needs the "
                   "yt-analytics.readonly scope (re-run scripts/get_refresh_token.py, then update YT_REFRESH_TOKEN).")

    report = "\n".join(out)
    print("=== STATS BEGIN")
    print(report)
    print("=== STATS END")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(report + "\n")


if __name__ == "__main__":
    main()
