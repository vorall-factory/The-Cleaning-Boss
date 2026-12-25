"""The stories. scripts/*.txt are written by hand, one file = one Short, told in the order of their numbers. After the last one
the bot makes up its own (engine/writer.py).

A script: a few lines at the top (title, seconds, idea, creature, cast, thumb), then one row for everything that is said:
    what is said | view who:does:face,who:does thing=duck size=9 word=when ; the next picture
"""
import glob
import os
import random
import re

from .show import path


def shot(text: str) -> dict:
    text = re.sub(r"[,;](?=[a-z]+=)", " ", text)                    # "kerry:read,thing=duck" means "kerry:read thing=duck"
    view, *rest = text.split()
    s: dict = {"view": view}
    for q in rest:
        key, eq, what = q.partition("=")
        if eq:
            s[key] = float(what) if what.replace(".", "", 1).isdigit() and key not in ("thinks", "sign", "board", "chat") else what
        else:
            s["who"] = q.split(",")
    return s


def script(file: str) -> dict:
    s: dict = {"lines": [], "cast": {}, "file": os.path.basename(file)[:-4]}
    for row in open(file, encoding="utf-8"):
        row = row.strip()
        if " | " in row:
            say, seen = row.split(" | ")
            s["lines"].append({"say": say.strip(), "shots": [shot(x) for x in seen.split(";")]})
        elif row:
            key, what = row.split(": ", 1)
            s[key] = dict(x.strip().split("=") for x in what.split(",")) if key == "cast" else int(what) if key == "seconds" else shot("poster " + what) if key == "thumb" else what
    s["n"] = int(s["file"].split("_")[0])
    return s


STORIES = sorted(map(script, glob.glob(path("scripts", "*.txt"))), key=lambda s: s["n"])
COUNT = len(STORIES)


def next_one(used: list[int], seconds: int, season: str = "") -> int:
    """The number of the first written story of this length that was not told yet and that fits the season, or 0 when there is none left."""
    return next((s["n"] for s in STORIES if s["n"] not in used and s["seconds"] == seconds and s.get("season", "") in ("", season)), 0)


def number(n: int) -> dict | None:
    return next((s for s in STORIES if s["n"] == n), None)


def like(seed: int, k: int = 3) -> list[dict]:
    """Some of the written ones, as the example for new ones."""
    return random.Random(seed).sample([s for s in STORIES if s["lines"]], min(k, sum(bool(s["lines"]) for s in STORIES)))
