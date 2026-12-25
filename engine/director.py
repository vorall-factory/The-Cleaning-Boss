"""Gives every picture its moment, and repairs what is wrong or missing, so a small mistake never stops a video (the views are in studio/stage.js)."""
from __future__ import annotations

import re

from .show import path

_read = lambda f: open(path("studio", f), encoding="utf-8").read()
_stage, _folk = _read("stage.js"), _read("folk.js")
VIEWS = tuple(dict.fromkeys(re.findall(r"(\w+): \{ (?:from:|mood:)", _stage.split("const VIEW = {")[1].split("export const VIEWS")[0])))
THINGS = tuple(re.findall(r"^  (\w+)\(g\) \{", _read("props.js"), re.M)) + ("creature",)
DOES = tuple(dict.fromkeys(re.findall(r"(\w+): \((?:t)?\) =>", _folk.split("export const DO = {")[1].split("\n};")[0])))
FACES = tuple(re.findall(r"(\w+): \{ e:", _folk.split("export const FACE = {")[1].split("\n};")[0]))
CAST = tuple(re.findall(r"^  (\w+): \{ skin", _folk, re.M))
PLACES = ("hall", "class", "cafe", "gym", "library", "office", "yard", "belly")
FX = ("grow", "shrink", "shake", "pop", "boom")
TIMES = ("day", "sunset", "night", "morning")
FEELS = ("fun", "calm", "night", "sad", "scary", "rush", "hush", "big")
MOVES = ("still", "bounce", "float", "spin", "shake", "dance", "fall", "walk", "chase", "pop")
THING_FACES = ("calm", "happy", "star", "flat", "huge", "dizzy", "evil", "sad", "dot", "shut")
NEEDS = ("thing", "huge", "many", "peek", "grab")
MORE = {"scene": "close", "close": "scene", "mind": "close", "thought": "close", "walk": "close", "crowd": "close", "run": "crowd", "thing": "scene", "huge": "crowd", "grab": "crowd", "many": "close", "empty": "crowd", "peek": "close", "lesson": "close",
        "lunch": "close", "phone": "crowd", "tiny": "tiny", "sign": "close", "poster": "scene"}
_beasts = _read("beasts.js")
_list = lambda name: tuple(re.findall(r'"(\w+)"', re.search(name + r" = \[(.*?)\]", _beasts)[1]))
SKINS, SHAPES, EXTRAS = _list("SKINS"), _list("SHAPES"), _list("EXTRAS")
COLORS = tuple(re.findall(r"(\w+): 0x", re.search(r"COLORS = \{(.*?)\}", _beasts)[1]))


def creature(text) -> str:
    """How the creature of a story is made, only with words the studio knows."""
    q = re.findall(r"eyes=[1-5]|[a-z]+", str(text or "").lower())
    q = [x for x in dict.fromkeys(q) if x in SKINS + SHAPES + EXTRAS + COLORS or x.startswith("eyes=")]
    return " ".join(q) or "fur orange blob eyes=3"


def pick(x, allowed, other=""):
    x = re.sub(r"[^\w]", "", str(x or "").strip().lower())
    return x if x in allowed else other


def _who(asked, cast: dict) -> list[str]:
    out = []
    for q in asked if isinstance(asked, list) else [asked] if asked else []:
        name, does, face = (str(q).lower().split(":") + ["", ""])[:3]
        name = re.sub(r"[^a-z0-9]", "", name)
        if name in cast or name in CAST or re.fullmatch(r"x\d+", name):
            out.append(":".join([name, pick(does, DOES, "stand")] + ([pick(face, FACES)] if pick(face, FACES) else [])))
    return out[:4]


def _say(x, n: int) -> str:
    """Words on a sign, in a thought, on the board."""
    return re.sub(r"\s+", "_", re.sub(r"[^\w\s'?!.,+=-]", "", str(x or "").replace("_", " ")).strip())[:n].strip("_")


def shot(asked: dict, story: dict, line: int) -> dict:
    s: dict = {"on": line, "view": pick(asked.get("view"), VIEWS, "scene"), "who": _who(asked.get("who"), story["cast"])}
    s["place"] = {"lesson": "class", "lunch": "cafe"}.get(s["view"]) or pick(asked.get("place"), PLACES, "hall")
    if thing := pick(asked.get("thing"), THINGS):
        s["thing"] = thing
    if thought := pick(asked.get("thought"), THINGS):
        if thought != "creature":
            s["thought"] = thought
    if (q := _say(asked.get("thinks"), 34)) and not s.get("thought"):
        s["thinks"] = q
    if s["view"] in ("mind", "thought") and not (s.get("thinks") or s.get("thought")):
        s["view"] = "scene" if len(s["who"]) > 1 else "close"
    if s["view"] == "mind":                                      # it is always Kerry who reads
        others = [w for w in s["who"] if not w.startswith("kerry")][:1]
        if not others and s.get("thing") != "creature":
            s["view"] = "thought"
        s["who"] = ([w for w in s["who"] if w.startswith("kerry")] or ["kerry:read:cool"]) + others
    if s["view"] in NEEDS and not s.get("thing"):
        s["thing"] = "creature"
    if s["view"] == "grab":
        s["thing"] = "creature"
    if s["view"] == "sign" and not asked.get("sign"):
        s["view"] = "scene"
    if s["view"] == "phone":
        s["chat"] = "/".join(filter(None, (_say(x, 40) for x in str(asked.get("chat") or "").split("/")[:5]))) or "???"
    if not s["who"] and not (s["view"] in ("empty", "phone", "crowd", "walk", "lesson", "lunch", "run") or s.get("thing") and s["view"] in ("poster", "thought", "close", "scene", "huge", "many", "thing", "peek", "mind")):
        s["who"] = ["kerry:stand"]
    for key, allowed in (("fx", FX), ("time", TIMES), ("feel", FEELS), ("tmove", MOVES), ("tface", THING_FACES), ("do", DOES), ("face", FACES)):
        if q := pick(asked.get(key), allowed):
            s[key] = q
    for key in ("size", "tsize", "count", *story["cast"], *CAST):
        if isinstance(asked.get(key), (int, float)) and asked[key] > 0:
            s[key] = min(asked[key], 60)
    for key in ("sign", "board"):
        if q := _say(asked.get(key), 32):
            s[key] = q
    for key in ("sfx", "say", "grows", "word"):
        if asked.get(key):
            s[key] = str(asked[key])
    return s


def weirdest(story: dict) -> dict:
    """OWNER RULE: the thumbnail is the weirdest character on the screen. Here that is always the creature of the story."""
    faces = [q.get("tface") for l in story.get("lines") or [] for q in l.get("shots") or [] if isinstance(q, dict) and q.get("thing") == "creature"]
    return {"view": "poster", "thing": "creature", "tface": next((f for f in ("dizzy", "evil", "huge", "star") if f in faces), "dizzy")}


SAID = (("class", r"class|board|teacher|homework|quiz|math|desk|period"), ("cafe", r"cafeteria|lunch|eats? |food|kitchen|table"), ("gym", r"\bgym\b|coach|basketball|bleachers"), ("library", r"library|book"), ("office", r"\boffice"), ("yard", r"outside|parking|\bbus\b|street|front door"), ("hall", r"hallway|locker|corridor"))


def vary(story: dict) -> None:
    """The bot's own stories often stay in one place and only show somebody whole and then his face. This makes the pictures change."""
    lines, n, same, here, wish = story["lines"], 0, 0, "hall", "hall"
    order = ["hall", "class", "cafe", "gym", "library", "yard"]
    for l in lines:
        shots = [q for q in l.get("shots") or [] if isinstance(q, dict)]
        asked = next((pick(q.get("place"), PLACES) for q in shots if pick(q.get("place"), PLACES)), wish)
        said = next((p for p, w in SAID if re.search(w, l["say"].lower())), None)
        if asked != wish:                                          # the story itself goes somewhere else
            here = wish = asked
            same = 0
        if said and said != here and same >= 2:
            here, same = said, 0
        elif same >= 7 and here in order:                          # long enough in one room
            here, same = order[(order.index(here) + 1) % len(order)], 0
        same += 1
        for q in shots:
            if q.get("place") != "belly" and q.get("view") not in ("lesson", "lunch", "empty"):
                q["place"] = here
        name = lambda q: str((q.get("who") or [""])[0] if isinstance(q.get("who"), list) else q.get("who") or "").split(":")[0]
        if len(shots) == 2 and shots[0].get("view") == "scene" and shots[1].get("view") == "close" and name(shots[0]) == name(shots[1]) and len(shots[0].get("who") or []) == 1 and not shots[0].get("thing"):
            one, two = shots
            kind = n % 5
            n += 1
            if kind == 1:                                          # with the creature next to him
                one.update(view="thing", thing="creature", tface=("happy", "sad", "evil", "star", "flat")[n % 5])
            elif kind == 2:                                        # it looks around the corner
                one.update(view="peek", thing="creature", tface="huge")
            elif kind == 3:                                        # somebody else is there, too
                other = next(x for x in ("zoe:hands:shock", "dex:stand:scared", "kerry:fold:smug", "mia:phone:happy") if not x.startswith(name(one)))
                two.update(view="scene", who=[*two["who"], other])
            elif kind == 4:                                        # the others look on
                two.update(view="crowd")


def build(story: dict, lines: list[dict]) -> dict:
    """The film: one picture after another. lines = the recorded voice with its times."""
    story = story | {"cast": story.get("cast") or {}}
    if story.get("n", 0) >= 1000:
        vary(story)
    shots: list[dict] = []
    time, place = story.get("time", "day"), pick(story.get("place"), PLACES, "hall")
    for i, l in enumerate(lines):
        asked = [a for a in story["lines"][i].get("shots") or [] if isinstance(a, dict)] or [{}]
        end = lines[i + 1]["start"] if i + 1 < len(lines) else l["end"] + 2.6
        length = end - l["start"]
        for a in asked:                                            # the place stays until it changes
            place = a["place"] = {"lesson": "class", "lunch": "cafe"}.get(a.get("view")) or pick(a.get("place"), PLACES, place)
        some = [shot(a, story, i) for a in asked[:max(1, int(length / .8))]]
        if len(some) == 1 and length > 3.9 and not some[0].get("fx") and i + 1 < len(lines):
            some.append({**{k: v for k, v in some[0].items() if k in ("who", "thing", "time", "place", "tface", "thinks", "thought")}, "view": MORE[some[0]["view"]], "on": i})
        at, words = l["start"], [(re.sub(r"[^a-z0-9']", "", w.lower()), t) for w, t in l["words"]]
        for k, s in enumerate(some):
            word = re.sub(r"[^a-z0-9']", "", s.pop("word", "").lower())
            if k:
                left = len(some) - k
                even = at + (end - at) / (left + 1)
                when = next((t - .06 for w, t in words if w == word and t > at + .5), even)
                at = min(max(when, at + .55), end - .5 * left)
                s["at"] = round(at - l["start"], 3)
            time = s.setdefault("time", time)
            shots.append(s)
    return {"creature": creature(story.get("creature")), "cast": story["cast"], "seed": story.get("n", 1), "shots": shots}
