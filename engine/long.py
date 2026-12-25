"""The long videos, 3 a week. OWNER RULE (Jimmy, Dec 24, 2026): a long video is several finished Shorts put together, different stories,
different worlds. Nothing is drawn again.

python -m engine.long            # if today is a day for a long video and it is not made yet: makes it and sets it on YouTube for its time
python -m engine.long try        # makes one now and only saves it in Drive to watch
python -m engine.long again      # a new title and picture for today's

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
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from . import bot, google_io, review
from .bot import NY, github, now
from .show import CONFIG, out

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
AT = CONFIG["post_times"].get("long", "14:30")
SHORTEST, LONGEST = (m * 60 for m in CONFIG["long"]["minutes"])
HOUR = 62 * 60
QUARTER = 14.5 * 60                                                # what YouTube takes from a channel that may not post more than 15 minutes
FF = review.FFMPEG


def choose(shorts: list[dict], longest: float = LONGEST) -> list[dict]:
    """Different stories, the most watched first. When they are not enough, the other parts of these stories come along, right after each other."""
    best, picked, total = sorted(shorts, key=lambda s: -s.get("views", 0)), [], 0
    for other_parts in (False, True):
        for s in best:
            if s in picked or total + s["seconds"] > longest or s["title"] in {p["title"] for p in picked} or not other_parts and s["story"] in {p["story"] for p in picked}:
                continue
            picked.append(s)
            total += s["seconds"]
    order = list(dict.fromkeys(p["story"] for p in picked))
    picked.sort(key=lambda s: (order.index(s["story"]), s["key"]))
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


SMALL = {"the", "a", "an", "this", "my", "our", "his", "her"}
WEAK = {"is", "the", "a", "an", "on", "of", "to", "in", "with", "and", "has", "for", "into", "my", "our", "at", "from", "are", "was", "it", "won't", "can't", "never", "every", "ate", "eats", "behind", "lives", "let", "lets", "runs", "becomes", "us", "me", "who", "that", "he's", "it's"}


def few(title: str) -> str:
    """Two or three words of a title, for the thumbnail."""
    q = re.sub(r"[^\w\s'’-]", " ", re.sub(r"#\w+", "", title)).lower().split()
    while len(q) > 2 and q[0] in SMALL:
        q = q[1:]
    n = 2
    while n < min(len(q), 5) and q[n - 1] in WEAK:
        n += 1
    while n > 2 and q[n - 1] in WEAK:
        n -= 1
    return " ".join(q[:n])


def poster(files: list[str], says: list[str], to: str, hour: bool = False) -> None:
    """OWNER RULE: four slanted pictures side by side, big faces, two or three words under each."""
    k, W, H, slant = 2, 1280, 720, 90
    sheet, edge = Image.new("RGB", (W * k, H * k), "white"), (W + slant) / len(files)
    for i, (f, say) in enumerate(zip(files, says)):
        left = i * edge
        shape = [(left, 0), (left + edge, 0), (left + edge - slant, H), (left - slant, H)]
        x0, x1 = max(0, left - slant), min(W, left + edge)            # only what is seen, so nobody is cut at the two ends
        im = ImageOps.fit(Image.open(f).convert("RGB"), (round((x1 - x0) * k), H * k), Image.LANCZOS, centering=(0.5, 0.36))
        im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.06)).enhance(1.15)
        mask = Image.new("L", sheet.size, 0)
        ImageDraw.Draw(mask).polygon([(x * k, y * k) for x, y in shape], fill=255)
        full = Image.new("RGB", sheet.size)
        full.paste(im, (round(x0 * k), 0))
        sheet.paste(full, (0, 0), mask)
    pen = ImageDraw.Draw(sheet)
    for i in range(1, len(files)):
        pen.line([(i * edge * k, -9), ((i * edge - slant) * k, H * k + 9)], fill="white", width=9 * k)

    def write(text: str, x: float, y: float, size: int, room: float, color="white") -> None:
        while True:
            font = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "Montserrat.ttf"), size * k)
            font.set_variation_by_axes([900])
            lines, line = [], ""
            for w in text.split():
                if line and font.getlength(f"{line} {w}") > room * k:
                    lines.append(line)
                    line = w
                else:
                    line = f"{line} {w}".strip()
            lines.append(line)
            if size < 24 or max(font.getlength(q) for q in lines) <= room * k and len(lines) <= 2:
                break
            size -= 2
        for j, q in enumerate(reversed(lines)):
            pen.text((x * k, (y - j * size * 1.02) * k), q, font=font, fill=color, anchor="ms", stroke_width=round(size * k * 0.13), stroke_fill="black")

    for i, say in enumerate(says if not hour else []):
        left, right = max(0, i * edge - slant * 0.93), min(W, (i + 1) * edge - slant * 0.93)
        write(say, (left + right) / 2, H - 34, 52, right - left - 30)
    if hour:
        write("1 HOUR", W / 2, H - 28, 150, W - 80, "#ffd21f")
    sheet.resize((W, H), Image.LANCZOS).save(to, quality=92)


def picture(memory, picked: list[dict], to: str, hour: bool = False) -> bool:
    have = {f["name"]: f["id"] for f in memory.drive.list_files(memory.folder)}
    files, says, seen = [], [], set()
    for s in [*{p["story"]: p for p in reversed(picked)}.values()][::-1] + picked:           # different stories first
        if s["key"] not in seen and (n := f"thumb_{s['day']}_{s['place']:02d}.jpg") in have and len(files) < 4:
            seen.add(s["key"])
            files.append(out(f"t{len(files)}.jpg"))
            says.append(few(s["title"]))
            memory.drive.download(have[n], files[-1])
    if len(files) < 3:
        return False
    poster(files, says, to, hour)
    return True


def words(picked: list[dict], starts: list[float], number: int = 1, long_: float = 0) -> dict:
    """Title, description and chapters. OWNER RULE: the title has "In This World" or "In This Town" in it, and a number."""
    clean = lambda t: re.sub(r"\s+", " ", re.sub(r"#\w+", "", t)).strip()
    title = f"{'1 HOUR ' if long_ >= 58 * 60 else ''}{CONFIG['long']['title']} #{number}"
    start = re.match(r"In This \w+", CONFIG["long"]["title"])[0]
    clock = lambda t: (f"{int(t) // 3600}:{int(t) // 60 % 60:02d}:{int(t) % 60:02d}" if t >= 3600 else f"{int(t) // 60}:{int(t) % 60:02d}")
    return {"title": title, "description": f"{start}, nothing is normal. {len(picked)} funny animated stories in one video. Which one is your favorite?\n\n" + "\n".join(f"{clock(t)} {clean(s['title'])}" for s, t in zip(picked, starts)) + "\n\nNew stories every day."}


def number(memory) -> int:
    today = f"long_{now():%y%m%d}.json"
    return 1 + len([n for n in memory.names if re.fullmatch(r"long_\d{6}\.json", n) and n < today])


def room(memory) -> float:
    """How long it may be: 30 minutes, from the 7th one on an hour, and never more than YouTube takes from this channel."""
    try:
        said = google_io.YouTube("YT_REFRESH_TOKEN").svc.channels().list(part="status", mine=True).execute(num_retries=3)["items"][0]["status"].get("longUploadsStatus", "")
    except Exception as e:
        said = f"unknown ({type(e).__name__})"
    print(f"[long] videos over 15 minutes: {said}")
    if said in ("disallowed", "eligible"):
        return QUARTER
    return HOUR if number(memory) >= CONFIG["long"].get("hour_from", 7) else LONGEST


def again() -> int:
    """New title and picture for today's long video, which is already on YouTube."""
    memory, name = bot.Memory(), f"long_{now():%y%m%d}.json"
    done = memory.read(name)
    if not done:
        print("[long] there is none today")
        return 0
    picked = []
    for key in (memory.read("long_used.json") or [])[-len(done["stories"]):]:
        d, day, place = memory.read(key), key[5:11], int(key[12:14])
        told = memory.read(f"story_{day}_{place:02d}.json") or {}
        picked.append({"key": key, "day": day, "place": place, "title": d["title"], "story": f"{told.get('story') or told.get('number') or told.get('n') or key}"})
    yt, title = google_io.YouTube("YT_REFRESH_TOKEN"), words(picked, [0] * len(picked), number(memory), done["seconds"])["title"]
    yt.rename(done["video"], title)
    has = picture(memory, picked, out("long.jpg")) and yt.thumbnail(done["video"], out("long.jpg"))
    memory.write(name, done | {"title": title} | ({"thumb": "set"} if has else {}))
    review.save(out("long.jpg"), f"LONG - {title} - thumbnail.jpg")
    print(f"[long] it is called now: {title}" + (", and it has its new picture" if has else ", the picture did not work"))
    return 0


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
    found, files, longest = ready(memory), {}, room(memory)
    while True:                                                    # a Short whose file is gone is left out, and another one is taken
        picked = choose(found, longest)
        gone = [s for s in picked if s["key"] not in files and not files.setdefault(s["key"], fetch(s))]
        if not gone:
            break
        found = [s for s in found if s not in gone]
    if not picked:
        print(f"[long] {len(found)} Shorts are ready, {sum(f['seconds'] for f in found) / 60:.1f} minutes, that is not enough for {SHORTEST // 60} yet")
        return 0
    file = out("long.mp4")
    starts = join([files[s["key"]] for s in picked], file)
    long_ = seconds(file)
    text = words(picked, starts, number(memory), long_)
    print(f"[long] {text['title']}: {len(picked)} stories, {long_ / 60:.1f} minutes")
    if bad := [b for b in review.problems(file, "long", long_) if any(w in b for w in ("damaged", "no sound", "is not", "stretched"))]:
        raise SystemExit(f"[long] not good enough to post: {bad}")
    has = picture(memory, picked, out("long.jpg"), long_ >= 58 * 60)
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
    raise SystemExit(again() if "again" in sys.argv[1:] else main("try" in sys.argv[1:]))
