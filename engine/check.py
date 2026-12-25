"""Which secrets are saved, do the Gemini keys answer, and which YouTube channel would we post to? Never prints a key."""
import datetime as dt
import os

import requests

from . import gemini, google_io

for name in (*gemini.KEY_SECRETS, "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "YT_REFRESH_TOKEN", "DRIVE_REFRESH_TOKEN"):
    print(f"[check] {name}: {'saved' if os.environ.get(name, '').strip() else 'NOT SAVED YET'}")


def login(secret: str) -> dict:
    """A one-hour pass from a saved login, or the reason Google refused it."""
    return requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["GOOGLE_CLIENT_ID"].strip(), "client_secret": os.environ["GOOGLE_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ[secret].strip(), "grant_type": "refresh_token"}).json()


def ask(pass_: dict, address: str, **params) -> dict:
    return requests.get(f"https://www.googleapis.com/{address}", timeout=30, params=params,
                        headers={"Authorization": f"Bearer {pass_['access_token']}"}).json()


def channel() -> str:
    """The name of the channel the YouTube login belongs to. Only reads."""
    p = login("YT_REFRESH_TOKEN")
    if "access_token" not in p:
        return f"login refused: {p.get('error')} {p.get('error_description', '')}"
    found = ask(p, "youtube/v3/channels", part="snippet,statistics,status", mine="true")
    if not found.get("items"):
        return f"no channel: {found.get('error', {}).get('message', 'this account has none')}"
    c = found["items"][0]
    return (f"works, posts to \"{c['snippet']['title']}\" {c['snippet'].get('customUrl', '')}, {c['statistics']['videoCount']} videos, "
            f"over 15 minutes: {c['status'].get('longUploadsStatus')}, may upload: {'youtube.upload' in p.get('scope', '')}")


def drive() -> str:
    """Only reads. The log is public, so it says the company's name and never the address."""
    p = login("DRIVE_REFRESH_TOKEN")
    if "access_token" not in p:
        return f"login refused: {p.get('error')} {p.get('error_description', '')}"
    about = ask(p, "drive/v3/about", fields="user(emailAddress),storageQuota(limit,usage)")
    if "user" not in about:
        return f"no Drive: {about.get('error', {}).get('message', '')}"
    room = about["storageQuota"]
    free = f"{(int(room['limit']) - int(room['usage'])) / 1e9:.0f} GB free" if room.get("limit") else "no size limit"
    return (f"works, {free}, the Vorall account: {about['user']['emailAddress'].endswith('@voralltech.com')}, "
            f"may send email: {'gmail.send' in p.get('scope', '')}")


def lasts(secret: str) -> str:
    """A login of a Google project that is still "in testing" stops after 7 days. Google says so when it is used."""
    p = login(secret)
    return "" if "refresh_token_expires_in" not in p else f", BUT THIS LOGIN STOPS IN {int(p['refresh_token_expires_in']) / 86400:.1f} DAYS (the Google project is still in testing)"


for name, secret, test in (("YouTube", "YT_REFRESH_TOKEN", channel), ("Drive", "DRIVE_REFRESH_TOKEN", drive)):
    if os.environ.get(secret, "").strip():
        print(f"[check] {name}: {test()}{lasts(secret)}")
for name, test in (("The bot's Drive folder", lambda: f"works, {len(__import__('engine.bot', fromlist=['x']).Memory().names)} notes in it"),
                   ("The bot's YouTube", lambda: "works, it can see the channel and what is scheduled" if google_io.YouTube("YT_REFRESH_TOKEN").channel() and google_io.YouTube("YT_REFRESH_TOKEN").video_at(dt.datetime.now(dt.timezone.utc)) is None else "?")):
    try:
        print(f"[check] {name}: {test()}")
    except Exception as e:
        print(f"[check] {name}: PROBLEM {type(e).__name__}: {str(e)[:200]}")
results = gemini.test_keys()
for name, result in results:
    print(f"[check] {name}: {result}")
raise SystemExit(0 if results and all(r.startswith("works") for _, r in results) else 1)
