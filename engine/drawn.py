"""Pictures drawn by code - the last step of the visual chain, so a scene ALWAYS has a picture.

  map_picture(place)        a map with the country highlighted (and the city pinned, if known)
  card_picture(title, rows) a clean number card (rent, food, budget...) over a faint world map
  plain_picture(text)       a faint world map with a glowing globe - used if nothing else fits

No internet needed: country shapes and city points come from Natural Earth (public domain), stored in
assets/maps. Pictures are 1920x1080 PIL images; the caption is added on top later by photo.py, so everything
important is drawn in the upper 70% of the picture.
"""
from __future__ import annotations

import json
import math
import os
import re
import unicodedata
from functools import lru_cache

import cairocffi as cairo
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "assets", "maps")
FONT_TITLE = "Cinzel"
FONT_TEXT = "Liberation Serif"
W, H = 1920, 1080
OCEAN_TOP, OCEAN_BOT = (0.05, 0.12, 0.20), (0.02, 0.05, 0.10)
LAND, BORDER = (0.27, 0.31, 0.33), (0.45, 0.50, 0.52)
GOLD = (0.95, 0.72, 0.25)
PIN = (0.92, 0.25, 0.22)
WHITE = (0.97, 0.95, 0.91)

ALIASES = {"usa": "united states of america", "us": "united states of america", "united states": "united states of america",
           "america": "united states of america", "uk": "united kingdom", "england": "united kingdom",
           "britain": "united kingdom", "great britain": "united kingdom", "ivory coast": "cote d'ivoire",
           "czech republic": "czechia", "dr congo": "democratic republic of the congo", "congo": "republic of the congo",
           "south korea": "south korea", "korea": "south korea", "holland": "netherlands", "the netherlands": "netherlands",
           "uae": "united arab emirates", "dubai": "united arab emirates", "bahamas": "the bahamas",
           "east timor": "timor-leste", "swaziland": "eswatini", "burma": "myanmar", "turkiye": "turkey",
           "dominican rep": "dominican republic", "bosnia": "bosnia and herzegovina", "macedonia": "north macedonia"}


def _n(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9' -]", "", s).strip()


@lru_cache(maxsize=1)
def _countries() -> list[dict]:
    return json.load(open(os.path.join(MAPS, "countries.json")))


@lru_cache(maxsize=1)
def _cities() -> list:
    return json.load(open(os.path.join(MAPS, "cities.json")))


def find_country(name: str) -> dict | None:
    k = _n(name)
    if not k:
        return None
    k = ALIASES.get(k, k)
    for c in _countries():
        if k in (_n(c["name"]), _n(c["long"]), _n(c["admin"]), _n(c["iso"])):
            return c
    for c in _countries():                                   # "the republic of ghana" -> Ghana
        if len(_n(c["name"])) > 3 and re.search(r"\b" + re.escape(_n(c["name"])) + r"\b", k):
            return c
    return None


def find_city(name: str, country: dict | None = None):
    k = _n(name)
    if not k:
        return None
    best = None
    for nm, adm, lat, lon, pop in _cities():
        if _n(nm) == k and (country is None or _n(adm) in (_n(country["admin"]), _n(country["name"]), _n(country["long"]))):
            if best is None or pop > best[4]:
                best = (nm, adm, lat, lon, pop)
    return best


def parse_place(place: str):
    """'Medellin, Colombia' -> (city, country dict); 'Ghana' -> (None, Ghana); unknown -> (None, None)."""
    parts = [p.strip() for p in str(place or "").split(",") if p.strip()]
    if not parts:
        return None, None
    for i in range(len(parts) - 1, -1, -1):                  # the country is usually last
        c = find_country(parts[i])
        if c:
            city = find_city(parts[0], c) if i > 0 else None
            return city, c
    city = find_city(parts[0])
    return (city, find_country(city[1])) if city else (None, None)


# ------------------------------------------------------------------ drawing helpers
def _surface():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *OCEAN_TOP)
    g.add_color_stop_rgb(1, *OCEAN_BOT)
    ctx.set_source(g)
    ctx.paint()
    return s, ctx


def _to_pil(s) -> Image.Image:
    s.flush()
    buf = bytes(s.get_data())
    return Image.frombuffer("RGBA", (W, H), buf, "raw", "BGRA", 0, 1).convert("RGB")


def _wrap(lon: float, c_lon: float) -> float:
    d = (lon - c_lon + 180) % 360 - 180
    return c_lon + d


def _projector(c_lon, c_lat, span_lon, cx=W / 2, cy=H * 0.40):
    k = math.cos(math.radians(max(-70, min(70, c_lat))))
    scale = W * 0.9 / (span_lon * k)

    def p(lon, lat):
        return cx + (_wrap(lon, c_lon) - c_lon) * k * scale, cy - (lat - c_lat) * scale
    return p


def _draw_land(ctx, proj, highlight=None, alpha=1.0):
    for c in _countries():
        if c["iso"] == "ATA":                                  # Antarctica wraps the whole map edge: leave it out
            continue
        hot = highlight is not None and c is highlight
        for poly in c["polys"]:
            for ri, ring in enumerate(poly):
                ctx.new_path()
                pts = [proj(x, y) for x, y in ring]
                xs = [q[0] for q in pts]
                if max(xs) - min(xs) > W * 1.5:              # ring broken across the date line: skip it
                    continue
                ctx.move_to(*pts[0])
                for q in pts[1:]:
                    ctx.line_to(*q)
                ctx.close_path()
                if hot:
                    ctx.set_source_rgba(*GOLD, alpha)
                    ctx.fill_preserve()
                    ctx.set_source_rgba(1, 0.92, 0.7, alpha)
                    ctx.set_line_width(2.5)
                else:
                    ctx.set_source_rgba(*LAND, alpha)
                    ctx.fill_preserve()
                    ctx.set_source_rgba(*BORDER, alpha * 0.8)
                    ctx.set_line_width(1.0)
                ctx.stroke()


class _Ext:
    def __init__(self, xb, yb, w, h, *_):
        self.x_bearing, self.y_bearing, self.width, self.height = xb, yb, w, h


def _fonts_ready():
    """cairo finds fonts by name, so the channel's fonts are installed for the current user once."""
    import glob
    import shutil
    import subprocess
    dst = os.path.expanduser("~/.fonts")
    src = glob.glob(os.path.join(ROOT, "assets", "fonts", "*.ttf"))
    if src and not all(os.path.exists(os.path.join(dst, os.path.basename(f))) for f in src):
        os.makedirs(dst, exist_ok=True)
        for f in src:
            shutil.copy(f, dst)
        try:
            subprocess.run(["fc-cache", "-f"], capture_output=True, timeout=60)
        except Exception:
            pass


_fonts_ready()


def _text(ctx, txt, x, y, size, color=WHITE, font=FONT_TITLE, bold=True, center=True, shadow=True):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = _Ext(*ctx.text_extents(txt))
    while ext.width > W * 0.86 and size > 20:
        size -= 4
        ctx.set_font_size(size)
        ext = _Ext(*ctx.text_extents(txt))
    tx = x - ext.width / 2 - ext.x_bearing if center else x
    if shadow:
        ctx.set_source_rgba(0, 0, 0, 0.7)
        ctx.move_to(tx + 3, y + 4)
        ctx.show_text(txt)
    ctx.set_source_rgb(*color)
    ctx.move_to(tx, y)
    ctx.show_text(txt)
    return ext.width


def _bbox(country):
    lons, lats = [], []
    c_lon0 = None
    for poly in country["polys"]:
        for x, y in poly[0]:
            if c_lon0 is None:
                c_lon0 = x
            lons.append(_wrap(x, c_lon0))
            lats.append(y)
    return min(lons), max(lons), min(lats), max(lats)


def map_picture(place: str) -> Image.Image | None:
    """Country highlighted in gold, city pinned. None if the place is not on the map (caller moves on)."""
    city, country = parse_place(place)
    if not country:
        return None
    x0, x1, y0, y1 = _bbox(country)
    c_lon, c_lat = (x0 + x1) / 2, (y0 + y1) / 2
    span = max(28.0, min(150.0, (x1 - x0) * 2.6, ), (y1 - y0) * 4.2)
    span = min(span, 150.0)
    s, ctx = _surface()
    proj = _projector(c_lon, c_lat, span)
    _draw_land(ctx, proj, highlight=country)
    label_y = H * 0.12
    if city:
        px, py = proj(city[3], city[2])
        for r, a in ((34, 0.18), (22, 0.35)):
            ctx.arc(px, py, r, 0, 2 * math.pi)
            ctx.set_source_rgba(*PIN, a)
            ctx.fill()
        ctx.arc(px, py, 11, 0, 2 * math.pi)
        ctx.set_source_rgb(*PIN)
        ctx.fill_preserve()
        ctx.set_source_rgb(1, 1, 1)
        ctx.set_line_width(3)
        ctx.stroke()
        _text(ctx, city[0], px, py - 32, 44, WHITE, FONT_TEXT)
    _text(ctx, country["name"].upper(), W / 2, label_y, 76, GOLD)
    return _to_pil(s)


def _faint_world(ctx, alpha=0.35):
    proj = _projector(10, 15, 360, cy=H * 0.52)
    _draw_land(ctx, proj, alpha=alpha)


def card_picture(title: str, rows: list) -> Image.Image:
    """A clean card for numbers: title on top, then 'label .... value' rows (at most 6)."""
    s, ctx = _surface()
    _faint_world(ctx, 0.22)
    ctx.set_source_rgba(0.02, 0.04, 0.08, 0.72)
    ctx.rectangle(W * 0.17, H * 0.06, W * 0.66, H * 0.64)
    ctx.fill()
    ctx.set_source_rgba(*GOLD, 0.9)
    ctx.set_line_width(3)
    ctx.rectangle(W * 0.17, H * 0.06, W * 0.66, H * 0.64)
    ctx.stroke()
    _text(ctx, str(title or "").upper()[:40], W / 2, H * 0.16, 64, GOLD)
    rows = [r for r in (rows or []) if isinstance(r, (list, tuple)) and len(r) >= 2][:6]
    top, step = H * 0.27, (H * 0.40) / max(1, len(rows))
    step = min(step, 92)
    for i, (label, value, *_) in enumerate(rows):
        y = top + i * step + step * 0.55
        _text(ctx, str(label)[:28], W * 0.22, y, 50, WHITE, FONT_TEXT, bold=False, center=False)
        ctx.select_font_face(FONT_TEXT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(54)
        v = str(value)[:18]
        ext = _Ext(*ctx.text_extents(v))
        ctx.set_source_rgb(*GOLD)
        ctx.move_to(W * 0.78 - ext.width, y)
        ctx.show_text(v)
        ctx.set_source_rgba(1, 1, 1, 0.15)
        ctx.set_line_width(1.5)
        ctx.move_to(W * 0.22, y + 22)
        ctx.line_to(W * 0.78, y + 22)
        ctx.stroke()
    return _to_pil(s)


def plain_picture(text: str = "", seed: int = 0) -> Image.Image:
    """Always works: a faint world map with a soft glowing globe ring (and the place name, if any)."""
    s, ctx = _surface()
    _faint_world(ctx, 0.45)
    cx, cy = W * (0.35 + (seed % 7) * 0.05), H * 0.38
    for r, a in ((260, 0.06), (190, 0.10), (130, 0.16)):
        ctx.arc(cx, cy, r, 0, 2 * math.pi)
        ctx.set_source_rgba(*GOLD, a)
        ctx.fill()
    ctx.set_source_rgba(*GOLD, 0.8)
    ctx.set_line_width(3)
    ctx.arc(cx, cy, 130, 0, 2 * math.pi)
    ctx.stroke()
    for k in (-0.6, 0, 0.6):                                    # globe lines
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(max(0.05, 1 - abs(k)), 1)
        ctx.arc(0, 0, 130, 0, 2 * math.pi)
        ctx.restore()
        ctx.stroke()
    ctx.move_to(cx - 130, cy)
    ctx.line_to(cx + 130, cy)
    ctx.stroke()
    if text:
        _text(ctx, str(text).upper()[:40], W / 2, H * 0.12, 70, GOLD)
    return _to_pil(s)
