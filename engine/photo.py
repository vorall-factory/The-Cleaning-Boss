"""Turns one scene (video clip or picture + caption) into video frames - The Cleaning Boss look.

Full-bleed footage (a real clip, or a picture with a slow camera move), a dark fade at the bottom,
a white serif caption with the key words underlined in warm gold, and a small globe seal.

Safety layers so a broken picture is never posted:
  1. Every scene ALWAYS has a background: the Pixabay clip or photo, or a picture drawn by code.
  2. check_frame(): real frames are inspected (picture not blank, caption visible); a failure stops the run
     before anything is uploaded.

Frames are BGRA uint8 arrays, which ffmpeg takes as `-pix_fmt bgra`.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_CAPTION = os.path.join(ROOT, "assets", "fonts", "PlayfairDisplay.ttf")
F_TITLE = os.path.join(ROOT, "assets", "fonts", "Cinzel.ttf")
F_SAFE = os.path.join(ROOT, "assets", "fonts", "LiberationSerif-Bold.ttf")
WHITE = (245, 240, 230)
GOLD = (242, 184, 64)

# OWNER RULE (Dec 22 2026): crystal clear even on a 55-inch TV - the main video is 1440p. The 16:9 layouts are
# written in 1920x1080 design units and scaled by UP; the camera move only ever shrinks the picture (see _cover).
UP = 2560 / 1920


def _up(v):
    return tuple(int(round(x * UP)) for x in v)


# layout -> canvas size, caption box (x, y, w, h), max font size, font
LAYOUTS = {
    "full":     (_up((1920, 1080)), _up((180, 770, 1560, 250)), round(92 * UP), F_CAPTION),
    "center":   (_up((1920, 1080)), _up((240, 230, 1440, 620)), round(124 * UP), F_TITLE),
    "vertical": ((1080, 1920), (70, 1180, 940, 520), 104, F_CAPTION),
    "thumb":    ((1280, 720), (50, 70, 660, 580), 150, F_TITLE),
}


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        f = ImageFont.truetype(path, size)
        try:
            f.set_variation_by_name("Bold")
        except Exception:
            pass
        return f
    except Exception:
        return ImageFont.truetype(F_SAFE, size)


def _fit(text: str, w: int, h: int, max_size: int, path: str):
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    size = max_size
    while size > 26:
        f = _font(path, size)
        lines, cur = [], []
        for wd in text.split():
            t = " ".join(cur + [wd])
            if d.textlength(t, font=f) <= w or not cur:
                cur.append(wd)
            else:
                lines.append(cur)
                cur = [wd]
        if cur:
            lines.append(cur)
        lh = int(size * 1.2)
        if len(lines) * lh <= h and max(d.textlength(" ".join(l), font=f) for l in lines) <= w:
            return f, lines, lh, size
        size -= 4
    return _font(path, 26), [text.split()], 32, 26


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9$%']", "", w.lower().replace("’", "'"))


def _cover(img: Image.Image, w: int, h: int, extra: float = 1.14) -> np.ndarray:
    """Scale/crop the picture to fill (w*extra, h*extra) - the margin lets the camera move. Returns BGR."""
    W, H = int(w * extra), int(h * extra)
    s = max(W / img.width, H / img.height)
    im = img.resize((max(W, int(img.width * s + 0.5)), max(H, int(img.height * s + 0.5))), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, max(0, int((im.height - H) * 0.35))
    im = im.crop((x0, y0, x0 + W, y0 + H))
    out = np.ascontiguousarray(np.asarray(im)[..., ::-1])
    if s > 1.2:                       # enlarged picture: a gentle unsharp mask brings back edge crispness
        soft = cv2.GaussianBlur(out, (0, 0), 0.8 * s)
        out = cv2.addWeighted(out, 1.45, soft, -0.45, 0)
    return out


@lru_cache(maxsize=96)
def overlay(text: str, underline: str, layout: str):
    """Everything drawn on top of the picture (dark fade + caption + underline + seal), as a
    premultiplied BGR image plus its 0-255 alpha - so each frame is one fast blend."""
    (cw, ch), (bx, by, bw, bh), mx, fpath = LAYOUTS[layout]
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    a = np.zeros((ch, cw), np.float32)
    if layout == "center":
        a[:] = 0.72
    elif layout == "thumb":
        xx = np.linspace(0, 1, cw, dtype=np.float32)[None, :]
        a[:] = np.clip(1.25 - xx * 1.5, 0, 0.94)
    else:                                                         # fade to black behind the caption
        y0 = by - int(ch * 0.22)
        yy = np.clip((np.arange(ch, dtype=np.float32) - y0) / (ch - y0), 0, 1)[:, None]
        a[:] = np.clip(yy ** 1.3 * 0.9, 0, 0.9)
    shade = Image.fromarray((a * 255).astype(np.uint8), "L")
    img.paste(Image.new("RGBA", (cw, ch), (4, 3, 2, 255)), (0, 0), shade)
    d = ImageDraw.Draw(img)
    if text:
        f, lines, lh, size = _fit(text, bw, bh, mx, fpath)
        y = by + (bh - len(lines) * lh) // 2
        targets = [_norm(x) for x in underline.split()] if underline else []
        flat = [(li, wi, wd) for li, l in enumerate(lines) for wi, wd in enumerate(l)]
        spans = []
        for i in range(len(flat) - len(targets) + 1 if targets else 0):
            if [_norm(flat[i + k][2]) for k in range(len(targets))] == targets:
                spans = [(flat[i + k][0], flat[i + k][1]) for k in range(len(targets))]
                break
        for li, l in enumerate(lines):
            line = " ".join(l)
            lw = d.textlength(line, font=f)
            x = bx if layout == "thumb" else bx + (bw - lw) / 2
            d.text((x + 3, y + 4), line, font=f, fill=(0, 0, 0, 200))          # soft shadow
            run = None
            for wi, wd in enumerate(l):
                x0 = x + d.textlength(" ".join(l[:wi]) + (" " if wi else ""), font=f)
                x1 = x0 + d.textlength(wd.rstrip(".,!?;:"), font=f)
                hot = (li, wi) in spans
                d.text((x0, y), wd, font=f, fill=(GOLD if hot and layout == "thumb" else WHITE) + (255,))
                if hot:
                    run = (run[0], x1) if run else (x0, x1)
            if run and layout != "thumb":
                uy = y + size * 1.12
                d.line([(run[0], uy), (run[1], uy)], fill=GOLD + (255,), width=max(4, int(size * 0.07)))
            y += lh
    if layout != "thumb":                                            # small globe seal, top left
        s = 1.3 if layout == "vertical" else cw / 1920
        r = int(30 * s)
        cx, cy = int(70 * s), int(70 * s)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD + (200,), width=max(3, round(3 * s)))
        d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=GOLD + (170,), width=2)   # globe lines
        d.line([(cx - r, cy), (cx + r, cy)], fill=GOLD + (170,), width=2)
    arr = np.asarray(img, np.float32)
    alpha = arr[..., 3:4] / 255.0
    pre = (arr[..., 2::-1] * alpha).astype(np.uint8)                  # premultiplied BGR
    inv = ((1.0 - alpha) * 255).astype(np.uint8).repeat(3, axis=2)
    return pre, inv


class PhotoCard:
    """One scene: picture + caption, rendered for any time t (needs the scene's duration for the camera move)."""

    def __init__(self, image: Image.Image, caption: str, underline: str = "", layout: str = "full",
                 seed: int = 0, duration: float = 6.0):
        self.layout = layout if layout in LAYOUTS else "full"
        (self.w, self.h) = LAYOUTS[self.layout][0]
        self.caption = (caption or "").strip()
        self.underline = (underline or "").strip()
        self.duration = max(1.0, float(duration))
        self.bg = _cover(image, self.w, self.h)
        if self.layout == "center":
            self.bg = cv2.GaussianBlur(self.bg, (0, 0), 6)
        rng = np.random.default_rng(seed)
        z0, z1 = (1.0, 1.09) if rng.random() < 0.6 else (1.09, 1.0)   # slow push in, or pull back
        self.zoom = (z0, z1)
        self.pan = rng.uniform(-1, 1, 2) * 0.5
        self._out = np.empty((self.h, self.w, 4), np.uint8)
        self._out[..., 3] = 255

    def _bg(self, t: float) -> np.ndarray:
        p = min(1.0, max(0.0, t / self.duration))
        p = p * p * (3 - 2 * p)                                        # ease in/out
        z = self.zoom[0] + (self.zoom[1] - self.zoom[0]) * p
        H, W = self.bg.shape[:2]
        s = z * self.w / W                                             # picture is z x the canvas width
        mx = (W * s - self.w) / 2
        my = (H * s - self.h) / 2
        tx = -mx * (1 + self.pan[0] * (2 * p - 1) * 0.6)
        ty = -my * (1 + self.pan[1] * (2 * p - 1) * 0.6)
        M = np.float32([[s, 0, tx], [0, s, ty]])
        return cv2.warpAffine(self.bg, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def frame(self, t: float, intro: bool = True) -> np.ndarray:
        bg = self._bg(t)
        pre, inv = overlay(self.caption, self.underline, self.layout)
        k = min(1.0, max(0.0, (t - 0.05) / 0.4)) if intro else 1.0     # caption fades in
        if k >= 1.0:
            rgb = cv2.add(cv2.multiply(bg, inv, scale=1 / 255), pre)
        else:
            inv_k = (255 - (255 - inv.astype(np.uint16)) * k).astype(np.uint8)
            rgb = cv2.add(cv2.multiply(bg, inv_k, scale=1 / 255), (pre * k).astype(np.uint8))
        f = min(1.0, t / 0.3) if intro else 1.0                         # soft fade from black
        if f < 1.0:
            rgb = (rgb * f).astype(np.uint8)
        self._out[..., :3] = rgb
        return self._out


class ClipCard(PhotoCard):
    """One scene shown over a real video clip (Pixabay). Frames are read in order from ffmpeg, which scales and
    crops the clip to the canvas (vertical: the clip sits in the middle over a blurred copy of itself) and loops it
    if the scene is longer than the clip. If the clip can't be read, the scene falls back to its preview picture."""

    def __init__(self, path: str, preview: Image.Image, caption: str, underline: str = "", layout: str = "full",
                 seed: int = 0, duration: float = 6.0, fps: int = 24, offset: float = 0.0):
        super().__init__(preview, caption, underline, layout, seed, duration)
        self.path, self.fps, self.offset = path, fps, max(0.0, float(offset))
        self._proc = None
        self._last = None
        self._idx = -1
        self._dead = False

    def _start(self):
        w, h = self.w, self.h
        import subprocess
        try:                                              # continue inside the clip (wrap around if it is short)
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      self.path], capture_output=True, text=True, timeout=30).stdout.strip() or 0)
            self.offset = self.offset % d if d > 1 else 0.0
        except Exception:
            self.offset = 0.0
        if self.layout == "vertical":
            vf = (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},boxblur=24:2,"
                  f"eq=brightness=-0.08[bg];[b]scale={w}:-2:flags=lanczos[fg];[bg][fg]overlay=0:(H-h)/2-{int(h * 0.12)},fps={self.fps}")
        else:
            vf = f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={self.fps}"
        cmd = ["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-ss", f"{self.offset:.2f}", "-i", self.path,
               "-t", f"{self.duration + 1:.2f}",
               "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
        import subprocess
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def _bg(self, t: float) -> np.ndarray:
        want = int(round(t * self.fps))
        if self._dead:
            return super()._bg(t)
        if self._proc is None:
            self._start()
        n = self.w * self.h * 3
        while self._idx < want:
            buf = self._proc.stdout.read(n)
            if len(buf) < n:
                if self._last is None:                    # clip unreadable: use its preview picture instead
                    self._dead = True
                    return super()._bg(t)
                break
            self._last = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)
            self._idx += 1
        bg = self._last
        if self.layout == "center":
            small = cv2.resize(bg, (self.w // 4, self.h // 4), interpolation=cv2.INTER_AREA)
            bg = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2), (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        return bg

    def close(self):
        if self._proc:
            try:
                self._proc.kill()
                self._proc.wait(timeout=5)
            except Exception:
                pass
            self._proc = None


def check_frame(card: PhotoCard, frame: np.ndarray, t: float) -> list[str]:
    """Look at a finished frame: the picture must not be blank and the caption must really be there."""
    out = []
    if t >= 0.5 and frame[..., :3].std() < 6:
        out.append("picture is blank")
    if card.caption and t >= 0.6:
        bx, by, bw, bh = LAYOUTS[card.layout][1]
        box = frame[by:by + bh, bx:bx + bw, :3]
        if int((box.min(axis=2) > 200).sum()) < 300:
            out.append("caption missing")
    return out


def thumbnail(image: Image.Image, text: str, underline: str, path: str):
    w, h = LAYOUTS["thumb"][0]
    bg = _cover(image, w, h, extra=1.0)
    pre, inv = overlay(text, underline, "thumb")
    rgb = cv2.add(cv2.multiply(bg, inv, scale=1 / 255), pre)
    if rgb.std() < 6:
        raise RuntimeError("thumbnail came out blank")
    Image.fromarray(rgb[..., ::-1].copy()).save(path, quality=92)
