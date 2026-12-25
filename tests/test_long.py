"""OWNER RULE: a long video is finished Shorts put together, 8 to 10 minutes, every one another story, never used twice."""
import subprocess

from engine import long


def test_different_stories_first_then_their_other_parts():
    shorts = [{"key": f"k{i:02d}", "title": f"Story {i}", "story": str(i // 2), "seconds": (95, 170)[i % 2], "views": 100 - i} for i in range(40)]
    picked = long.choose(shorts, 600)
    assert 480 <= sum(s["seconds"] for s in picked) <= 600
    assert len({s["story"] for s in picked}) == len(picked) == len({s["title"] for s in picked})
    assert picked[0]["title"] == "Story 0", "the most watched one comes first"
    assert long.choose(shorts[:3]) == [], "not enough yet: it waits"
    lots = long.choose(shorts, 3600)
    assert 3000 < sum(s["seconds"] for s in lots) <= 3600 and [s["key"] for s in lots[:2]] == ["k00", "k01"], "the parts of a story stay together"


def test_title_and_chapters():
    t = long.words([{"title": "Lost Boats ⛵"}, {"title": "The Moon Moth 🌙 #shorts"}], [0, 95.4], 3, 900)
    assert t["title"].startswith("In This ") and t["title"].endswith(" #3") and len(t["title"]) <= 90
    assert "0:00 Lost Boats ⛵\n1:35 The Moon Moth 🌙" in t["description"]
    assert long.words([{"title": "x"}], [0], 9, 3600)["title"].startswith("1 HOUR In This ")


def test_thumbnail(tmp_path):
    from PIL import Image
    for i in range(4):
        Image.new("RGB", (1080, 1920), ("red", "blue", "green", "pink")[i]).save(tmp_path / f"{i}.jpg")
    long.poster([str(tmp_path / f"{i}.jpg") for i in range(4)], [long.few(t) for t in ("The Elevator Won't Let Us HOME 🛗", "DUCKS Teach on This Floor", "This Slime Is COLLECTING Us", "Pudding")], str(tmp_path / "p.jpg"), True)
    assert Image.open(tmp_path / "p.jpg").size == (1280, 720)
    assert long.few("This Slime Is COLLECTING Us 🟢🖼️") == "slime is collecting" and long.few("DUCKS Teach on This Floor 🦆🛗") == "ducks teach"


def test_shorts_are_joined(tmp_path):
    files = []
    for i, c in enumerate(("red", "blue")):
        files.append(str(tmp_path / f"{i}.mp4"))
        subprocess.run([long.FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color={c}:s=1080x1920:r=24:d=1", "-f", "lavfi", "-i", "sine=d=1", "-shortest", files[-1]], check=True)
    starts = long.join(files, str(tmp_path / "long.mp4"))
    assert starts[0] == 0 and 0.9 < starts[1] < 1.2 and 1.8 < long.seconds(str(tmp_path / "long.mp4")) < 2.4

def test_only_whole_shorts_are_used(tmp_path):
    whole, silent = str(tmp_path / "a.mp4"), str(tmp_path / "b.mp4")
    subprocess.run([long.FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=108x192:r=24:d=2", "-f", "lavfi", "-i", "sine=d=2", "-shortest", whole], check=True)
    subprocess.run([long.FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=108x192:r=24:d=2", silent], check=True)
    assert long.whole(whole, 2) and not long.whole(whole, 8) and not long.whole(silent, 2)
