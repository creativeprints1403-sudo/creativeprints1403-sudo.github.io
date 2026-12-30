"""Minimal YouTube uploader for the finds channel (token + resumable upload).

Needs YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN (youtube.upload scope).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))


def token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    try:
        with urllib.request.urlopen("https://oauth2.googleapis.com/token", data, timeout=60) as r:
            return json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        sys.exit(f"Could not get a YouTube access token ({e.code}): {e.read().decode()[:300]}")


def video_bytes(src):
    if src.startswith("http"):
        with urllib.request.urlopen(src, timeout=120) as r:
            return r.read()
    return (ROOT / src).read_bytes()


def upload(access, entry):
    meta = {"snippet": {"title": entry["title"][:100], "description": entry.get("description", ""),
                        "tags": entry.get("tags", []), "categoryId": entry.get("category", "22")},
            "status": {"privacyStatus": entry.get("privacy", "public"), "selfDeclaredMadeForKids": bool(entry.get("made_for_kids", False))}}
    data = video_bytes(entry["video"])
    start = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(meta).encode(), method="POST",
        headers={"Authorization": f"Bearer {access}", "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))})
    with urllib.request.urlopen(start, timeout=60) as r:
        location = r.headers["Location"]
    put = urllib.request.Request(location, data=data, method="PUT",
                                 headers={"Content-Type": "video/mp4", "Content-Length": str(len(data))})
    with urllib.request.urlopen(put, timeout=600) as r:
        return json.load(r)
