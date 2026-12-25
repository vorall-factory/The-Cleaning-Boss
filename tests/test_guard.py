"""OWNER RULE: the bot never does its own thing."""
import copy
import glob
import json
import os

import pytest
import yaml

from engine import gemini, guard
from engine.show import CONFIG

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_numbers_are_the_owners():
    guard.lock(CONFIG)
    for change in (lambda c: c["short"].update(a_day=50), lambda c: c["post_times"].update(short=["03:00"] * 10), lambda c: c["long"].update(minutes=[8, 60]), lambda c: c["long"].update(title="1 HOUR"),
                   lambda c: c["voices"].update(teller=["bm_george", 1, 1], narrator=["bm_george", 1, 1])):
        c = copy.deepcopy(CONFIG)
        change(c)
        with pytest.raises(guard.Stop):
            guard.lock(c)


def test_what_is_never_allowed():
    for bad in ("He has a gun.", "Fun #shorts", "Play Roblox now", "Win a gift card", "https://x.y", "They go to Minecraft", "She is his girlfriend", "He killed them"):
        with pytest.raises(guard.Stop):
            guard.words(bad)
    guard.words("The slime ate the bus, the mayor and Frank's other car.", "The class assignment", "A gungy grassy skill", "Everybody was scared")


def test_our_own_stories_pass():
    for f in glob.glob(os.path.join(HERE, "scripts", "*.txt")):
        guard.words(open(f, encoding="utf-8").read())
    for f in glob.glob(os.path.join(HERE, "*.yaml")):
        guard.words(*guard.said(yaml.safe_load(open(f, encoding="utf-8"))))


def test_the_second_look(monkeypatch):
    story = {"title": "A Title", "lines": [{"say": "In this world, socks bite."}]}
    monkeypatch.setattr(gemini, "ask", lambda *a, **k: {"ok": False, "why": "a real person"})
    with pytest.raises(guard.Stop):
        guard.new(story, "x")
    monkeypatch.setattr(gemini, "ask", lambda *a, **k: {"ok": True})
    assert guard.new(story, "x") == story
    monkeypatch.setattr(gemini, "ask", lambda *a, **k: None)
    assert guard.new(story, "x") == story, "Google is busy: the show goes on"


def test_never_too_many_uploads(monkeypatch):
    import datetime as dt
    class Y:
        n = 5
        svc = property(lambda s: s)
        channel = lambda s: {"contentDetails": {"relatedPlaylists": {"uploads": "u"}}}
        playlistItems = lambda s: s
        list = lambda s, **k: s
        execute = lambda s, **k: {"items": [{"snippet": {"publishedAt": dt.datetime.now(dt.timezone.utc).isoformat()}}] * s.n}
    y = Y()
    assert guard.room(y)
    y.n = 40
    assert not guard.room(y)
