"""The whole bot, with pretend Drive, YouTube, GitHub and Gemini: it plans, never posts twice and survives failures."""
import datetime as dt
import json

import pytest

import re

from engine import bot, director, season, stories, writer
from engine.show import CONFIG, out

REAL = writer.write
FILES, STARTED, POSTED, MAIL = {}, [], [], []


class Drive:
    def ensure_folder(self, name, parent): return name
    def list_files(self, f): return [{"name": n, "id": n} for n in FILES]
    def download(self, i, p): open(p, "w").close()
    def read_json(self, f, n, d): return json.loads(FILES[n]) if n in FILES else d
    def write_json(self, f, n, o): FILES[n] = json.dumps(o)
    def upload_file(self, f, p, n, m): FILES[n] = '"file"'
    def delete(self, i): FILES.pop(i)


class YouTube:
    full = False
    def __init__(self, env): pass
    def video_at(self, when, minutes=5): return next((v for v in POSTED if v["at"] == when), None)
    def upload(self, file, meta, when, **k):
        if YouTube.full:
            raise bot.google_io.NoRoom("full")
        POSTED.append({"id": f"v{len(POSTED)}", "title": meta["title"], "at": dt.datetime.fromisoformat(when.replace("Z", "+00:00"))})
        return POSTED[-1]["id"]
    def thumbnail(self, v, f): return True
    def move(self, vid, when): pass


@pytest.fixture(autouse=True)
def pretend(monkeypatch):
    for x in (FILES, STARTED, POSTED, MAIL):
        x.clear()
    YouTube.full = False
    monkeypatch.setitem(CONFIG, "posting", CONFIG["posting"] | {"active": True, "from": dt.date(2026, 12, 25)})
    monkeypatch.setattr(bot, "now", lambda: dt.datetime(2026, 12, 24, 20, 0, tzinfo=bot.NY))
    monkeypatch.setattr(bot.google_io, "Drive", Drive)
    monkeypatch.setattr(bot.google_io, "YouTube", YouTube)
    monkeypatch.setattr(bot.google_io, "send_email", lambda *a: MAIL.append(a))
    monkeypatch.setattr(bot, "working", lambda: [])
    monkeypatch.setattr(bot, "github", lambda m, w, b=None: STARTED.append((b["inputs"]["day"], int(b["inputs"]["place"]))) or {})
    monkeypatch.setattr(bot.review, "problems", lambda *a: [])
    calls = []
    monkeypatch.setattr(writer, "write", lambda seconds, done, seed, now: calls.append((seed, seconds)) or {"title": f"Its Own {seed} 😱", "idea": "x", "lines": [], "seconds": seconds})
    return calls


def finished(day, place):
    bot.fetch(day, place)
    json.dump([{"end": 92.0}], open(out(f"{day}_{place}_lines.json"), "w"))
    return bot.finish(day, place)


def test_a_day_is_written_one_story_each(pretend):
    bot.plan()
    assert STARTED == [("261225", p) for p in (1, 2, 3)], "3 at a time"
    told = json.loads(FILES["told.json"])
    assert len({t["title"] for t in told}) == 10 and 1 in [t["story"] for t in told]
    for t in told:                                          # a story that is already written goes where its length fits
        one = json.loads(FILES[f"story_261225_{t['place']:02d}.json"])
        assert one["seconds"] == bot.short_lengths(dt.date(2026, 12, 25))[t["place"] - 1]
    before = len(pretend)
    bot.plan()
    assert len(pretend) == before, "nothing is written twice"


def test_nothing_happens_while_posting_is_off(monkeypatch):
    monkeypatch.setitem(CONFIG, "posting", CONFIG["posting"] | {"active": False})
    bot.plan()
    assert not STARTED and not FILES


def test_posts_once_and_on_time():
    bot.plan()
    finished("261225", 5)
    finished("261225", 5)
    assert len(POSTED) == 1 and POSTED[0]["at"].astimezone(bot.NY) == dt.datetime(2026, 12, 25, 16, 0, tzinfo=bot.NY)
    assert POSTED[0]["title"] == json.loads(FILES["story_261225_05.json"])["title"]


def test_youtube_is_full_and_the_video_waits():
    bot.plan()
    YouTube.full = True
    finished("261225", 5)
    assert "waiting_261225_05.mp4" in FILES and "done_261225_05.json" not in FILES
    YouTube.full = False
    FILES.pop("full.json")
    bot.plan()
    assert "done_261225_05.json" in FILES and len(POSTED) == 1


def test_gemini_is_out_of_room(monkeypatch):
    def no(*a, **k): raise RuntimeError("Gemini did not answer")
    monkeypatch.setattr(writer, "write", no)
    monkeypatch.setattr(stories, "next_one", lambda used, seconds, season="": 0)
    assert bot.plan() == 0 and not STARTED, "it stops quietly and the next run tries again"


def test_owner_hears_when_it_is_late(monkeypatch):
    monkeypatch.setattr(bot, "now", lambda: dt.datetime(2026, 12, 25, 14, 0, tzinfo=bot.NY))
    bot.watch()
    bot.watch()
    assert len(MAIL) == 1


def test_every_written_story_fits_the_studio():
    flat = lambda x: re.sub(r"[^a-z0-9']", "", x.lower())
    for s in stories.STORIES:
        assert s["seconds"] in (95, 170) and s["title"] and s["idea"] and s["thumb"], s["file"]
        assert s["lines"][0]["say"].startswith("In this school,") and "kerry" in " ".join(l["say"] for l in s["lines"]).lower(), s["file"]
        for l in s["lines"]:
            assert 1 <= len(l["shots"]) <= 2
            for q in l["shots"]:
                assert q["view"] in director.VIEWS and q.get("thing", "duck") in director.THINGS, (s["file"], q)
                for w in q.get("who", []):
                    name, does, face = (w.split(":") + ["stand", "calm"][len(w.split(":")) - 1:])[:3]
                    assert (name in director.CAST or name in s["cast"] or name[0] == "x") and does in director.DOES and face in director.FACES, (s["file"], w)
                for key, allowed in (("fx", director.FX), ("time", director.TIMES), ("feel", director.FEELS), ("tmove", director.MOVES), ("tface", director.THING_FACES), ("place", director.PLACES)):
                    assert key not in q or q[key] in allowed, (s["file"], key, q[key])
                assert (q.get("thing") != "creature" or s.get("creature") == director.creature(s["creature"])) and ("word" not in q or flat(q["word"]) in [flat(w) for w in l["say"].split()]), (s["file"], q.get("word"), s.get("creature"))


def test_bad_pictures_are_repaired():
    """Whatever Gemini writes, every picture is one the studio can draw."""
    said = [{"say": f"Line {i} is said here now.", "shots": q} for i, q in enumerate([
        [{"view": "scene", "who": ["nobody:fly"]}], [{"view": "dragon"}, {"view": "huge"}], [], [{"view": "mind", "who": ["mia:point"], "thinks": "Oh no!"}], "x", [{"view": "thing", "thing": "spaceship", "who": "coach:hold", "time": "night"}], [{"view": "close"}]])]
    lines = [{"start": i * 4.0, "end": i * 4 + 3.0, "words": [["Line", i * 4.0], ["here", i * 4 + 2.0]]} for i in range(len(said))]
    film = director.build({"title": "x", "cast": {}, "lines": said}, lines)
    for a, b in zip(film["shots"], film["shots"][1:]):
        assert a["on"] * 4 + a.get("at", 0) < b["on"] * 4 + b.get("at", 0)
    for s in film["shots"]:
        assert s["view"] in director.VIEWS and all(w.split(":")[0] in director.CAST and w.split(":")[1] in director.DOES for w in s["who"])
        assert s["view"] not in director.NEEDS or s["thing"] in director.THINGS
    assert film["shots"][-1]["time"] == "night"


def test_the_words_are_checked():
    good = ["In this school, nobody whispers."] + [f"Kerry walks past locker number {i}." for i in range(40)]
    assert not writer.problems(good, writer.count(good))
    assert writer.problems(["Once upon a time."], 300) and writer.problems(good + ["The gun is here."], 240)
    assert writer.title('"The Big. Quiet" thing') == "The Big Quiet thing 👀"


def test_its_own_story_from_start_to_end(monkeypatch):
    said = ["In this school, nobody whispers."] + [f"Kerry walks past locker number {i}." for i in range(48)]
    monkeypatch.setattr(writer.gemini, "ask", lambda prompt, *a, **k: {"shots": ["mind kerry:read,mia:stand thinks=OH_NO ; close kerry:cry:sob word=locker"] * 49, "thumb": "thing=creature tface=evil"} if "THE STUDIO CAN SHOW" in prompt else {"title": "A Rule 🎄", "idea": "x", "creature": "pink gum, eyes=4, wings", "lines": said})
    monkeypatch.setattr(writer.gemini, "last_was_lite", lambda: False)
    one = REAL(95, [], 5, season.of(dt.date(2026, 12, 25)))
    assert one["title"] == "A Rule 🎄" and one["thumb"] == {"view": "poster", "thing": "creature", "tface": "evil"} and one["lines"][3]["shots"][1]["word"] == "locker" and one["creature"] == "pink gum eyes=4"


def test_the_school_looks_like_its_season():
    for i in range(800):
        assert season.of(dt.date(2026, 12, 1) + dt.timedelta(days=i))["look"] in season.LOOKS
    bot.plan()
    assert json.loads(FILES["story_261225_01.json"])["look"] == "christmas"


def test_drive_stays_small_and_nothing_is_forgotten():
    FILES["thumb_261201_01.jpg"] = FILES["thumb_261225_01.jpg"] = FILES["waiting_261224_09.mp4"] = '"file"'
    FILES["story_261224_09.json"] = json.dumps({"title": "Late One 😱", "idea": "x", "made": "waiting_261224_09.mp4", "waiting": True, "lasts": 95, "fixed": True})
    bot.tidy(bot.Memory())
    assert "thumb_261201_01.jpg" not in FILES and "thumb_261225_01.jpg" in FILES
    assert [p["title"] for p in POSTED] == ["Late One 😱"] and "waiting_261224_09.mp4" not in FILES and "done_261224_09.json" in FILES
    bot.tidy(bot.Memory())
    assert len(POSTED) == 1


def test_a_long_story_gets_its_full_length(monkeypatch):
    """The light writer always stops too early (or never stops): the words still fit the video."""
    for each in (4, 40):
        n = [0]
        def ask(prompt, *a, **k):
            if '"steps"' in prompt:
                return {"title": "x", "idea": "x", "steps": [f"step {i}" for i in range(16)]}
            n[0] += 1
            return {"lines": [f"Call {n[0]} says line {i} and some more little words here." for i in range(each)]}
        monkeypatch.setattr(writer, "_ask", ask)
        monkeypatch.setattr(writer, "examples", lambda *a: "")
        words = writer.count(writer.in_steps(170, [], 1, 540, {"name": "x", "about": "y"})["lines"])
        assert (400 if each == 4 else 460) < words < 640, (each, words)
