"""The owner's rules that a computer can check."""
from engine import stories
from engine.show import CONFIG


def test_nothing_changed_in_the_schedule():
    assert CONFIG["short"]["a_day"] == 10 and len(CONFIG["post_times"]["short"]) == 10 and CONFIG["short"]["seconds"] == {95: 5, 170: 5}
    assert CONFIG["long"]["dates"] == [1, 15]


def test_no_banned_voice():
    assert not [v for v in CONFIG["voices"].values() if any(b in v[0] for b in CONFIG["banned_voices"])]


def test_the_narrator_is_the_one_jimmy_chose():
    assert CONFIG["voices"]["teller"] == ["am_echo", 1.28, 1.33]


def test_titles_are_short():
    assert len({s["title"] for s in stories.STORIES}) == stories.COUNT
    for s in stories.STORIES:
        assert 4 <= len(s["title"].split()) <= 9, s["title"]
