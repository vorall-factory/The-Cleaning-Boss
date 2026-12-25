"""Everyone's voice (Kokoro, free, runs on the CPU), with the timing the mouths and captions follow.

record(lines) -> (sound, timed lines). A line is {"who", "text", "gap"}; gap = the pause before it, in seconds.
"""
from __future__ import annotations

import functools
import os

import numpy as np
import requests

from .show import CONFIG, path

RATE = 24000
MOUTH_FPS = 30
MODEL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
VOICES = CONFIG["voices"]


def check_rules() -> None:
    """OWNER RULE: some voices are never used in this show."""
    bad = {who: v[0] for who, v in VOICES.items() if any(b in v[0] for b in CONFIG["banned_voices"])}
    if bad:
        raise SystemExit(f"[voices] banned voice in config.yaml: {bad}")


@functools.cache
def _kokoro():
    from kokoro_onnx import Kokoro
    check_rules()
    files = []
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        file = path("models", name)
        if not os.path.exists(file):
            os.makedirs(path("models"), exist_ok=True)
            with requests.get(MODEL + name, stream=True, timeout=300) as r, open(file + ".part", "wb") as f:
                r.raise_for_status()
                for block in r.iter_content(1 << 20):
                    f.write(block)
            os.replace(file + ".part", file)
        files.append(file)
    return Kokoro(*files)


FASTER = 1.0             # above 1 when a whole story has to fit in less time


def say(who: str, text: str) -> np.ndarray:
    """One line, in that person's voice, at an even loudness."""
    voice, pitch, pace = VOICES[who]
    for written, spoken in CONFIG["say"].items():
        text = text.replace(written, spoken)
    if "+" in voice:
        parts = voice.split("+")
        voice, lang = sum(_kokoro().get_voice_style(v) for v in parts) / len(parts), parts[0][0]
    else:
        lang = voice[0]
    a, _ = _kokoro().create(text, voice=voice, speed=pace * FASTER / pitch, lang="en-gb" if lang == "b" else "en-us")
    a = np.trim_zeros(np.where(np.abs(a) < .004, 0, a))
    a = np.interp(np.arange(int(len(a) / pitch)) * pitch, np.arange(len(a)), a)      # pitch: faster playback of a slower reading
    loud = np.sqrt((a[np.abs(a) > .02] ** 2).mean())
    return np.clip(a * .13 / loud, -.95, .95).astype(np.float32)


def _word_times(text: str, start: float, seconds: float) -> list:
    words = text.split()
    weight = np.array([len(w) + 2 + (4 if w[-1] in ".,!?" else 0) for w in words], float)
    at = np.concatenate([[0], np.cumsum(weight) / weight.sum()])
    return [[w, round(start + at[i] * seconds, 3)] for i, w in enumerate(words)]


def record(lines: list[dict], tail: float = 4.0) -> tuple[np.ndarray, list[dict]]:
    t, timed, pieces = 0.0, [], []
    for line in lines:
        a = say(line["who"], line["text"])
        t += line.get("gap", .2)
        seconds, step = len(a) / RATE, RATE // MOUTH_FPS
        pieces.append((int(t * RATE), a))
        timed.append({"who": line["who"], "text": line["text"], "start": round(t, 3), "end": round(t + seconds, 3),
                      "env": [round(float(np.sqrt((a[i:i + step] ** 2).mean())), 3) for i in range(0, len(a), step)],
                      "words": _word_times(line["text"], t, seconds)})
        t += seconds
    sound = np.zeros(int((t + tail) * RATE), np.float32)
    for i, a in pieces:
        sound[i:i + len(a)] += a
    return sound, timed
