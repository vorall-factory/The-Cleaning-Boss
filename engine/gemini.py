"""Gemini (free tier) JSON helper with model fallbacks and retries."""
from __future__ import annotations

import json
import os
import time

import requests

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def ask(prompt: str, model: str = "gemini-flash-latest", temperature: float = 1.0) -> dict | None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    errors = []
    for m in dict.fromkeys([model, "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-pro-latest"]):
        last = None
        for attempt in range(4):
            try:
                r = requests.post(URL.format(model=m), params={"key": key}, timeout=300, json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": temperature,
                                         "maxOutputTokens": 32768},
                })
                if r.status_code == 404:
                    last = f"{m}: 404"
                    break
                if r.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                    last = f"{m}: {r.status_code}"
                    time.sleep(20 * (attempt + 1))
                    continue
                r.raise_for_status()
                print(f"[gemini] {m}: answered", flush=True)
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except requests.exceptions.RequestException as e:   # timeout / dropped connection
                last = f"{m}: {e}".replace(key, "***")
                if attempt < 3:
                    time.sleep(30 * (attempt + 1))      # Google busy: wait, then try the same model again
                    continue
                break
            except Exception as e:
                print(f"[gemini] {m}: retry ({str(e)[:80]})", flush=True)
                last = f"{m}: {e}".replace(key, "***")
                if attempt < 3 and "JSON" in str(e):
                    continue          # truncated/invalid JSON: ask again
                break
        errors.append(last)
    print("[gemini] failed:", " | ".join(e for e in errors if e))
    return None


def look(prompt: str, images: list[bytes], model: str = "gemini-flash-lite-latest") -> dict | None:
    """Gemini LOOKS at pictures (JPEG bytes) and answers in JSON. None if it can't answer. Never raises.
    Uses the 'lite' model first: it has a much bigger free daily allowance, so ~20 footage checks a day never
    eat into the allowance the writing steps (and the other channels sharing the key) need."""
    import base64
    key = os.environ.get("GEMINI_API_KEY")
    if not key or not images:
        return None
    parts = [{"text": prompt}]
    for i, b in enumerate(images):
        parts.append({"text": f"PICTURE {i}:"})
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(b).decode()}})
    for m in dict.fromkeys([model, "gemini-flash-latest"]):
        for attempt in range(3):
            try:
                r = requests.post(URL.format(model=m), params={"key": key}, timeout=180, json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1,
                                         "maxOutputTokens": 8192}})
                if r.status_code == 404:
                    break
                if r.status_code in (429, 500, 502, 503, 504):
                    time.sleep(15 * (attempt + 1))
                    continue
                r.raise_for_status()
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                print(f"[look] {m}: {str(e)[:100]}".replace(key, "***"))
                time.sleep(5)
    return None
