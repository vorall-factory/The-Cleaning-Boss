"""Runs the Kerry channel by itself.

python -m engine.bot plan                    # writes the missing stories of the next day and a half and starts their videos
python -m engine.bot fetch 261225 3          # gets one written story ready for the studio (GitHub does this first)
python -m engine.bot finish 261225 3         # checks the finished video, then posts it (or only saves it in Drive, while posting is off)
python -m engine.bot sample 5 95             # story 5 of the list as a Short of 95 seconds, to watch in Drive, never posted
python -m engine.bot watch                   # is everything on time? emails the owner only if not

A Short's name is its day (YYMMDD) and its place in the day (1 to 10). One Short = one whole story. Everything the bot remembers is
in the Drive folder "Kerry": story_*.json = written, done_*.json = made and posted.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

import requests

from . import google_io, guard, review, season, stories, writer
from .show import CONFIG, out, short_lengths

NY = ZoneInfo(CONFIG["timezone"])
AHEAD = dt.timedelta(hours=CONFIG["posting"]["hours_ahead"])
NO_ROOM = dt.timedelta(minutes=55)                # YouTube said "no more uploads today": it is asked again after this long
TOO_LATE = dt.timedelta(minutes=20)              # a video needs this long on YouTube before it goes public
AFTER = 2.6                                      # the last picture stays this long after the last word
API = "https://api.github.com/repos/" + os.environ.get("GITHUB_REPOSITORY", "")


def now() -> dt.datetime:
    return dt.datetime.now(NY)


def first_moment() -> dt.datetime:
    """When posting begins: a day, or a day and an hour (New York time)."""
    start = CONFIG["posting"]["from"]
    return start.replace(tzinfo=NY) if isinstance(start, dt.datetime) else dt.datetime.combine(start, dt.time(0), NY)


def code(day: dt.date) -> str:
    return day.strftime("%y%m%d")


def slots(start: dt.datetime, end: dt.datetime) -> list[tuple[str, int, dt.datetime, int]]:
    """(day, place in the day, when it goes public, seconds) of every Short between two moments."""
    found, day = [], start.date()
    while day <= end.date():
        for i, (hm, seconds) in enumerate(zip(CONFIG["post_times"]["short"], short_lengths(day)), 1):
            at = dt.datetime.combine(day, dt.time.fromisoformat(hm), NY)
            if start <= at <= end:
                found.append((code(day), i, at, seconds))
        day += dt.timedelta(days=1)
    return found


class Memory:
    def __init__(self):
        self.drive = google_io.Drive()
        self.folder = self.drive.ensure_folder(CONFIG["show"].replace("'", ""), "root")
        self.names = {f["name"] for f in self.drive.list_files(self.folder)}

    def read(self, name: str):
        return self.drive.read_json(self.folder, name, None) if name in self.names else None

    def write(self, name: str, what) -> None:
        self.drive.write_json(self.folder, name, what)
        self.names.add(name)


def github(method: str, where: str, body: dict | None = None) -> dict:
    r = requests.request(method, API + where, json=body, timeout=60, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    r.raise_for_status()
    return r.json() if r.content else {}


def working() -> list[str]:
    """The Shorts GitHub is making right now, by name."""
    return [r["display_title"] for state in ("in_progress", "queued", "pending", "waiting")
            for r in github("GET", f"/actions/workflows/short.yml/runs?status={state}&per_page=50").get("workflow_runs", [])]


def write_story(memory: Memory, day: str, place: int, seconds: int) -> None:
    """The next story of the list, or one of its own after the list."""
    told, now_ = memory.read("told.json") or [], season.of(dt.datetime.strptime(day, "%y%m%d").date())       # only for how it looks outside (snow, flowers)
    k = stories.next_one([t["story"] for t in told], seconds, now_["name"])
    story = stories.number(k) or guard.new(writer.write(seconds, [f"{t['title']}: {t.get('idea', '')}" for t in told], len(told), now_), CONFIG["show"])
    story = story | {"n": k or 1000 + len(told), "look": now_["look"], "season": now_["name"]}
    if story["title"] in {t["title"] for t in told}:
        raise RuntimeError(f"there is already a video with this name: {story['title']}")
    memory.write(f"story_{day}_{place:02d}.json", story | {"day": day, "place": place, "seconds": seconds})
    memory.write("told.json", (told + [{"title": story["title"], "idea": story.get("idea", ""), "day": day, "place": place, "story": k}])[-2000:])
    print(f"[bot] story {story['n']} is ready: {story['title']}", flush=True)


def post_made(memory: Memory, day: str, place: int, at: dt.datetime, story: dict) -> None:
    """A Short that is already made and only waits in Drive: straight to YouTube."""
    folder = memory.folder if story.get("waiting") else memory.drive.ensure_folder(review.FOLDER, "root")
    file = next(f for f in memory.drive.list_files(folder) if f["name"] == story["made"])
    memory.drive.download(file["id"], out("made.mp4"))
    upload(memory, day, place, at, story, out("made.mp4"), story.get("lasts", 0))
    if story.get("waiting"):
        memory.drive.delete(file["id"])


def keep(memory: Memory, day: str, place: int, story: dict, file: str, seconds: int) -> None:
    """YouTube takes no more videos today. The finished Short waits in Drive, plan() uploads it when there is room again."""
    name = f"waiting_{day}_{place:02d}.mp4"
    memory.drive.upload_file(memory.folder, file, name, "video/mp4")
    memory.write(f"story_{day}_{place:02d}.json", story | {"made": name, "waiting": True, "lasts": seconds})
    memory.write("full.json", {"at": now().isoformat()})
    print(f"[bot] YouTube takes no more videos today: \"{story['title']}\" is finished and waits in Drive")


def full(memory: Memory) -> bool:
    """Did YouTube say no less than an hour ago?"""
    said = memory.read("full.json")
    return bool(said) and now() - dt.datetime.fromisoformat(said["at"]) < NO_ROOM


def upload(memory: Memory, day: str, place: int, at: dt.datetime, story: dict, file: str, seconds: int) -> None:
    at = max(at, now() + TOO_LATE)                                 # late: it goes out as soon as it can
    guard.lock(CONFIG)
    guard.words(*guard.said(story))
    yt = google_io.YouTube("YT_REFRESH_TOKEN")
    there = yt.video_at(at, 4)
    if there and there["title"] != story["title"]:                  # another Short is already at that minute
        there = None
    vid = there["id"] if there else yt.upload(file, {"title": story["title"], "description": describe(story)}, at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                              category_id="24", notify=False)
    memory.write(f"done_{day}_{place:02d}.json", {"title": story["title"], "video": vid, "at": at.isoformat(), "seconds": seconds})
    print(f"[bot] on YouTube: \"{story['title']}\" goes public {at:%a %b %d %I:%M %p}")


def move(memory: Memory, file: str, at: dt.datetime) -> None:
    """The posting times changed after this Short was uploaded: it goes to its new time."""
    done = memory.read(file) or {}
    if done.get("at") and abs(dt.datetime.fromisoformat(done["at"]) - at) > dt.timedelta(minutes=1) and dt.datetime.fromisoformat(done["at"]) > now():
        google_io.YouTube("YT_REFRESH_TOKEN").move(done["video"], at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        memory.write(file, done | {"at": at.isoformat()})
        print(f"[bot] moved: \"{done['title']}\" now goes public {at:%a %b %d %I:%M %p}")


def thumbnail(memory: Memory, day: str, place: int) -> None:
    """Its thumbnail goes on, as soon as YouTube is ready for it."""
    file, picture = f"done_{day}_{place:02d}.json", f"thumb_{day}_{place:02d}.jpg"
    if picture not in memory.names or (done := memory.read(file) or {}).get("thumb") or not done.get("video"):
        return
    try:
        memory.drive.download(next(f for f in memory.drive.list_files(memory.folder) if f["name"] == picture)["id"], out("thumb.jpg"))
        if google_io.YouTube("YT_REFRESH_TOKEN").thumbnail(done["video"], out("thumb.jpg")):
            memory.write(file, done | {"thumb": "set"})
            print(f"[bot] {day} {place:02d} has its thumbnail")
    except Exception as e:                                          # a thumbnail never stops the channel
        tries = done.get("thumb_tries", 0) + 1
        memory.write(file, done | {"thumb_tries": tries} | ({"thumb": "refused"} if tries >= 5 else {}))
        print(f"[bot] {day} {place:02d}: YouTube did not take the thumbnail ({str(e)[:200]})")


def tidy(memory: Memory) -> None:
    """Drive stays small, and a finished Short is never forgotten: one that waited for room on YouTube until its time was over goes out late."""
    days = {code(now().date() - dt.timedelta(days=k)) for k in range(-3, 12)}
    try:
        if any(re.fullmatch(r"thumb_\d{6}_\d\d\.jpg", n) and n[6:12] not in days for n in memory.names):
            for f in memory.drive.list_files(memory.folder):
                if re.fullmatch(r"thumb_\d{6}_\d\d\.jpg", f["name"]) and f["name"][6:12] not in days:
                    memory.drive.delete(f["id"])
                    memory.names.discard(f["name"])
        for n in sorted(x for x in memory.names if re.fullmatch(r"waiting_\d{6}_\d\d\.mp4", x)):
            day, place = n[8:14], int(n[15:17])
            at = next((a for d, p, a, _ in slots(now() - dt.timedelta(days=3), now() + TOO_LATE) if (d, p) == (day, place)), None)
            if at and not full(memory) and f"done_{day}_{place:02d}.json" not in memory.names and (story := memory.read(f"story_{day}_{place:02d}.json") or {}).get("waiting"):
                post_made(memory, day, place, at, story)
    except guard.Stop as e:                              # never posted, and the rest goes on
        print(e)
    except google_io.NoRoom:
        memory.write("full.json", {"at": now().isoformat()})
    except Exception as e:                                          # tidying up never stops the channel
        print(f"[bot] tidying up did not work this time: {type(e).__name__}: {str(e)[:200]}")


def call_long(memory: Memory) -> None:
    """GitHub sometimes forgets to start the long video at its time. Then this starts it: on its days, from 10 in the morning."""
    try:
        t = now()
        days = [str(x)[:3].lower() for x in CONFIG.get("long", {}).get("days", [])]
        if t.strftime("%a").lower() not in days or not 10 <= t.hour < 19 or f"long_{code(t.date())}.json" in memory.names:
            return
        runs = github("GET", "/actions/workflows/long.yml/runs?per_page=1").get("workflow_runs") or []
        if runs and (runs[0]["status"] != "completed" or t - dt.datetime.fromisoformat(runs[0]["created_at"].replace("Z", "+00:00")) < dt.timedelta(minutes=90)):
            return
        github("POST", "/actions/workflows/long.yml/dispatches", {"ref": "main", "inputs": {"what": "today"}})
        print("[bot] the long video of today is started")
    except Exception as e:                                          # this never stops the Shorts
        print(f"[bot] could not start the long video: {type(e).__name__}: {str(e)[:150]}")


def plan() -> int:
    guard.lock(CONFIG)
    memory = Memory()
    if not CONFIG["posting"]["active"]:
        print("[bot] posting is off in config.yaml: nothing to plan")
        return 0
    tidy(memory)
    call_long(memory)
    busy, failed, begun, started, no_room = working(), [], 0, now(), full(memory)
    start = max(now() + TOO_LATE, first_moment())
    for day, place, at, seconds in slots(start, now() + AHEAD):
        name = f"{day} {place:02d}"
        if f"done_{day}_{place:02d}.json" in memory.names:
            move(memory, f"done_{day}_{place:02d}.json", at)
            thumbnail(memory, day, place)
            continue
        if any(b.endswith(f" {day} {place}") for b in busy):       # GitHub calls it "Short 261225 6"
            continue
        if f"story_{day}_{place:02d}.json" not in memory.names:
            if at - now() < dt.timedelta(minutes=75):              # no time left to write and draw it
                continue
            if now() - started > dt.timedelta(minutes=60):          # enough for this hour, the next run goes on
                break
            try:
                write_story(memory, day, place, seconds)
            except RuntimeError as e:
                print(f"[bot] {name}: {e}")
                failed.append(name)
                if len(failed) >= 2:                               # Gemini is out of free room: the next run goes on
                    break
                continue
        if (story := memory.read(f"story_{day}_{place:02d}.json")).get("made"):
            if not no_room:
                try:
                    post_made(memory, day, place, at, story)
                except guard.Stop as e:                              # never posted, and the rest goes on
                    print(e)
                except google_io.NoRoom:
                    no_room = True
                    memory.write("full.json", {"at": now().isoformat()})
                    print("[bot] YouTube takes no more videos today: the finished Shorts wait in Drive")
            continue
        tries = memory.read("attempts.json") or {}
        name = f"{day}_{place:02d}"
        if tries.get(name, 0) == 3 and at - now() > dt.timedelta(minutes=75):      # it failed 3 times: a new story instead, once
            try:
                write_story(memory, day, place, seconds)
                tries[name] = 10
            except RuntimeError as e:
                print(f"[bot] {name}: {e}")
                failed.append(name)
                continue
        if tries.get(name, 0) in range(3, 10) or tries.get(name, 0) >= 13:            # nothing helps: this one is skipped, the rest goes on
            continue
        if len(busy) + begun < CONFIG["posting"]["at_once"]:
            github("POST", "/actions/workflows/short.yml/dispatches", {"ref": "main", "inputs": {"day": day, "place": str(place)}})
            print(f"[bot] {day} {place:02d}: started, goes public {at:%a %I:%M %p}")
            begun += 1
            memory.write("attempts.json", {k: v for k, v in tries.items() if k >= code(now().date() - dt.timedelta(days=2))} | {name: tries.get(name, 0) + 1})
    print(f"[bot] {begun} videos started, {len(busy)} were already being made, {len(failed)} stories failed")
    return 0


def fetch(day: str, place: int) -> int:
    save_story(Memory().read(f"story_{day}_{place:02d}.json"), f"{day}_{place}")
    return 0


def save_story(story: dict, name: str) -> None:
    with open(out(f"{name}_story.json"), "w", encoding="utf-8") as f:
        json.dump(story, f, ensure_ascii=False)
    print(f"[bot] {story['title']}")


def describe(story: dict) -> str:
    """What it is about, without the secret."""
    return f"{story.get('idea', '').strip()}\n\nWhose mind should Kerry read next? 👇\n\n#shorts #funny #animation"


def finish(day: str, place: int) -> int:
    """The video is made. Check it, post it at its time, remember it."""
    name = f"{day}_{place}"
    story, file, picture = json.load(open(out(f"{name}_story.json"), encoding="utf-8")), out(f"{name}.mp4"), out(f"{name}_thumb.jpg")
    seconds = json.load(open(out(f"{name}_lines.json")))[-1]["end"] + AFTER
    bad = review.problems(file, "short", seconds)
    for b in bad:
        print("[review] PROBLEM:", b)
    if any(w in b for b in bad for w in ("damaged", "no sound", "is not", "too long", "stretched")):
        raise SystemExit("[bot] this video is not good enough to post")
    if story.get("sample") or not CONFIG["posting"]["active"]:
        review.save(file, f"{story['title']}.mp4")
        if os.path.exists(picture):
            review.save(picture, f"{story['title']} - thumbnail.jpg")
        return 0
    start = dt.datetime.strptime(day, "%y%m%d").replace(tzinfo=NY)
    at = next(a for d, p, a, _ in slots(start, start + dt.timedelta(days=1)) if (d, p) == (day, place))
    memory = Memory()
    if os.path.exists(picture):
        memory.drive.upload_file(memory.folder, picture, f"thumb_{day}_{place:02d}.jpg", "image/jpeg")
    try:
        upload(memory, day, place, at, story, file, round(seconds))
    except google_io.NoRoom:
        keep(memory, day, place, story, file, round(seconds))
    return 0


def sample(n: int, seconds: int) -> int:
    """Story n of the list (a number that is not there: its own idea) as a Short to watch in Drive. It is never posted."""
    now_ = season.of(now().date())
    story = (stories.number(n) or writer.write(seconds, [], n, now_)) | {"sample": True, "n": n, "look": now_["look"]}
    save_story(story, "sample_1")
    print("[sample] " + json.dumps(story, ensure_ascii=False))
    return 0


def watch() -> int:
    """Are the next Shorts ready? The owner gets an email only when something is wrong."""
    if not CONFIG["posting"]["active"]:
        return 0
    memory = Memory()
    soon = [f"{d} {p:02d}" for d, p, at, _ in slots(max(now(), first_moment()), now() + dt.timedelta(hours=4)) if f"done_{d}_{p:02d}.json" not in memory.names]
    print(f"[watch] next 4 hours: {'all ready' if not soon else 'not ready yet: ' + ', '.join(soon)}")
    out_now = [n for n in (f"done_{d}_{p:02d}.json" for d, p, _, _ in slots(now() - dt.timedelta(hours=14), now() - dt.timedelta(minutes=10))) if n in memory.names]
    if out_now:
        yt = google_io.YouTube("YT_REFRESH_TOKEN")
        public = sum(yt.status(memory.read(n)["video"]).get("privacyStatus") == "public" for n in out_now)
        print(f"[watch] last 14 hours: {public} of {len(out_now)} Shorts are public")
    today = memory.read("watch.json") or {}
    if soon and today.get("told") != code(now().date()):
        google_io.send_email(CONFIG["posting"]["email"], "Kerry: a Short is late",
                             f"<p>Not ready yet for the next 4 hours: {len(soon)}. The bot keeps trying by itself.</p><p>{html.escape(', '.join(soon))}</p>")
        memory.write("watch.json", {"told": code(now().date())})
    return 0


if __name__ == "__main__":
    what, *more = sys.argv[1:]
    raise SystemExit({"plan": plan, "watch": watch, "fetch": lambda: fetch(more[0], int(more[1])), "finish": lambda: finish(more[0], int(more[1])),
                      "sample": lambda: sample(int(more[0]), int(more[1]))}[what]())
