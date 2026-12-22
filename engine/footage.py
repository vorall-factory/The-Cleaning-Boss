"""Finds the picture for every scene. OWNER RULE: a video is NEVER stopped for a missing picture.

Each scene tries, in order, until one works:
  1. a Pixabay VIDEO CLIP of the place (real footage)
  2. a Pixabay PHOTO of the place (shown with a slow camera move)
  3. a picture DRAWN BY CODE: a price / checklist card or the channel's brand card - this step cannot fail
(No AI pictures on this channel: Pixabay only.)

Scenes the writer marked "map" or "card" go straight to the drawing (a planned map / number card).

RELEVANCE GUARDRAIL (OWNER RULE): no clip or photo is used unless it fits what the narrator is saying.
Before anything is downloaded, Gemini LOOKS at the preview pictures of the top Pixabay results for each scene,
next to that scene's words, and accepts only one that clearly shows the same subject and the right place -
never random cows, a dump, an unrelated street, the wrong country, a different landmark. If Gemini can't look
(busy / quota), the strict backup rule applies: the tags must name the place AND share a subject word with the
scene AND a cleaning word, otherwise no Pixabay footage is used. A scene with nothing that fits gets a card.

Right place only: when a scene is about a named place ("Medellin, Colombia"), a Pixabay result is used only if
its tags name that city or country - so a Medellin scene never shows Mexico City.
No repeats: every Pixabay id used is remembered (state.json "used_media"), so no clip or photo is reused in
another video. Pixabay content is free for commercial use without attribution (Pixabay Content License).
"""
from __future__ import annotations

import io
import os
import re
import time
import unicodedata
from dataclasses import dataclass, field

import requests
from PIL import Image

from . import drawn

API_PHOTO = "https://pixabay.com/api/"
API_VIDEO = "https://pixabay.com/api/videos/"
CACHE = os.environ.get("FOOTAGE_CACHE", "/tmp/footage_cache")
_search_cache: dict = {}
_last_call = [0.0]
_off = [False]
COUNTS = {"clip": 0, "photo": 0, "map": 0, "card": 0, "drawn": 0, "rejected": 0}


@dataclass
class Media:
    kind: str                         # clip | photo | map | card | drawn
    image: Image.Image | None = None  # still picture (photo, map, card, drawn) or a clip's preview frame
    path: str = ""                    # clip file
    label: str = ""                   # what it shows (for the thumbnail pick)
    pid: str = ""                     # "v123" / "p456" Pixabay id
    tags: list = field(default_factory=list)
    offset: float = 0.0               # clips: start this many seconds in (the 2nd scene of a pair continues the clip)


def _n(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s)


# OWNER RULE (The Cleaning Boss): footage must be about cleaning work, homes, offices or running a small business.
# A Pixabay result is never even shown to Gemini unless its tags pass BOTH lists below.
TOPIC_WORDS = ["clean", "cleaning", "cleaner", "housekeeping", "housekeeper", "housework", "maid", "janitor", "mop",
               "mopping", "vacuum", "broom", "sweep", "dust", "duster", "wipe", "wiping", "wash", "washing", "scrub",
               "sponge", "spray", "detergent", "disinfect", "sanitize", "glove", "bucket", "laundry", "towel",
               "kitchen", "bathroom", "toilet", "sink", "shower", "bedroom", "living room", "interior", "apartment",
               "home", "house", "room", "office", "window", "floor", "carpet", "sofa", "furniture", "airbnb", "hotel",
               "business", "entrepreneur", "small business", "money", "cash", "dollar", "payment", "credit card",
               "invoice", "calendar", "schedule", "planner", "phone", "smartphone", "laptop", "computer", "team",
               "teamwork", "employee", "worker", "work", "handshake", "customer", "client", "service", "uniform",
               "van", "car", "door", "keys", "smile", "meeting", "coffee", "desk"]
BLOCK_WORDS = ["cow", "cows", "cattle", "bull", "goat", "sheep", "pig", "chicken", "horse", "donkey", "farm", "farmer",
               "animal", "animals", "wildlife", "dog", "cat", "bird", "insect", "fish", "garbage", "trash", "rubbish",
               "dump", "landfill", "waste", "pollution", "slum", "poverty", "poor", "refugee", "war", "ruins",
               "destroyed", "disaster", "flood", "fire", "protest", "military", "weapon", "blood", "hospital",
               "beach", "desert", "mountain", "forest", "jungle", "safari", "village", "tribe", "temple", "church",
               "ocean", "underwater", "space", "planet", "abstract", "fantasy", "cartoon", "illustration", "3d",
               "halloween", "christmas", "nude", "bikini", "lingerie"]


def topic_ok(tags: str) -> bool:
    """True only if the tags look like cleaning / home / small-business footage and nothing off-topic."""
    t = " " + " ".join(_n(tags).split()) + " "
    if any(f" {w} " in t for w in BLOCK_WORDS):
        return False
    return any((f" {w} " in t) or (len(w) > 4 and w in t) for w in TOPIC_WORDS)


def place_words(place: str) -> list[str]:
    """Words a Pixabay result's tags must contain to count as this place ('' -> no check)."""
    city, country = drawn.parse_place(place)
    words = []
    if city:
        words.append(_n(city[0]).strip())
    if country:
        words += [_n(country["name"]).strip(), _n(country["admin"]).strip()]
    if not words:                                       # a place not on the map (an island, a lake, a tribe)
        words = [w for w in (_n(p).strip() for p in str(place or "").split(",")) if len(w) > 2]
    return list(dict.fromkeys(w for w in words if w))


def _matches(tags: str, words: list[str]) -> bool:
    if not words:
        return True
    t = " " + " ".join(_n(tags).split()) + " "
    return any(f" {w} " in t or (len(w) > 5 and w in t) for w in words)


def _api(url: str, params: dict) -> list[dict]:
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key or _off[0]:
        return []
    ck = (url, tuple(sorted(params.items())))
    if ck in _search_cache:
        return _search_cache[ck]
    hits = []
    for attempt in range(3):
        wait = 0.7 - (time.time() - _last_call[0])           # stay far below 100 requests a minute
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.time()
        try:
            r = requests.get(url, params={"key": key, "safesearch": "true", "per_page": 30, **params}, timeout=30)
            if r.status_code == 429:
                time.sleep(30)
                continue
            if r.status_code in (400, 401, 403) and "key" in r.text.lower():
                print(f"[footage] Pixabay refused the key ({r.status_code}) - using cards")
                _off[0] = True
                break
            r.raise_for_status()
            hits = r.json().get("hits", [])
            break
        except Exception as e:
            print(f"[footage] Pixabay search '{params.get('q')}' try {attempt + 1}: {str(e)[:120]}")
            time.sleep(3)
    _search_cache[ck] = hits
    return hits


def _download(url: str, name: str) -> str | None:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return path
    for attempt in range(2):
        try:
            with requests.get(url, timeout=120, stream=True) as r:
                r.raise_for_status()
                with open(path, "wb") as f:
                    for chunk in r.iter_content(1 << 16):
                        f.write(chunk)
            if os.path.getsize(path) > 10000:
                return path
        except Exception as e:
            print(f"[footage] download failed ({str(e)[:100]})")
    return None


def _clip_preview(path: str, at: float = 1.0) -> Image.Image | None:
    import subprocess
    try:
        out = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(at), "-i", path, "-frames:v", "1",
                              "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True, timeout=60).stdout
        im = Image.open(io.BytesIO(out))
        im.load()
        return im.convert("RGB")
    except Exception:
        return None


def _sharpest(vids: dict) -> dict | None:
    """Owner rule (crystal clear on a big TV): the 4K file when the clip has one, else the full-HD one; never under 1280."""
    ok = [v for v in (vids.get(k) for k in ("large", "medium", "small")) if (v or {}).get("url")
          and int(v.get("width") or 0) >= 1280]
    return max(ok, key=lambda v: int(v.get("width") or 0)) if ok else None


def find_clip(queries: list[str], words: list[str], used: set, min_seconds: float = 4.0) -> Media | None:
    for q in queries:
        hits = _api(API_VIDEO, {"q": q[:95], "video_type": "film", "order": "popular"})
        for h in hits:
            pid = f"v{h.get('id')}"
            if pid in used or not _matches(h.get("tags", ""), words) or not topic_ok(h.get("tags", "")):
                continue
            if float(h.get("duration") or 0) < min_seconds:
                continue
            vids = h.get("videos") or {}
            pick = _sharpest(vids)
            if not pick:
                continue
            path = _download(pick["url"], f"{pid}.mp4")
            if not path:
                continue
            prev = _clip_preview(path)
            if prev is None:
                continue
            used.add(pid)
            COUNTS["clip"] += 1
            return Media("clip", prev, path, f"video clip: {h.get('tags', '')}", pid, str(h.get("tags", "")).split(", "))
    return None


def find_photo(queries: list[str], words: list[str], used: set, min_width: int = 1600) -> Media | None:
    for q in queries:
        hits = _api(API_PHOTO, {"q": q[:95], "image_type": "photo", "orientation": "horizontal",
                                "min_width": min_width, "order": "popular"})
        for h in hits:
            pid = f"p{h.get('id')}"
            if pid in used or not _matches(h.get("tags", ""), words) or not topic_ok(h.get("tags", "")):
                continue
            url = h.get("imageURL") or h.get("fullHDURL") or h.get("largeImageURL") or h.get("webformatURL")
            path = _download(url, f"{pid}.jpg") if url else None
            if not path:
                continue
            try:
                im = Image.open(path).convert("RGB")
            except Exception:
                continue
            if im.width < 1000:
                continue
            used.add(pid)
            COUNTS["photo"] += 1
            return Media("photo", im, "", f"photo: {h.get('tags', '')}", pid, str(h.get("tags", "")).split(", "))
    return None


def _queries(scene: dict) -> list[str]:
    city, country = drawn.parse_place(scene.get("place", ""))
    qs = [scene.get("search", "")]
    if city:
        qs.append(city[0])
    if country:
        qs.append(f"{country['name']} {scene.get('search', '').split()[-1] if scene.get('search') else 'city'}")
        qs.append(country["name"])
    qs.append(scene.get("backup", ""))
    return [q for q in dict.fromkeys(" ".join(_n(q).split()) for q in qs) if q]


def mentions_bookinggecko(scene: dict) -> bool:
    t = " ".join(str(scene.get(k) or "") for k in ("narration", "caption")).lower()
    return "bookinggecko" in t or "booking gecko" in t


def for_scene(scene: dict, used: set, seed: int = 0, pixabay: bool = True) -> Media:
    """The best available picture for one scene. Never returns None, never raises."""
    if mentions_bookinggecko(scene):                      # OWNER RULE: BookingGecko on screen = its real logo
        try:
            COUNTS["logo"] = COUNTS.get("logo", 0) + 1
            return Media("logo", drawn.bookinggecko_card(seed), label="BookingGecko logo")
        except Exception as e:
            print(f"[footage] logo card failed ({str(e)[:80]})")
    visual = str(scene.get("visual") or "footage").lower()
    place = scene.get("place", "")
    try:
        if visual == "card" and scene.get("card"):
            c = scene["card"]
            COUNTS["card"] += 1
            return Media("card", drawn.card_picture(c.get("title", ""), c.get("rows", [])), label="number card")
        if visual == "map":
            m = drawn.map_picture(place)
            if m is not None:
                COUNTS["map"] += 1
                return Media("map", m, label=f"map of {place}")
        if pixabay:                                      # (for_scenes() already tried checked Pixabay footage)
            words = place_words(place)
            qs = _queries(scene)
            m = find_clip(qs, words, used) or find_photo(qs, words, used)
            if m and _strict_tags_ok(" ".join(m.tags), scene, words):
                return m
        m = drawn.map_picture(place)
        if m is not None:
            COUNTS["map"] += 1
            return Media("map", m, label=f"map of {place}")
    except Exception as e:
        print(f"[footage] scene picture error ({str(e)[:150]}) - using a drawing")
    try:                                                  # an illustration drawn by code that matches the words
        img, kind = drawn.illustration(" ".join([scene.get("narration", ""), scene.get("caption", "")]), seed)
        COUNTS["drawn"] += 1
        return Media("drawn", img, label=f"illustration:{kind}")
    except Exception as e:
        print(f"[footage] illustration failed ({str(e)[:80]}) - brand card")
    COUNTS["drawn"] += 1
    return Media("drawn", drawn.plain_picture("", seed), label="brand card")


def summary() -> str:
    names = {"rejected": "unrelated clips/photos rejected", "logo": "BookingGecko logo"}
    return ", ".join(f"{v} {names.get(k, k)}" for k, v in COUNTS.items() if v) or "none"


# ------------------------------------------------------------------ relevance guardrail
_STOP = {"the", "and", "with", "from", "city", "view", "people", "life", "travel", "night", "day", "best", "cheap"}


def _subject_words(scene: dict, words: list[str]) -> list[str]:
    place = set(" ".join(words).split())
    raw = " ".join([scene.get("search", ""), scene.get("backup", "")])
    return [w for w in dict.fromkeys(_n(raw).split()) if len(w) > 3 and w not in _STOP and w not in place]


CORE_WORDS = ["clean", "cleaning", "cleaner", "housekeeping", "housework", "maid", "janitor", "mop", "vacuum",
              "broom", "dust", "wipe", "scrub", "sponge", "disinfect", "laundry"]


def _strict_tags_ok(tags: str, scene: dict, words: list[str]) -> bool:
    """Backup rule when Gemini can't look: on-topic tags with a real CLEANING word, right place, and a subject word."""
    t0 = " " + " ".join(_n(tags).split()) + " "
    if not topic_ok(tags) or not any(w in t0 for w in CORE_WORDS):
        return False
    if not _matches(tags, words):
        return False
    subj = _subject_words(scene, words)
    t = " " + " ".join(_n(tags).split()) + " "
    return not subj or any(f" {w}" in t for w in subj)


def _candidates(scene: dict, used: set, per_kind: int = 2) -> list[dict]:
    """Top unused Pixabay results for a scene (clips first), with small preview pictures - nothing big downloaded."""
    words = place_words(scene.get("place", ""))
    out = []
    for kind in ("clip", "photo"):
        found = 0
        for q in _queries(scene):
            if found >= per_kind:
                break
            if kind == "clip":
                hits = _api(API_VIDEO, {"q": q[:95], "video_type": "film", "order": "popular"})
            else:
                hits = _api(API_PHOTO, {"q": q[:95], "image_type": "photo", "orientation": "horizontal",
                                        "min_width": 1600, "order": "popular"})
            for h in hits:
                pid = f"{'v' if kind == 'clip' else 'p'}{h.get('id')}"
                if pid in used or any(c["pid"] == pid for c in out) or not _matches(h.get("tags", ""), words) \
                        or not topic_ok(h.get("tags", "")):
                    continue
                if kind == "clip":
                    vids = h.get("videos") or {}
                    pick = _sharpest(vids)
                    if not pick or float(h.get("duration") or 0) < 4:
                        continue
                    prev = pick.get("thumbnail") or (vids.get("tiny") or {}).get("thumbnail")
                    url = pick["url"]
                else:
                    prev = h.get("webformatURL")
                    url = h.get("imageURL") or h.get("fullHDURL") or h.get("largeImageURL") or h.get("webformatURL")
                if not prev or not url:
                    continue
                out.append({"kind": kind, "pid": pid, "url": url, "preview": prev, "tags": str(h.get("tags", ""))})
                found += 1
                if found >= per_kind:
                    break
    return out


def _preview_bytes(url: str) -> bytes | None:
    try:
        b = requests.get(url, timeout=30).content
        im = Image.open(io.BytesIO(b)).convert("RGB")
        im.thumbnail((448, 448))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        return buf.getvalue()
    except Exception:
        return None


LOOK_PROMPT = """You check stock footage for a professional YouTube channel for cleaning BUSINESS owners. For each
SCENE you get the narrator's words and candidate pictures (previews of video clips or photos). Accept a candidate
ONLY if a viewer would clearly see it fits what is being said:
- cleaning work (someone cleaning a kitchen, bathroom, floor, windows, an office; cleaning supplies; a cleaning
  team), bright clean homes and rooms, offices, or small-business moments that match the words (a phone with a
  booking, a calendar, payment, a handshake at the door, a team meeting, a business owner at a laptop),
- modern, well lit, professional-looking - something a cleaning business owner would be proud to show.
REJECT anything else, ALWAYS: animals of any kind (cows, goats, dogs...), farms, trash, dumps, slums, poverty,
dirty streets, ruins, disasters, nature or travel shots (beaches, mountains, villages), religious places,
weapons, sexual or revealing content, cartoons, blurry or dark shots, text or logos, and anything that has nothing
to do with cleaning, homes, offices or running a business. If NO candidate clearly fits, answer an empty list -
the scene then gets a clean brand card instead. Never pick "the least bad" one.
Rank the acceptable ones best first.

{scenes}

Return JSON: {{"scenes": [{{"scene": <scene number>, "ok": [<picture numbers, best first>]}}]}}"""


def _verify(batch: list[tuple[int, dict, list[dict]]]) -> dict[int, list[dict]] | None:
    """{scene index: accepted candidates, best first}, or None if Gemini could not look."""
    from .gemini import look
    images, lines = [], []
    for si, scene, cands in batch:
        nums = []
        for c in cands:
            b = c.get("_bytes")
            if b:
                nums.append(len(images))
                c["_num"] = len(images)
                images.append(b)
        lines.append(f'SCENE {si}: narrator says: "{scene.get("narration", "")}" | place: {scene.get("place") or "any"}'
                     f' | candidate pictures: {nums or "none"}')
    if not images:
        return {si: [] for si, _, _ in batch}
    out = look(LOOK_PROMPT.format(scenes="\n".join(lines)), images)
    if not isinstance(out, dict) or not isinstance(out.get("scenes"), list):
        return None
    res = {si: [] for si, _, _ in batch}
    for item in out["scenes"]:
        try:
            si = int(item.get("scene"))
        except Exception:
            continue
        cands = next((c for s2, _, c in batch if s2 == si), [])
        for num in item.get("ok") or []:
            c = next((c for c in cands if c.get("_num") == num), None)
            if c and c not in res.get(si, []):
                res.setdefault(si, []).append(c)
    return res


def _fetch(c: dict) -> Media | None:
    if c["kind"] == "clip":
        path = _download(c["url"], f"{c['pid']}.mp4")
        prev = _clip_preview(path) if path else None
        if prev is None:
            return None
        COUNTS["clip"] += 1
        return Media("clip", prev, path, f"video clip: {c['tags']}", c["pid"], c["tags"].split(", "))
    path = _download(c["url"], f"{c['pid']}.jpg")
    try:
        im = Image.open(path).convert("RGB") if path else None
    except Exception:
        im = None
    if im is None or im.width < 1000:
        return None
    COUNTS["photo"] += 1
    return Media("photo", im, "", f"photo: {c['tags']}", c["pid"], c["tags"].split(", "))


def _pairs(scenes: list[dict]) -> dict[int, int]:
    """{follower scene: leader scene}. Two neighbouring footage scenes about the same place share one picture
    (~12-15 s on screen, normal pace for this kind of video) - half the pictures needed, so more of them are real."""
    follow, i = {}, 0
    while i < len(scenes) - 1:
        a, b = scenes[i], scenes[i + 1]
        if (str(a.get("visual") or "footage") == "footage" == str(b.get("visual") or "footage")
                and not mentions_bookinggecko(a) and not mentions_bookinggecko(b)
                and str(a.get("place") or "").lower() == str(b.get("place") or "").lower()):
            follow[i + 1] = i
            i += 2
        else:
            i += 1
    return follow


def for_scenes(scenes: list[dict], used: set, seed0: int = 0, batch_size: int = 7) -> list[Media]:
    """Pictures for all scenes, with the relevance guardrail. Never raises; every scene gets a picture."""
    out: list = [None] * len(scenes)
    follow = _pairs(scenes)
    todo = []
    for i, sc in enumerate(scenes):
        visual = str(sc.get("visual") or "footage").lower()
        if visual in ("card", "map") or mentions_bookinggecko(sc):
            out[i] = for_scene(sc, used, seed=seed0 + i, pixabay=False)
        elif i not in follow:
            todo.append(i)
    for k in range(0, len(todo), batch_size):
        idx = todo[k:k + batch_size]
        batch = []
        for i in idx:
            sc = dict(scenes[i])
            nxt = [j for j, lead in follow.items() if lead == i]
            if nxt:                                       # the picture must fit both scenes it is shown under
                sc["narration"] = sc.get("narration", "") + " " + scenes[nxt[0]].get("narration", "")
            try:
                cands = _candidates(sc, used)
            except Exception as e:
                print(f"[footage] search error ({str(e)[:100]})")
                cands = []
            for c in cands:
                c["_bytes"] = _preview_bytes(c["preview"])
            batch.append((i, sc, cands))
        verdict = _verify(batch)
        if verdict is None:
            print("[footage] Gemini could not look at the footage - strict tag rule for this batch")
        for i, sc, cands in batch:
            words = place_words(sc.get("place", ""))
            ok = verdict.get(i, []) if verdict is not None else [c for c in cands if _strict_tags_ok(c["tags"], sc, words)]
            rejected = len(cands) - len(ok)
            if rejected:
                COUNTS["rejected"] = COUNTS.get("rejected", 0) + rejected
            m = None
            for c in ok:
                if c["pid"] in used:
                    continue
                m = _fetch(c)
                if m:
                    used.add(c["pid"])
                    break
            out[i] = m or for_scene(sc, used, seed=seed0 + i, pixabay=False)
            print(f"[footage] scene {i + 1}/{len(scenes)}: {out[i].kind}"
                  + (f" ({rejected} unrelated clip/photo rejected)" if rejected else ""), flush=True)
    for j, lead in follow.items():                        # the 2nd scene of each pair: same picture, new camera move
        m = out[lead]
        out[j] = Media(m.kind, m.image, m.path, m.label, m.pid, m.tags, offset=m.offset + 7.0)
    for i in range(1, len(out)):                          # never the same drawing twice in a row
        if out[i].kind in ("map", "drawn") and out[i].kind == out[i - 1].kind and out[i].label == out[i - 1].label \
                and out[i].pid == "" and i not in follow:
            prev = out[i - 1].label.split(":")[-1]
            img, kind = drawn.illustration(scenes[i].get("narration", ""), seed0 + i, avoid=prev)
            out[i] = Media("drawn", img, label=f"illustration:{kind}")
    return out


def check_one(image: Image.Image, what: str) -> bool:
    """Does this picture fit `what`? Used for the thumbnail photo. If Gemini can't look, the photo is NOT used
    (OWNER RULE: no unrelated pictures - the bot uses a picture from the video instead)."""
    from .gemini import look
    buf = io.BytesIO()
    im = image.copy()
    im.thumbnail((512, 512))
    im.convert("RGB").save(buf, "JPEG", quality=80)
    out = look("Is this picture a good, clearly related thumbnail photo for this video for cleaning business owners: "
               + what + "? It must show cleaning work, a bright clean home or office, or a cleaning business owner, look "
               "professional and attractive, and contain nothing unrelated or off-putting (animals, trash, dumps, nature, "
               'travel, text). Return JSON: {"fits": true/false}', [buf.getvalue()])
    if not isinstance(out, dict):
        return False
    return bool(out.get("fits"))
