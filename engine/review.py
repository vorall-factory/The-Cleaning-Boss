"""Checks a finished video from end to end, and puts one in the owner's Drive to watch."""
import os
import re
import subprocess

import imageio_ffmpeg
import requests

from .show import CONFIG, SIZE, out

FOLDER = f"{CONFIG['show']} - to watch"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def problems(file: str, fmt: str, seconds: float) -> list[str]:
    """Everything wrong with the file, in plain words. An empty list is a good video."""
    said = subprocess.run([FFMPEG, "-hide_banner", "-xerror", "-i", file, "-vf", "blackdetect=d=0.15:pix_th=0.05,freezedetect=n=0.0002:d=2.5",
                           "-af", "silencedetect=n=-50dB:d=2,volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    text, bad = said.stderr, []
    if said.returncode:
        bad.append("the file is damaged")
    w, h = SIZE[fmt]
    if f"{w}x{h}" not in text:
        bad.append(f"the picture is not {w}x{h}")
    if re.search(r"SAR (?!1:1)\d", text):
        bad.append("the picture would be stretched")
    if "Audio:" not in text:
        bad.append("no sound")
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", text)
    length = int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0
    if abs(length - seconds) > 0.4:
        bad.append(f"it lasts {length:.1f} s and not {seconds:.1f} s")
    if fmt == "short" and length > 179:
        bad.append("too long for a Short")
    for name, words in (("black_start", "black picture"), ("freeze_start", "the picture stands still"), ("silence_start", "silence")):
        for at in re.findall(name + r"[:=] ?([\d.]+)", text):
            if float(at) < length - 3:
                bad.append(f"{words} at {float(at):.1f} s")
    loud = re.search(r"mean_volume: (-?[\d.]+)", text)
    if loud and not -22 < float(loud[1]) < -7:
        bad.append(f"the sound level is off ({loud[1]} dB)")
    print(f"[review] {length:.1f} s, {os.path.getsize(file) / 1e6:.0f} MB, sound {loud[1] if loud else '?'} dB")
    return bad


def save(file: str, title: str) -> None:
    """Into the Drive folder, in place of an older copy. The log is public, so it never says the address."""
    key = {k: os.environ[k].strip() for k in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "DRIVE_REFRESH_TOKEN")}
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": key["GOOGLE_CLIENT_ID"], "client_secret": key["GOOGLE_CLIENT_SECRET"],
        "refresh_token": key["DRIVE_REFRESH_TOKEN"], "grant_type": "refresh_token"}).json()
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r['access_token']}"
    api = "https://www.googleapis.com/drive/v3/files"

    def find(q: str) -> list[dict]:
        a = s.get(api, params={"q": q + " and trashed=false", "fields": "files(id)"}, timeout=30)
        a.raise_for_status()
        return a.json()["files"]
    quote = lambda t: t.replace("\\", "\\\\").replace("'", "\\'")
    folder = find(f"name='{quote(FOLDER)}' and mimeType='application/vnd.google-apps.folder'")
    folder = folder[0]["id"] if folder else s.post(api, json={"name": FOLDER, "mimeType": "application/vnd.google-apps.folder"}, timeout=30).json()["id"]
    old = find(f"name='{quote(title)}' and '{folder}' in parents")
    up = "https://www.googleapis.com/upload/drive/v3/files"
    start = (s.patch(f"{up}/{old[0]['id']}?uploadType=resumable", json={}, timeout=60) if old
             else s.post(f"{up}?uploadType=resumable", json={"name": title, "parents": [folder]}, timeout=60))
    start.raise_for_status()
    with open(file, "rb") as f:
        s.put(start.headers["Location"], data=f, headers={"Content-Type": "video/mp4"}, timeout=1200).raise_for_status()
    print(f"[review] saved in Drive: {FOLDER} / {title}")
