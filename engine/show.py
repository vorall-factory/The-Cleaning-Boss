"""The show's settings and folders."""
import os

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = {"short": (1080, 1920), "long": (1920, 1080)}


def path(*parts: str) -> str:
    return os.path.join(ROOT, *parts)


def out(name: str) -> str:
    os.makedirs(path("out"), exist_ok=True)
    return path("out", name)


def short_lengths(day) -> list[int]:
    """How long each of the day's Shorts is, in posting order. 1:35 and 2:50 take turns, and the next day they swap places,
    so both get the same hours and the views tell which length works better."""
    a, b = sorted(CONFIG["short"]["seconds"])
    return [(a, b)[(i + day.toordinal() + 1) % 2] for i in range(CONFIG["short"]["a_day"])]


CONFIG = yaml.safe_load(open(path("config.yaml"), encoding="utf-8"))
