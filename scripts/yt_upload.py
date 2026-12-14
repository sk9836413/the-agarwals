"""Upload a video to YouTube with the Data API (resumable upload, stdlib only).

Needs env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Usage: python scripts/yt_upload.py <video.mp4> <meta.json>
meta.json: {"title": ..., "description": ..., "tags": [...], "privacy": "public"|"private", "publishAt": optional ISO time}
Always marks the video as altered/synthetic content (AI characters and voices) and not made for kids.
"""
import json, os, sys, urllib.parse, urllib.request


def token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", data) as r:
        return json.load(r)["access_token"]


def main(video, meta_path):
    meta = json.load(open(meta_path, encoding="utf-8"))
    status = {"privacyStatus": meta.get("privacy", "public"), "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    if meta.get("publishAt"):
        status.update(privacyStatus="private", publishAt=meta["publishAt"])
    body = {"snippet": {"title": meta["title"][:100], "description": meta["description"][:4900],
                        "tags": meta.get("tags", []), "categoryId": "23", "defaultLanguage": "hi"},
            "status": status}
    at = token(); size = os.path.getsize(video)
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    with urllib.request.urlopen(req) as r:
        loc = r.headers["Location"]
    with open(video, "rb") as f:
        up = urllib.request.Request(loc, data=f.read(), method="PUT",
                                    headers={"Authorization": f"Bearer {at}", "Content-Type": "video/mp4"})
    with urllib.request.urlopen(up) as r:
        vid = json.load(r)["id"]
    print("uploaded https://youtube.com/shorts/" + vid)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        open(out, "a").write(f"video_id={vid}\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
