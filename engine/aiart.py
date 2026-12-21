"""Backup pictures from Cloudflare Workers AI (Flux, free daily allowance), used only when Pixabay has nothing.

- generate(prompt) returns a PIL image, or None if Cloudflare fails / the free allowance is used up.
  It NEVER raises: a missing picture is replaced by fallback() so a video is never lost over an image.
- One shared style is added to every prompt so all pictures look like the same channel.
- BUDGET caps how many pictures one run may ask for (the free plan has a daily limit), and every picture is
  cached on disk by prompt, so a retry of the same run does not spend the allowance twice.

Secrets: CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN (Workers AI template).
"""
from __future__ import annotations

import base64
import hashlib
import io
import os
import time

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

MODEL = os.environ.get("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
STYLE = ("photorealistic commercial photograph of professional cleaning work, natural light, rich true-to-life colours, sharp focus, "
         "shot on a full-frame camera, National Geographic style, people shown with dignity and respect, "
         "no text, no letters, no words, no watermark, no logo")
NEGATIVE_HINT = "Avoid: text, captions, writing, signatures, deformed hands, extra fingers, nudity, gore, caricature, stereotypes."
CACHE = os.environ.get("AIART_CACHE", "/tmp/aiart_cache")
BUDGET = int(os.environ.get("AIART_BUDGET", "40"))      # backup pictures per run (Pixabay comes first)
STEPS = int(os.environ.get("AIART_STEPS", "4"))          # owner choice: 4 steps (half the cost of 8)
# Practice runs set AIART_BUDGET=0, so they use plain backgrounds and never spend the daily allowance.

_used = 0
_failures = 0
_disabled = False


def stats() -> dict:
    return {"asked": _used, "failed": _failures, "disabled": _disabled}


def _key(prompt: str, seed: int) -> str:
    return hashlib.sha1(f"{MODEL}|{prompt}|{seed}".encode()).hexdigest()[:20]


def generate(prompt: str, seed: int = 0) -> Image.Image | None:
    """One picture for this prompt, or None (the caller then uses fallback())."""
    global _used, _failures, _disabled
    prompt = " ".join(str(prompt or "").split())[:600]
    if not prompt:
        return None
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, _key(prompt, seed) + ".jpg")
    if os.path.exists(path):
        try:
            return Image.open(path).convert("RGB")
        except Exception:
            pass
    acct, token = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip(), os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if _disabled or not acct or not token or _used >= BUDGET:
        return None
    _used += 1
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{MODEL}"
    # flux-1-schnell on Workers AI accepts only "prompt" and "steps" - any other field (e.g. "seed") is a 400
    # 4 steps: about half the free daily allowance per picture of 8 steps, nearly the same quality on flux-1-schnell
    body = {"prompt": f"{prompt}. {STYLE}. {NEGATIVE_HINT}"[:2000], "steps": STEPS}
    for attempt in range(3):
        try:
            r = requests.post(url, headers={"Authorization": f"Bearer {token}"}, json=body, timeout=90)
            if r.status_code in (401, 403):
                print(f"[aiart] Cloudflare refused the login ({r.status_code}) - check CLOUDFLARE_API_TOKEN; using fallback pictures")
                _disabled = True
                break
            if r.status_code == 429 or "daily" in r.text.lower() and "limit" in r.text.lower():
                print("[aiart] free daily allowance used up - the rest of today's pictures use the fallback look")
                _disabled = True
                break
            if r.status_code == 400:
                # a 400 never fixes itself on retry: show Cloudflare's own reason (e.g. wrong account ID) and stop asking
                print(f"[aiart] Cloudflare said 400: {r.text[:400]}")
                _disabled = True
                break
            r.raise_for_status()
            data = r.json()
            b64 = (data.get("result") or {}).get("image") if isinstance(data, dict) else None
            if not b64:
                raise ValueError(f"no image in reply: {str(data)[:200]}")
            img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
            if img.width < 256 or img.height < 256 or np.asarray(img).std() < 4:   # blank / broken picture
                raise ValueError("picture came back blank")
            img.save(path, quality=93)
            return img
        except Exception as e:
            print(f"[aiart] try {attempt + 1} failed: {str(e)[:200]}")
            time.sleep(3 * (attempt + 1))
    _failures += 1
    return None


def fallback(seed: int = 0, size: tuple[int, int] = (1024, 1024)) -> Image.Image:
    """Dark velvet background with a soft gold glow - used whenever an AI picture is missing."""
    w, h = size
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * rng.uniform(0.3, 0.7), h * rng.uniform(0.3, 0.6)
    d = np.sqrt(((xx - cx) / w) ** 2 + ((yy - cy) / h) ** 2)
    glow = np.clip(1.0 - d * 1.6, 0, 1) ** 2
    base = np.stack([12 + 70 * glow, 10 + 52 * glow, 8 + 22 * glow], axis=-1)
    base += rng.normal(0, 3.0, (h, w, 1))
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    for _ in range(3):                                     # faint gold arcs, like an old engraving
        r = rng.uniform(0.25, 0.6) * w
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(120, 92, 40), width=2)
    return img.filter(ImageFilter.GaussianBlur(1.2))


def enabled() -> bool:
    """Cloudflare pictures are set up for this run (keys present and not a practice run with budget 0)."""
    return bool(os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
                and BUDGET > 0)
