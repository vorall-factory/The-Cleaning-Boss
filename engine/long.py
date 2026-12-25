"""The long videos, 3 a week. OWNER RULE (Jimmy, Dec 24, 2026): a long video is several finished Shorts put together, different stories,
different worlds. Nothing is drawn again.

python -m engine.long            # if today is a day for a long video and it is not made yet: makes it and sets it on YouTube for its time
python -m engine.long try        # makes one now and only saves it in Drive to watch

It takes the Shorts that are already public and that viewers liked best, each one only once ever. Their files are kept by GitHub for 7 days.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import zipfile

import requests

from . import bot, google_io, review
from .bot import NY, github, now
from .show import CONFIG, out

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
AT = CONFIG["post_times"].get("long", "14:30")
SHORTEST, LONGEST = (m * 60 for m in CONFIG["long"]["minutes"])
FF = review.FFMPEG


def choose(shorts: list[dict]) -> list[dict]:
    """8 to 10 minutes of different stories, the most watched first. Two parts of the same story only when there is nothing else."""
    best, picked, total = sorted(shorts, key=lambda s: -s.get("views", 0)), [], 0
    for s in best:
        if total + s["seconds"] <= LONGEST and s["title"] not in {p["title"] for p in picked} and s["story"] not in {p["story"] for p in picked}:
            picked.append(s)
            total += s["seconds"]
    for s in best:                                                 # a young channel: then another part of a story may come along, too
        if total < SHORTEST and total + s["seconds"] <= LONGEST and s["title"] not in {p["title"] for p in picked}:
            picked.append(s)
            total += s["seconds"]
    return picked if total >= SHORTEST else []


def ready(memory) -> list[dict]:
    """The Shorts that are public, not in a long video yet, and still kept by GitHub."""
    used, found = set(memory.read("long_used.json") or []), []
    for name in sorted(memory.names):
        if not (m := re.fullmatch(r"done_(\d{6})_(\d\d)\.json", name)) or name in used or dt.datetime.strptime(m[1], "%y%m%d").date() < now().date() - dt.timedelta(days=6):
            continue
        d = memory.read(name) or {}
        if d.get("video") and d.get("at") and dt.datetime.fromisoformat(d["at"]) < now() and d.get("seconds", 0) > 30:
            told = memory.read(f"story_{m[1]}_{m[2]}.json") or {}
            found.append({"key": name, "day": m[1], "place": int(m[2]), "title": d["title"], "video": d["video"], "seconds": d["seconds"], "story": f"{told.get('story') or told.get('number') or told.get('n') or name}"})
    svc = google_io.YouTube("YT_REFRESH_TOKEN").svc
    for i in range(0, len(found), 50):
        got = {v["id"]: v for v in svc.videos().list(part="statistics,status", id=",".join(f["video"] for f in found[i:i + 50])).execute(num_retries=3).get("items", [])}
        for f in found[i:i + 50]:
            v = got.get(f["video"], {})
            f["views"] = int(v.get("statistics", {}).get("viewCount", 0)) if v.get("status", {}).get("privacyStatus") == "public" else -1
    return [f for f in found if f["views"] >= 0]


def whole(file: str, want: float) -> bool:
    """Is this the finished Short, with its sound and its full length?"""
    said = subprocess.run([FF, "-hide_banner", "-i", file], capture_output=True, text=True).stderr
    return "Audio:" in said and "Duration: N/A" not in said and "Duration:" in said and seconds(file) > want * 0.85


def fetch(s: dict) -> str | None:
    """The finished file of a Short, from GitHub."""
    runs = github("GET", f"/actions/workflows/short.yml/runs?status=success&per_page=100&created=>={now().date() - dt.timedelta(days=8)}").get("workflow_runs", [])
    for r in runs:
        if r["display_title"] != f"Short {s['day']} {s['place']}":
            continue
        for a in github("GET", f"/actions/runs/{r['id']}/artifacts").get("artifacts", []):
            if a["name"] == "video" and not a["expired"]:
                z = zipfile.ZipFile(io.BytesIO(requests.get(a["archive_download_url"], timeout=600, headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}).content))
                file = out(f"part_{s['day']}_{s['place']:02d}.mp4")
                for name in sorted((n for n in z.namelist() if n.endswith(".mp4")), key=lambda n: -z.getinfo(n).file_size):   # single pieces without sound can lie next to it
                    with open(file, "wb") as f:
                        f.write(z.read(name))
                    if whole(file, s["seconds"]):
                        return file
    return None


def wide(file: str, to: str) -> None:
    """A Short in the middle of a wide picture, with itself, soft and dark, behind it."""
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", file, "-filter_complex",
                    "[0:v]split[a][b];[a]scale=320:-2,crop=320:180,boxblur=6:2,eq=brightness=-0.12:saturation=1.15,scale=1920:1080:flags=bilinear[back];"
                    "[b]scale=-2:1080:flags=lanczos[front];[back][front]overlay=(W-w)/2:0,setsar=1,fps=24,format=yuv420p[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", to], check=True)


def seconds(file: str) -> float:
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", subprocess.run([FF, "-hide_banner", "-i", file], capture_output=True, text=True).stderr)
    return int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3])


def join(files: list[str], to: str) -> list[float]:
    """One after the other. Gives back when each one starts."""
    parts, starts, t = [], [], 0.0
    for f in files:
        wide(f, f.replace(".mp4", "_wide.mp4"))
        parts.append(f.replace(".mp4", "_wide.mp4"))
        starts.append(t)
        t += seconds(parts[-1])
    with open(out("long.txt"), "w") as f:
        f.write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", out("long.txt"), "-c", "copy", "-movflags", "+faststart", to], check=True)
    return starts


def picture(memory, picked: list[dict], to: str) -> bool:
    """The thumbnail: three of its stories side by side."""
    have = {f["name"]: f["id"] for f in memory.drive.list_files(memory.folder)}
    files = []
    for s in picked:
        if (n := f"thumb_{s['day']}_{s['place']:02d}.jpg") in have and len(files) < 3:
            files.append(out(f"t{len(files)}.jpg"))
            memory.drive.download(have[n], files[-1])
    if len(files) < 3:
        return False
    cut = "".join(f"[{i}:v]scale=427:-2,crop=427:720:0:(ih-720)*0.4,setsar=1[p{i}];" for i in range(3))
    subprocess.run([FF, "-y", "-loglevel", "error", *(x for f in files for x in ("-i", f)), "-filter_complex", cut + "[p0][p1][p2]hstack=3,scale=1280:720,drawbox=x=422:y=0:w=9:h=720:color=white:t=fill,drawbox=x=849:y=0:w=9:h=720:color=white:t=fill", "-frames:v", "1", "-q:v", "2", to], check=True)
    return True


def words(picked: list[dict], starts: list[float]) -> dict:
    """Title, description and chapters."""
    clean = lambda t: re.sub(r"\s+", " ", re.sub(r"#\w+", "", t)).strip()
    first = clean(picked[0]["title"])
    title = f"{first} + {len(picked) - 1} More CRAZY Stories"
    clock = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"
    return {"title": title if len(title) <= 95 else f"{len(picked)} CRAZY Stories in One Video 🤯", "description": f"{len(picked)} different stories, one after the other. Which one is your favorite?\n\n" + "\n".join(f"{clock(t)} {clean(s['title'])}" for s, t in zip(picked, starts)) + "\n\nNew stories every day."}


def main(only_try: bool = False) -> int:
    today = now().date()
    at = dt.datetime.combine(today, dt.time.fromisoformat(AT), NY)
    if not only_try and (not CONFIG["posting"]["active"] or DAYS[today.weekday()] not in CONFIG["long"]["days"] or now() > at + dt.timedelta(hours=5)):
        print("[long] nothing to do today")
        return 0
    memory, name = bot.Memory(), f"long_{today:%y%m%d}.json"
    done = memory.read(name)
    if done and not only_try:
        if done.get("picture") and not done.get("thumb"):
            memory.drive.download(next(f["id"] for f in memory.drive.list_files(memory.folder) if f["name"] == done["picture"]), out("long.jpg"))
            if google_io.YouTube("YT_REFRESH_TOKEN").thumbnail(done["video"], out("long.jpg")):
                memory.write(name, done | {"thumb": "set"})
                print("[long] it has its thumbnail")
        print("[long] today's long video is already made")
        return 0
    found, files = ready(memory), {}
    while True:                                                    # a Short whose file is gone is left out, and another one is taken
        picked = choose(found)
        gone = [s for s in picked if s["key"] not in files and not files.setdefault(s["key"], fetch(s))]
        if not gone:
            break
        found = [s for s in found if s not in gone]
    if not picked:
        print(f"[long] {len(found)} Shorts are ready, {sum(f['seconds'] for f in found) / 60:.1f} minutes, that is not enough for {SHORTEST // 60} yet")
        return 0
    file = out("long.mp4")
    starts = join([files[s["key"]] for s in picked], file)
    text, long_ = words(picked, starts), seconds(file)
    print(f"[long] {text['title']}: {len(picked)} stories, {long_ / 60:.1f} minutes")
    if bad := [b for b in review.problems(file, "long", long_) if any(w in b for w in ("damaged", "no sound", "is not", "stretched"))]:
        raise SystemExit(f"[long] not good enough to post: {bad}")
    has = picture(memory, picked, out("long.jpg"))
    if only_try:
        review.save(file, f"LONG - {text['title']}.mp4")
        if has:
            review.save(out("long.jpg"), f"LONG - {text['title']} - thumbnail.jpg")
        return 0
    at = max(at, now() + bot.TOO_LATE)
    try:
        vid = google_io.YouTube("YT_REFRESH_TOKEN").upload(file, text, at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), category_id="24", notify=True)
    except google_io.NoRoom:
        print("[long] YouTube takes no more videos right now, the next run tries again")
        return 0
    if has:
        memory.drive.upload_file(memory.folder, out("long.jpg"), f"long_{today:%y%m%d}.jpg", "image/jpeg")
    memory.write(name, {"title": text["title"], "video": vid, "at": at.isoformat(), "seconds": round(long_), "stories": [s["title"] for s in picked]} | ({"picture": f"long_{today:%y%m%d}.jpg"} if has else {}))
    memory.write("long_used.json", ((memory.read("long_used.json") or []) + [s["key"] for s in picked])[-400:])
    print(f"[long] on YouTube, public {at:%a %I:%M %p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("try" in sys.argv[1:]))
