"""Upload a video straight to the Kiwie YouTube channel (YouTube Data API v3).

One-time setup: put the Google Cloud OAuth "Desktop app" client file next to this script as
client_secret.json, then run:   py -3.12 youtube_upload.py auth
(a browser opens: sign in and pick the Kiwie channel). token.json is saved here afterwards.

Upload:
  py -3.12 youtube_upload.py upload <video.mp4> --title "..." [--description "..."] [--tags a,b,c]
        [--privacy public|unlisted|private] [--category 20] [--thumbnail img.jpg] [--made-for-kids]
Prints the video URL. Vertical videos <= 3 min are uploaded as Shorts (#Shorts is added if missing).
Category 20 = Gaming, 24 = Entertainment, 23 = Comedy.
"""
import argparse, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SECRET, TOKEN = HERE / "client_secret.json", HERE / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
FFPROBE = r"C:\Users\Jayden . M\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffprobe.exe"


def creds():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.exists() else None
    if c and c.expired and c.refresh_token:
        try:
            c.refresh(Request())
        except Exception:
            c = None
    if not c or not c.valid:
        if not SECRET.exists():
            sys.exit(f"Missing {SECRET}. Do the one-time Google Cloud setup first (see SKILL.md).")
        flow = InstalledAppFlow.from_client_secrets_file(str(SECRET), SCOPES)
        c = flow.run_local_server(port=0, prompt="consent", open_browser=True)
    TOKEN.write_text(c.to_json())
    return c


def yt():
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=creds(), cache_discovery=False)


def channel(y):
    r = y.channels().list(part="snippet,statistics", mine=True).execute()
    it = (r.get("items") or [{}])[0]
    return it.get("id"), it.get("snippet", {}).get("title"), it.get("statistics", {}).get("subscriberCount")


def is_short(path):
    try:
        j = json.loads(subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                       "stream=width,height:format=duration", "-of", "json", str(path)],
                                      capture_output=True, text=True).stdout)
        s = j["streams"][0]
        return s["height"] > s["width"] and float(j["format"]["duration"]) <= 180
    except Exception:
        return False


def upload(a):
    from googleapiclient.http import MediaFileUpload
    y = yt()
    cid, ctitle, _ = channel(y)
    title, desc = a.title.strip(), (a.description or "").strip()
    if is_short(a.video) and "#shorts" not in (title + " " + desc).lower():
        desc = (desc + "\n\n#Shorts").strip()
    body = {
        "snippet": {"title": title[:100], "description": desc[:5000],
                    "tags": [t.strip() for t in (a.tags or "").split(",") if t.strip()],
                    "categoryId": str(a.category)},
        "status": {"privacyStatus": a.privacy, "selfDeclaredMadeForKids": bool(a.made_for_kids),
                   "containsSyntheticMedia": bool(a.ai)},
    }
    media = MediaFileUpload(str(a.video), chunksize=8 * 1024 * 1024, resumable=True)
    req = y.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=True)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"progress {int(status.progress() * 100)}%", flush=True)
    vid = resp["id"]
    if a.thumbnail:
        try:
            y.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(a.thumbnail))).execute()
        except Exception as e:
            print("thumbnail not set:", e)
    got = resp.get("status", {}).get("privacyStatus")
    print(f"CHANNEL {ctitle} ({cid})")
    print(f"URL https://youtu.be/{vid}")
    print(f"PRIVACY requested={a.privacy} actual={got}")
    if a.privacy == "public" and got != "public":
        print("WARNING: YouTube locked this upload to private (unverified API project). "
              "Submit the API audit form or publish via YouTube Studio/Metricool.")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth")
    u = sub.add_parser("upload")
    u.add_argument("video", type=Path)
    u.add_argument("--title", required=True)
    u.add_argument("--description", default="")
    u.add_argument("--tags", default="")
    u.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    u.add_argument("--category", default=20, type=int)
    u.add_argument("--thumbnail", type=Path)
    u.add_argument("--made-for-kids", action="store_true")
    u.add_argument("--ai", action="store_true", help="declare realistic AI-altered content")
    a = ap.parse_args()
    if a.cmd == "auth":
        cid, title, subs = channel(yt())
        print(f"AUTH OK: {title} ({cid}), {subs} subscribers")
    else:
        upload(a)


if __name__ == "__main__":
    main()
