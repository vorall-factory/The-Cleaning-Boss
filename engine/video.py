"""Builds the finished files: the 16:9 video (with chapter times), the vertical Short and the thumbnail.

Every scene gets its own picture from footage.for_scene(): a real Pixabay clip or photo of the place first,
then a Flux picture, then a map or drawing made by code - so a video is never stopped for a missing picture.
"""
from __future__ import annotations

import subprocess
import wave
import zlib

import numpy as np

from . import aiart, drawn, footage, photo, voices

SR = voices.SR
GAP = 0.35          # pause between scenes (s)
SECTION_GAP = 0.7   # longer pause at a new section
TAIL = 6.0          # end-screen time after the last line


def _wav(path: str, audio: np.ndarray):
    pcm = (np.clip(audio, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _timeline(scenes: list[dict], cfg: dict, gaps: list[float]):
    """Voice every scene; returns per-scene (start, duration) and the full audio track."""
    parts, plan, t = [], [], 0.0
    for i, s in enumerate(scenes):
        a = voices.speak(s["narration"], cfg.get("voice", "am_liam"), cfg.get("voice_speed", 1.0))
        lead = 0.25
        dur = lead + len(a) / SR + gaps[i]
        plan.append((t, dur))
        seg = np.zeros(int(round(dur * SR)), np.float32)
        seg[int(lead * SR): int(lead * SR) + len(a)] = a[: len(seg) - int(lead * SR)]
        parts.append(seg)
        t += dur
        print(f"[video] voiced {i + 1}/{len(scenes)}", end="\r", flush=True)
    print()
    return plan, (np.concatenate(parts) if parts else np.zeros(SR, np.float32))


MEDIA: list = []                  # this run's main-video pictures (for the thumbnail pick)
USED: set = set()                 # Pixabay ids used by this channel (filled from state.json by main.py)


def _media(scenes: list[dict], seed0: int, used: set, keep: bool) -> list:
    out = footage.for_scenes(scenes, used, seed0)        # relevance guardrail inside (Gemini looks first)
    if keep:
        MEDIA.extend(m for m in out if m.kind in ("clip", "photo", "flux") and not m.offset)
    print(f"[footage] pictures: {footage.summary()} (Flux {aiart.stats()})")
    return out


def _cards(scenes, media, plan, layout_of, fps, seed_k):
    cards = []
    for i, (s, m) in enumerate(zip(scenes, media)):
        lay = layout_of(s)
        if m.kind == "clip":
            cards.append(photo.ClipCard(m.path, m.image, s["caption"], s["underline"], lay, seed=i * seed_k + 1,
                                        duration=plan[i][1], fps=fps, offset=m.offset))
        else:
            cards.append(photo.PhotoCard(m.image, s["caption"], s["underline"], lay, seed=i * seed_k + 1,
                                         duration=plan[i][1]))
    return cards


def _encode(cards: list, plan: list, fps: int, size: tuple, wav: str, out: str, limit: float | None = None):
    w, h = size
    total = plan[-1][0] + plan[-1][1]
    if limit:
        total = min(total, limit)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}",
           "-r", str(fps), "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
           "-movflags", "+faststart", "-t", f"{total:.3f}", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_total = int(round(total * fps))
    k = 0
    for si, (card, (start, dur)) in enumerate(zip(cards, plan)):
        n = int(round((start + dur) * fps)) - int(round(start * fps))
        checks = {min(n - 1, int(0.8 * fps)), n // 2, n - 1}              # inspect real frames
        for i in range(n):
            if k >= n_total:
                break
            f = card.frame(i / fps)
            if i in checks:
                bad = photo.check_frame(card, f, i / fps)
                if bad:
                    p.kill()
                    raise RuntimeError(f"scene {si + 1} ('{card.caption[:40]}') failed the picture check: {bad[0]}")
            p.stdin.write(f.data)
            k += 1
        if hasattr(card, "close"):
            card.close()
        if k >= n_total:
            break
        print(f"[video] frames {k}/{n_total}", end="\r", flush=True)
    p.stdin.close()
    print()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return total


def build_main(script: dict, cfg: dict, wav: str, mp4: str, seconds: float | None = None) -> dict:
    scenes, gaps, chapters, starts = [], [], [], []
    for sec in script["sections"]:
        starts.append(len(scenes))
        for j, s in enumerate(sec["scenes"]):
            scenes.append(s)
            gaps.append(SECTION_GAP if j == len(sec["scenes"]) - 1 else GAP)
    if seconds:                                     # test render: only voice what's needed
        est, keep = 0.0, 0
        for s in scenes:
            est += len(s["narration"].split()) / 2.5 + 0.6
            keep += 1
            if est > seconds + 5:
                break
        scenes, gaps = scenes[:keep], gaps[:keep]
    gaps[-1] = TAIL
    plan, audio = _timeline(scenes, cfg, gaps)
    _wav(wav, audio)
    MEDIA.clear()
    fps = cfg.get("fps", 24)
    media = _media(scenes, zlib.crc32(script.get("title", "").encode()) % 100000, USED, keep=True)
    cards = _cards(scenes, media, plan, lambda s: s["layout"], fps, 7)
    total = _encode(cards, plan, cfg.get("fps", 24), (1920, 1080), wav, mp4, seconds)
    for k, sec in enumerate(script["sections"]):
        if starts[k] < len(plan):
            chapters.append((0.0 if k == 0 else plan[starts[k]][0], sec["heading"]))
    return {"duration": total, "chapters": chapters, "aiart": aiart.stats(), "footage": footage.summary()}


def build_short(script: dict, cfg: dict, wav: str, mp4: str) -> float:
    scenes = list(script["short"]["scenes"])
    if not scenes:
        raise RuntimeError("no Short in the script")
    gaps = [0.2] * len(scenes)
    gaps[-1] = 0.8
    plan, audio = _timeline(scenes, cfg, gaps)
    while plan[-1][0] + plan[-1][1] > 58.5 and len(scenes) > 3:          # Shorts must stay under 60 s
        scenes.pop(-2)
        gaps = gaps[:len(scenes)]
        gaps[-1] = 0.8
        plan, audio = _timeline(scenes, cfg, gaps)
    _wav(wav, audio)
    fps = cfg.get("fps", 24)
    used = set(USED) - {m.pid for m in MEDIA}       # the Short may reuse its own video's footage
    media = _media(scenes, 7000 + zlib.crc32(script["short"].get("title", "").encode()) % 1000, used, keep=False)
    USED.update(used)
    cards = _cards(scenes, media, plan, lambda s: "vertical", fps, 11)
    return _encode(cards, plan, cfg.get("fps", 24), (1080, 1920), wav, mp4, 59.0)


def _striking(img) -> float:
    """How eye-catching a picture is as a thumbnail: clear detail, strong light/dark contrast, some colour,
    not too dark overall (YouTube shows thumbnails small, so murky pictures disappear)."""
    import cv2
    a = np.asarray(img.convert("RGB").resize((480, 270)))
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    detail = cv2.Laplacian(g, cv2.CV_64F).var()
    contrast = float(g.std())
    sat = float(cv2.cvtColor(a, cv2.COLOR_RGB2HSV)[..., 1].mean())
    mean = float(g.mean())
    dark_penalty = max(0.0, 55 - mean) * 2.0                 # very dark pictures read as a black box
    return min(detail, 900) / 9 + contrast * 1.5 + sat * 0.4 - dark_penalty


def _pick_for_thumbnail(script: dict):
    """The video picture that would stop the scroll: Gemini reads what each picture shows and picks the most
    eye-catching one (a striking place, a face, colour); if Gemini can't answer, the most striking by eye."""
    pool = [m for m in MEDIA if m.image is not None]
    if not pool:
        return None
    try:
        from .gemini import ask
        listing = "\n".join(f"{i}: {m.label[:200]}" for i, m in enumerate(pool[:120]))
        out = ask("You pick the YouTube thumbnail picture for the travel video \"" + str(script.get("title", "")) + "\".\n"
                  "It must STOP THE SCROLL when tiny on a phone: a striking, colourful place or a person's face, a clear "
                  "subject, strong light. It must show what the title is about.\nPictures (number: what it shows):\n"
                  + listing + '\nReturn JSON: {"pick": <number>}', "gemini-flash-latest", temperature=0.2)
        if isinstance(out, list):
            out = out[0] if out and isinstance(out[0], dict) else {}
        i = int((out or {}).get("pick", -1)) if isinstance(out, dict) else -1
        if 0 <= i < len(pool):
            print(f"[thumbnail] Gemini picked video picture {i}: {pool[i].label[:80]}")
            return pool[i].image
    except Exception as e:
        print(f"[thumbnail] Gemini pick skipped ({str(e)[:80]})")
    return max((m.image for m in pool), key=_striking)


def thumbnail(script: dict, jpg: str):
    """OWNER RULE: the thumbnail is always a real, eye-catching picture, and never one used before:
    1) a big Pixabay photo of the place (not used by this channel before);
    2) a Flux picture made for the thumbnail;
    3) the most eye-catching picture from the video itself;
    4) a map of the place (or the globe drawing)."""
    th = script["thumbnail"]
    place = th.get("place") or script.get("place", "")
    words = footage.place_words(place)
    qs = [q for q in (th.get("search"), place.split(",")[0] if place else "") if q]
    m = footage.find_photo(qs, words, USED, min_width=1920) if qs else None
    what = f"{script.get('title', '')} ({place or 'travel'})"
    if m and not footage.check_one(m.image, what):        # relevance guardrail for the thumbnail too
        print("[thumbnail] Pixabay photo did not fit the video - skipped")
        m = None
    img = m.image if m else None
    if img is None:
        seed = 4242 + zlib.crc32(str(script.get("title", "")).encode()) % 100000
        img = aiart.generate(th.get("image") or th["text"], seed=seed)
    if img is None:
        img = _pick_for_thumbnail(script)
    if img is None:
        img = drawn.map_picture(place) or drawn.plain_picture(place.split(",")[0] if place else "")
    photo.thumbnail(img, th["text"], th["underline"], jpg)


def fmt_time(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"
