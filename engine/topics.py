"""Finds today's topic.

1. Searches YouTube for cleaning-business videos (starting, pricing, getting clients, hiring, growing) and keeps
   those with 30,000+ views - proof that owners and aspiring owners want the subject.
2. Gemini picks ONE topic for today that people clearly want - a similar subject, never a copy of someone's
   video and never a repeat of what this channel already covered.
"""
from __future__ import annotations

import datetime as dt

from .gemini import ask

PROMPT = """You are the head of content for the YouTube channel "{channel}": a channel for people who OWN or WANT TO
START a cleaning business (house cleaning, deep cleaning, move-in/move-out, Airbnb turnovers, small offices).
NOT cleaning tips for homeowners - every topic must help someone run or start a cleaning BUSINESS.
The team behind the channel runs a real cleaning company in New York and built the BookingGecko app.

Pillars (keep the channel balanced across them):
{pillars}

How often each pillar was used in the last 14 videos: {pillar_counts}

Videos this channel already made (never repeat the same topic with the same angle):
{done}

Videos from OTHER channels in this niche with {min_views}+ views (last {days} days). They prove what owners want to
watch. Make a SIMILAR subject with a fresh, more useful angle - never copy a title, script or structure:
{popular}

Pick ONE topic for today's ~{minutes}-minute video. It must:
- answer a real question cleaning business owners or aspiring owners search for (money, clients, pricing, hiring,
  problems, growth),
- be specific and clickable (a number, a price, a mistake, a script, a step-by-step plan),
- be practical: the viewer can use it this week,
- be honest: no "get rich quick" promises, no made-up income claims.
{promo}

Return JSON:
{{"topic": "...", "angle": "the single promise the video delivers, 1-2 sentences", "pillar": "the pillar, short name",
  "working_title": "...", "audience_question": "what the viewer wants to know",
  "inspired_by": ["video id", "..."], "why_now": "..."}}
"""

PILLAR_SHORT = ["Start", "Pricing & money", "Getting clients", "Running it", "Growth"]


_PILLAR_WORDS = [("Pricing & money", ["price", "pricing", "charge", "money", "profit", "$", "rate", "quote", "make"]),
                 ("Getting clients", ["client", "customer", "market", "google", "review", "lead", "flyer", "nextdoor", "airbnb host"]),
                 ("Running it", ["hire", "hiring", "employee", "cleaner", "checklist", "complaint", "no-show", "cancel", "paid"]),
                 ("Growth", ["grow", "scale", "team", "commercial", "contract", "office", "system", "expand"]),
                 ("Start", ["start", "begin", "first", "license", "insurance", "supplies", "llc", "launch"])]


def pillar_name(raw: str) -> str:
    """Gemini's pillar text -> one of the 5 fixed names (keeps balance counts clean)."""
    r = str(raw or "").strip()
    for p in PILLAR_SHORT:
        if r.lower() == p.lower():
            return p
    low = r.lower()
    for name, words in _PILLAR_WORDS:
        if any(w in low for w in words):
            return name
    return "Start"


def gather(yt, cfg: dict, run_n: int) -> list[dict]:
    tc = cfg["topics"]
    qs = tc["queries"]
    k = int(tc.get("searches_per_run", 4))
    start = (run_n * k) % len(qs)
    picks = [qs[(start + i) % len(qs)] for i in range(k)]
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=int(tc.get("lookback_days", 120)))
             ).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen, out = set(), []
    for q in picks:
        try:
            for v in yt.search_popular(q, after, 50):
                if v["id"] not in seen:
                    seen.add(v["id"])
                    v["query"] = q
                    out.append(v)
        except Exception as e:
            print(f"[topics] search '{q}' failed: {str(e)[:160]}")
    lo, hi = int(tc.get("min_views", 30000) or 0), int(tc.get("max_views", 0) or 0)   # hi 0 = no upper limit
    ok = lambda n: n >= lo and (not hi or n <= hi)
    inside = [v for v in out if ok(v["views"])]
    print(f"[topics] {len(inside)} of {len(out)} videos have {lo:,}+{f' to {hi:,}' if hi else ''} views "
          f"({len(picks)} searches: {picks})")
    if len(inside) < 5:                      # too few in range: use the closest ones instead
        inside = sorted(out, key=lambda v: 0 if ok(v["views"]) else
                        (lo - v["views"] if v["views"] < lo else v["views"] - hi))[:20]
    inside.sort(key=lambda v: v["views"], reverse=True)
    return inside[:45]


PROMO_RULE = """
TODAY IS A BOOKINGGECKO VIDEO (OWNER RULE: about 1 video in 5). Pick a business problem that BookingGecko clearly
solves for cleaning businesses - no-shows and last-minute cancellations, chasing payments, booking by text all day,
forgetting recurring clients, looking professional, managing cleaners and checklists, getting Google reviews.
The video still TEACHES how to solve the problem (useful even without the app), and shows BookingGecko as the
tool the channel's team uses. BookingGecko facts: {facts}"""


def is_promo_day(cfg: dict, history: list[dict]) -> bool:
    """OWNER RULE: about 1 video in every N (bookinggecko.every, default 5) is built around BookingGecko."""
    n = int((cfg.get("bookinggecko") or {}).get("every", 5) or 5)
    recent = history[-(n - 1):] if n > 1 else []
    return len(recent) >= n - 1 and not any(h.get("promo") for h in recent)


def choose(cfg: dict, history: list[dict], popular: list[dict], model: str) -> dict:
    promo = is_promo_day(cfg, history)
    promo_rule = PROMO_RULE.format(facts=" ".join(str((cfg.get("bookinggecko") or {}).get("facts", "")).split())) if promo else ""
    ch = cfg["channel"]
    recent = history[-14:]
    counts = {p: sum(1 for h in recent if h.get("pillar") == p) for p in PILLAR_SHORT}
    done = "\n".join(f'- {h.get("title", "")} ({h.get("topic", "")})' for h in history[-120:]) or "- nothing yet"
    pop = "\n".join(f'- id={v["id"]} | {v["views"]:,} views | "{v["title"]}" ({v["channel"]}, {v["published"]})'
                    for v in popular) or "- (search unavailable today: rely on what you know is in demand)"
    pillars = "\n".join(f"- {PILLAR_SHORT[i] if i < len(PILLAR_SHORT) else 'Other'}: {p}" for i, p in enumerate(ch["pillars"]))
    out = None
    for attempt in range(3):                       # Gemini can be busy or answer in the wrong shape: ask again
        out = ask(PROMPT.format(promo=promo_rule, channel=ch["name"], pillars=pillars, pillar_counts=counts, done=done, popular=pop,
                            days=cfg["topics"].get("lookback_days", 180), minutes=cfg["schedule"]["minutes"],
                            min_views=f"{int(cfg['topics'].get('min_views', 30000)):,}"),
              model, temperature=1.0)
        if isinstance(out, list):                  # the 'lite' fallback model sometimes wraps the answer in a list
            out = next((x for x in out if isinstance(x, dict) and x.get("topic")), None)
        if isinstance(out, dict) and not out.get("topic"):       # ...or inside one extra key
            out = next((v for v in out.values() if isinstance(v, dict) and v.get("topic")), out)
        if isinstance(out, dict) and out.get("topic"):
            break
        print(f"[topics] no usable topic from Gemini (try {attempt + 1} of 3) - asking again")
    if not isinstance(out, dict) or not out.get("topic"):
        raise RuntimeError("Gemini did not choose a topic")
    out["pillar"] = pillar_name(out.get("pillar"))
    out["popular_examples"] = [{"title": v["title"], "views": v["views"], "id": v["id"]}
                               for v in popular if v["id"] in set(out.get("inspired_by") or [])][:5]
    out["promo"] = promo
    print(f"[topics] today: {out['topic']}  [{out.get('pillar')}]" + ("  (BookingGecko video)" if promo else ""))
    return out
