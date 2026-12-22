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
DRAW_SCALE = 2560 * 1.14 / 1920      # owner rule: drawn sharp at the size the 1440p video shows them (with camera room)
PW, PH = round(W * DRAW_SCALE), round(H * DRAW_SCALE)


def _surface():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW, PH)
    ctx = cairo.Context(s)
    ctx.scale(DRAW_SCALE, DRAW_SCALE)        # all positions stay in 1920x1080 design units
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *OCEAN_TOP)
    g.add_color_stop_rgb(1, *OCEAN_BOT)
    ctx.set_source(g)
    ctx.paint()
    return s, ctx


def _to_pil(s) -> Image.Image:
    s.flush()
    buf = bytes(s.get_data())
    return Image.frombuffer("RGBA", (PW, PH), buf, "raw", "BGRA", 0, 1).convert("RGB")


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


def _sparkle(ctx, x, y, r, col, a=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.set_source_rgba(*col, a)
    ctx.move_to(0, -r)
    ctx.curve_to(r * .15, -r * .15, r * .15, -r * .15, r, 0)
    ctx.curve_to(r * .15, r * .15, r * .15, r * .15, 0, r)
    ctx.curve_to(-r * .15, r * .15, -r * .15, r * .15, -r, 0)
    ctx.curve_to(-r * .15, -r * .15, -r * .15, -r * .15, 0, -r)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def _bottle(ctx, cx, cy, sc):
    """The Cleaning Boss icon: a spray bottle wearing a crown."""
    u = sc / 100.0
    TEAL = (0.10, 0.76, 0.69)
    NAVY = (0.06, 0.15, 0.26)
    x0, y0, w, h, r = cx - 30 * u, cy - 5 * u, 60 * u, 75 * u, 12 * u
    ctx.set_source_rgb(*TEAL)
    ctx.new_path()
    ctx.arc(x0 + w - r, y0 + h - r, r, 0, math.pi / 2)
    ctx.arc(x0 + r, y0 + h - r, r, math.pi / 2, math.pi)
    ctx.line_to(x0, y0 + 10 * u)
    ctx.curve_to(x0, y0, x0 + 5 * u, y0 - 6 * u, x0 + 12 * u, y0 - 8 * u)
    ctx.line_to(x0 + w - 12 * u, y0 - 8 * u)
    ctx.curve_to(x0 + w - 5 * u, y0 - 6 * u, x0 + w, y0, x0 + w, y0 + 10 * u)
    ctx.close_path()
    ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .9)
    ctx.rectangle(x0 + 10 * u, y0 + 25 * u, w - 20 * u, 22 * u)
    ctx.fill()
    ctx.set_source_rgb(*NAVY)
    ctx.rectangle(x0 + 16 * u, y0 + 33 * u, w - 32 * u, 6 * u)
    ctx.fill()
    ctx.set_source_rgb(1, 1, 1)
    ctx.rectangle(cx - 12 * u, y0 - 22 * u, 24 * u, 15 * u)
    ctx.fill()
    ctx.new_path()
    ctx.move_to(cx - 26 * u, y0 - 22 * u)
    ctx.line_to(cx + 20 * u, y0 - 22 * u)
    ctx.line_to(cx + 26 * u, y0 - 36 * u)
    ctx.line_to(cx - 30 * u, y0 - 36 * u)
    ctx.close_path()
    ctx.fill()
    ctx.rectangle(cx - 46 * u, y0 - 36 * u, 20 * u, 8 * u)
    ctx.fill()
    ctx.set_source_rgb(*GOLD)
    by = y0 - 40 * u
    ctx.new_path()
    for px, py in [(-26, 0), (-30, -26), (-14, -12), (0, -32), (14, -12), (30, -26), (26, 0)]:
        ctx.line_to(cx + px * u, by + py * u)
    ctx.close_path()
    ctx.fill()
    _sparkle(ctx, cx + 48 * u, y0 + 5 * u, 14 * u, GOLD)
    _sparkle(ctx, cx + 40 * u, y0 + 40 * u, 8 * u, WHITE, .9)


def plain_picture(text: str = "", seed: int = 0) -> Image.Image:
    """Always works: The Cleaning Boss brand card (navy, soft light, sparkles, the spray-bottle icon) - used only
    when no Pixabay footage fits the scene (never a random clip)."""
    import random
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW, PH)
    ctx = cairo.Context(s)
    ctx.scale(DRAW_SCALE, DRAW_SCALE)
    g = cairo.LinearGradient(0, 0, W, H)
    g.add_color_stop_rgb(0, 0.02, 0.07, 0.14)
    g.add_color_stop_rgb(0.5, 0.06, 0.15, 0.26)
    g.add_color_stop_rgb(1, 0.02, 0.07, 0.14)
    ctx.set_source(g)
    ctx.paint()
    ctx.set_source_rgba(0.10, 0.76, 0.69, 0.07)
    for k in range(6):
        x = 100 + k * 360
        ctx.move_to(x, 0)
        ctx.line_to(x + 140, 0)
        ctx.line_to(x - 220, H)
        ctx.line_to(x - 360, H)
        ctx.close_path()
        ctx.fill()
    rnd = random.Random(seed)
    for _ in range(26):
        _sparkle(ctx, rnd.uniform(0, W), rnd.uniform(0, H * 0.68), rnd.uniform(5, 14),
                 GOLD if rnd.random() < .5 else WHITE, rnd.uniform(.25, .6))
    _bottle(ctx, W * (0.42 + (seed % 5) * 0.04), H * 0.36, 260)
    if text:
        _text(ctx, str(text).upper()[:40], W / 2, H * 0.12, 70, GOLD)
    return _to_pil(s)


# ---------------------------------------------------------------- illustrations drawn by code (no Pixabay fit)
TEAL_C = (0.10, 0.76, 0.69)
NAVY_C = (0.06, 0.15, 0.26)
ILLUSTRATIONS = {          # kind: words in the narration that call for it (first match wins)
    "money":     ["price", "pricing", "charge", "$", "dollar", "money", "profit", "pay", "paid", "payment", "rate", "cost", "income", "earn"],
    "calendar":  ["schedule", "calendar", "book", "booking", "appointment", "recurring", "weekly", "every week", "monday", "date"],
    "stars":     ["review", "reviews", "rating", "stars", "referral", "happy client", "trust", "reputation"],
    "growth":    ["grow", "growth", "scale", "more clients", "double", "expand", "contract", "commercial"],
    "clock":     ["no-show", "no-shows", "cancel", "cancellation", "late", "on time", "waste time", "hours", "deadline"],
    "phone":     ["phone", "call", "text", "app", "message", "dm", "online", "website", "google", "instagram", "facebook"],
    "checklist": ["checklist", "step", "steps", "list", "plan", "process", "system", "quality", "license", "insurance"],
    "team":      ["hire", "hiring", "team", "cleaners", "employee", "staff", "crew", "worker", "partner"],
    "house":     ["home", "house", "client", "customer", "apartment", "airbnb", "move-out", "move out", "deep clean"],
}


def illustration_kind(text: str, avoid: str = "") -> str:
    t = " " + str(text or "").lower() + " "
    hits = [k for k, words in ILLUSTRATIONS.items()
            if any((w in t) if not w[0].isalnum() else re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t) for w in words)]
    hits = [k for k in hits if k != avoid]
    if hits:
        return hits[0]
    return "bottle" if avoid != "bottle" else "house"


def _rrect(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _draw_kind(ctx, kind, cx, cy, u):
    lw = 9 * u
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if kind == "money":
        for i, dx in enumerate((-70, 0, 70)):                 # stack of coins + dollar sign
            for k in range(3 + i):
                ctx.set_source_rgb(*GOLD)
                ctx.save(); ctx.translate(cx + dx * u, cy + 90 * u - k * 26 * u); ctx.scale(1, .35)
                ctx.arc(0, 0, 55 * u, 0, 2 * math.pi); ctx.restore(); ctx.fill()
                ctx.set_source_rgba(0, 0, 0, .25)
                ctx.save(); ctx.translate(cx + dx * u, cy + 90 * u - k * 26 * u); ctx.scale(1, .35)
                ctx.arc(0, 0, 55 * u, 0, 2 * math.pi); ctx.restore(); ctx.set_line_width(3 * u); ctx.stroke()
        _text(ctx, "$", cx, cy - 40 * u, 150 * u, TEAL_C, FONT_TITLE)
    elif kind == "calendar":
        ctx.set_source_rgb(1, 1, 1); _rrect(ctx, cx - 150 * u, cy - 120 * u, 300 * u, 260 * u, 24 * u); ctx.fill()
        ctx.set_source_rgb(*TEAL_C); _rrect(ctx, cx - 150 * u, cy - 120 * u, 300 * u, 70 * u, 24 * u); ctx.fill()
        for r in range(3):
            for c in range(4):
                x, y = cx - 115 * u + c * 70 * u, cy - 25 * u + r * 52 * u
                ctx.set_source_rgb(*(GOLD if (r, c) in ((0, 1), (1, 3), (2, 0)) else (0.85, 0.89, 0.92)))
                _rrect(ctx, x, y, 50 * u, 36 * u, 8 * u); ctx.fill()
        ctx.set_source_rgb(*NAVY_C); ctx.set_line_width(7 * u)                   # check on a booked day
        ctx.move_to(cx - 38 * u, cy - 8 * u); ctx.line_to(cx - 28 * u, cy + 2 * u); ctx.line_to(cx - 10 * u, cy - 18 * u); ctx.stroke()
    elif kind == "phone":
        ctx.set_source_rgb(1, 1, 1); _rrect(ctx, cx - 85 * u, cy - 150 * u, 170 * u, 300 * u, 28 * u); ctx.fill()
        ctx.set_source_rgb(*NAVY_C); _rrect(ctx, cx - 72 * u, cy - 125 * u, 144 * u, 240 * u, 12 * u); ctx.fill()
        for k, wdt in enumerate((100, 80, 110)):                                  # chat bubbles / bookings
            ctx.set_source_rgb(*(TEAL_C if k != 1 else GOLD))
            _rrect(ctx, cx - 58 * u + (k == 1) * 20 * u, cy - 100 * u + k * 62 * u, wdt * u, 42 * u, 14 * u); ctx.fill()
        _sparkle(ctx, cx + 120 * u, cy - 120 * u, 26 * u, GOLD)
    elif kind == "checklist":
        ctx.set_source_rgb(1, 1, 1); _rrect(ctx, cx - 130 * u, cy - 150 * u, 260 * u, 300 * u, 20 * u); ctx.fill()
        for k in range(4):
            y = cy - 100 * u + k * 62 * u
            ctx.set_source_rgb(*TEAL_C); _rrect(ctx, cx - 100 * u, y, 36 * u, 36 * u, 6 * u); ctx.fill()
            if k < 3:
                ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(6 * u)
                ctx.move_to(cx - 92 * u, y + 18 * u); ctx.line_to(cx - 84 * u, y + 27 * u); ctx.line_to(cx - 70 * u, y + 9 * u); ctx.stroke()
            ctx.set_source_rgb(0.78, 0.83, 0.88); _rrect(ctx, cx - 45 * u, y + 10 * u, 140 * u, 16 * u, 8 * u); ctx.fill()
    elif kind == "team":
        for dx, col, s in ((-110, TEAL_C, .85), (110, TEAL_C, .85), (0, GOLD, 1.0)):
            ctx.set_source_rgb(*col)
            ctx.arc(cx + dx * u, cy - 60 * u * s, 42 * u * s, 0, 2 * math.pi); ctx.fill()
            ctx.save(); ctx.translate(cx + dx * u, cy + 70 * u); ctx.scale(1, .9)
            ctx.arc(0, 0, 80 * u * s, math.pi, 2 * math.pi); ctx.restore(); ctx.fill()
    elif kind == "stars":
        for k, dx in enumerate((-150, -75, 0, 75, 150)):
            ctx.set_source_rgb(*GOLD)
            ctx.new_path()
            for j in range(10):
                r = (34 if j % 2 == 0 else 15) * u
                a = -math.pi / 2 + j * math.pi / 5
                ctx.line_to(cx + dx * u + r * math.cos(a), cy + r * math.sin(a))
            ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); _rrect(ctx, cx - 160 * u, cy + 60 * u, 320 * u, 60 * u, 16 * u); ctx.fill()
        ctx.set_source_rgb(0.78, 0.83, 0.88); _rrect(ctx, cx - 135 * u, cy + 82 * u, 220 * u, 16 * u, 8 * u); ctx.fill()
    elif kind == "growth":
        for k, hgt in enumerate((70, 120, 170, 230)):
            ctx.set_source_rgb(*(TEAL_C if k < 3 else GOLD))
            _rrect(ctx, cx - 150 * u + k * 80 * u, cy + 120 * u - hgt * u, 55 * u, hgt * u, 8 * u); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(9 * u)
        ctx.move_to(cx - 150 * u, cy + 20 * u); ctx.line_to(cx - 40 * u, cy - 30 * u); ctx.line_to(cx + 30 * u, cy - 10 * u)
        ctx.line_to(cx + 150 * u, cy - 130 * u); ctx.stroke()
        ctx.move_to(cx + 110 * u, cy - 135 * u); ctx.line_to(cx + 152 * u, cy - 132 * u); ctx.line_to(cx + 150 * u, cy - 90 * u); ctx.stroke()
    elif kind == "clock":
        ctx.set_source_rgb(1, 1, 1); ctx.arc(cx, cy, 140 * u, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(*TEAL_C); ctx.set_line_width(14 * u); ctx.arc(cx, cy, 140 * u, 0, 2 * math.pi); ctx.stroke()
        ctx.set_source_rgb(*NAVY_C); ctx.set_line_width(12 * u)
        ctx.move_to(cx, cy); ctx.line_to(cx, cy - 90 * u); ctx.stroke()
        ctx.move_to(cx, cy); ctx.line_to(cx + 65 * u, cy + 30 * u); ctx.stroke()
        for k in range(12):
            a = k * math.pi / 6
            ctx.set_source_rgb(*GOLD) if k % 3 == 0 else ctx.set_source_rgb(0.7, 0.75, 0.8)
            ctx.arc(cx + 112 * u * math.cos(a), cy + 112 * u * math.sin(a), 7 * u, 0, 2 * math.pi); ctx.fill()
    elif kind == "house":
        ctx.set_source_rgb(1, 1, 1); ctx.rectangle(cx - 130 * u, cy - 30 * u, 260 * u, 170 * u); ctx.fill()
        ctx.set_source_rgb(*TEAL_C); ctx.new_path(); ctx.move_to(cx - 165 * u, cy - 20 * u); ctx.line_to(cx, cy - 150 * u)
        ctx.line_to(cx + 165 * u, cy - 20 * u); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*GOLD); _rrect(ctx, cx - 30 * u, cy + 50 * u, 60 * u, 90 * u, 6 * u); ctx.fill()
        ctx.set_source_rgb(*NAVY_C); ctx.rectangle(cx - 105 * u, cy + 10 * u, 50 * u, 45 * u); ctx.fill()
        ctx.rectangle(cx + 55 * u, cy + 10 * u, 50 * u, 45 * u); ctx.fill()
        _sparkle(ctx, cx + 150 * u, cy - 120 * u, 30 * u, GOLD); _sparkle(ctx, cx - 160 * u, cy + 100 * u, 18 * u, WHITE, .9)
    else:
        _bottle(ctx, cx, cy + 30 * u, 260 * u)


def illustration(text: str, seed: int = 0, avoid: str = ""):
    """A clean, on-brand drawing that matches what the narrator says (money, calendar, phone, checklist, team,
    reviews, growth, time, house, or the spray bottle). Returns (picture, kind). Never fails."""
    import random
    kind = illustration_kind(text, avoid)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW, PH)
    ctx = cairo.Context(s)
    ctx.scale(DRAW_SCALE, DRAW_SCALE)
    g = cairo.LinearGradient(0, 0, W, H)
    g.add_color_stop_rgb(0, 0.02, 0.07, 0.14)
    g.add_color_stop_rgb(0.5, 0.06, 0.15, 0.26)
    g.add_color_stop_rgb(1, 0.02, 0.07, 0.14)
    ctx.set_source(g)
    ctx.paint()
    ctx.set_source_rgba(*TEAL_C, 0.12)
    ctx.arc(W * 0.5, H * 0.36, 330, 0, 2 * math.pi)
    ctx.fill()
    rnd = random.Random(seed)
    for _ in range(18):
        _sparkle(ctx, rnd.uniform(0, W), rnd.uniform(0, H * 0.66), rnd.uniform(5, 13),
                 GOLD if rnd.random() < .5 else WHITE, rnd.uniform(.25, .55))
    _draw_kind(ctx, kind, W * 0.5, H * 0.36, 1.25)
    return _to_pil(s), kind


def bookinggecko_card(seed: int = 0) -> Image.Image:
    """OWNER RULE: whenever the narrator talks about BookingGecko, the screen shows the real BookingGecko logo
    (assets/brand/bookinggecko_logo.png) on a clean light background, with a slow camera move like other scenes."""
    import random
    from PIL import ImageDraw
    W, H, k = PW, PH, DRAW_SCALE                          # drawn at full size (owner rule: crystal clear)
    bg = Image.new("RGB", (W, H), (244, 251, 246))
    d = ImageDraw.Draw(bg)
    rnd = random.Random(seed)
    for _ in range(14):                                    # soft mint dots
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H * 0.7), rnd.uniform(8, 26) * k
        d.ellipse([x - r, y - r, x + r, y + r], fill=(214, 241, 226))
    logo = Image.open(os.path.join(ROOT, "assets", "brand", "bookinggecko_logo.png")).convert("RGBA")
    px = logo.load()                                       # the file's white background becomes transparent
    for yy in range(logo.height):
        for xx in range(logo.width):
            r, g, b, a = px[xx, yy]
            if r > 245 and g > 245 and b > 245:
                px[xx, yy] = (r, g, b, 0)
    bbox = logo.getbbox()
    if bbox:
        logo = logo.crop(bbox)
    lw = int(W * 0.62)
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    bg.paste(logo, ((W - lw) // 2, int(H * 0.36 - logo.height / 2)), logo)
    return bg
