"""Narration with Kokoro (free, runs on the CPU). The narrator is Kokoro's American voice "am_echo" (set in config.yaml).

speak(text) -> audio float32 @ 24 kHz
Without Kokoro installed (local previews) it returns silence of the right length, so the rest still runs.
"""
from __future__ import annotations

import re

import numpy as np

SR = 24000
_PIPE = {}
_OK = None


def available() -> bool:
    global _OK
    if _OK is None:
        try:
            import kokoro  # noqa: F401
            _OK = True
        except Exception:
            _OK = False
    return _OK


def _pipe(voice: str):
    """Kokoro needs the accent that matches the voice: 'b' (British) for bf_/bm_ voices, 'a' (American) otherwise."""
    lang = "b" if str(voice).startswith(("bf_", "bm_")) else "a"
    if lang not in _PIPE:
        from kokoro import KPipeline
        _PIPE[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    return _PIPE[lang]


# ---------------------------------------------------------------- OWNER RULE: websites are said "dot com"
# The voice can't read "." - so for the VOICE every website is rewritten with the word "dot"
# ("bookinggecko.com" -> "booking gecko dot com"), while captions / bubbles / descriptions keep the
# real ".com". Applies to every website, on every channel, now and in the future.
_SPOKEN_NAMES = {"bookinggecko": "booking gecko", "voralltech": "vorall tech",
                 "disciplinefrequencyzone": "discipline frequency zone", "eclatnyc": "eclat N Y C",
                 "jimmygeffrard": "jimmy geffrard"}
_TLDS = "com|net|org|io|co|tv|app|ai|us|me|info|biz|dev|shop|store|online|site|nyc|ht"
DOMAIN_RE = re.compile(r"(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+(?:" + _TLDS + r"))\b(/[\w\-/?=&%#]*)?", re.I)


def say_domain(domain: str) -> str:
    return " dot ".join(_SPOKEN_NAMES.get(p.lower(), p.lower()) for p in domain.split("."))


def speakable(text: str) -> str:
    """Text as the voice should read it: every website spoken with the word 'dot'."""
    return DOMAIN_RE.sub(lambda m: say_domain(m.group(1)), text or "")


def caption_words(words: list, text: str) -> list:
    """Word timings come back as spoken ('booking', 'gecko', 'dot', 'com'); captions must show the real
    'bookinggecko.com' - merge those spoken words back into the website, keeping the timing."""
    norm = lambda w: re.sub(r"[^\w]", "", str(w).lower())
    for m in DOMAIN_RE.finditer(text or ""):
        phrase = [norm(w) for w in say_domain(m.group(1)).split()]
        shown = m.group(0)
        k = len(phrase)
        for i in range(len(words) - k + 1):
            if [norm(w[0]) for w in words[i:i + k]] == phrase:
                words = words[:i] + [(shown, words[i][1], words[i + k - 1][2])] + words[i + k:]
                break
    return words


def clean(text: str) -> str:
    """Text as it should be spoken: no emoji, URLs said the way people say them."""
    t = speakable(text)                                  # OWNER RULE: every website spoken "dot com"
    t = t.replace("Voralltech", "Vorall Tech")
    t = t.replace("AGI", "A.G.I.").replace("ASI", "A.S.I.").replace("UBI", "U.B.I.")
    t = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", "", t)
    return re.sub(r"\s+", " ", t).strip()


EXTRA_SOUNDS: dict = {}          # this script's extra name sounds (set by main.py from pronounce.from_script)


def speak(text: str, voice: str = "am_echo", speed: float = 1.0) -> np.ndarray:
    text = clean(text)
    if str(voice).startswith(("am_", "af_")):             # OWNER RULE: places said properly (American voices)
        from . import pronounce
        text = pronounce.apply(text, EXTRA_SOUNDS)
    if not available():
        n = int(SR * (len(text.split()) * 60 / 160 / speed + 0.2))
        return np.zeros(n, np.float32)
    chunks = []
    for r in _pipe(voice)(text, voice=voice, speed=speed, split_pattern=r"\n+"):
        if r.audio is None:
            continue
        chunks.append(r.audio.numpy() if hasattr(r.audio, "numpy") else np.asarray(r.audio))
    if not chunks:
        return np.zeros(SR // 2, np.float32)
    a = np.concatenate(chunks).astype(np.float32)
    # trim leading/trailing silence so scenes flow
    nz = np.where(np.abs(a) > 0.01)[0]
    if len(nz):
        a = a[max(0, nz[0] - 600): nz[-1] + 2400]
    return a
