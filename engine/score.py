"""The music under a Kerry story: a sunny, funky beat with bass, claps and a plucky tune, made from numbers (nothing to license).

score(voice, moods, sounds, seconds) -> the final mix. moods = [[start, end, name]], sounds = [[name, when, how loud]].
"""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

from .sounds import SOUND, SR, R, band, brass, chain, fade, glide, noise, note, pluck, time
from .voices import RATE

SOUND.update({
    "horn": lambda: fade(sum(np.sign(np.sin(2 * np.pi * f * time(.42))) for f in (392, 494)) * .12, .005, .05),
    "zip": lambda: fade(band(noise(.32), 1500, 8000) * (1 + np.sign(np.sin(2 * np.pi * 70 * time(.32)))) * np.linspace(.4, 1, int(.32 * SR)), .01, .03) * .35,
    "mega": lambda: fade(np.tanh(3 * np.sin(2 * np.pi * np.cumsum(330 + 90 * np.sin(2 * np.pi * 5.5 * time(1.1))) / SR)) * (1 + np.sin(2 * np.pi * 9 * time(1.1))), .02, .2) * .07,
    "busgo": lambda: fade(band(noise(1.9), 50, 420) * (1 + .5 * np.sin(2 * np.pi * 31 * time(1.9))), .5, .7) * 1.0,
    "alarm": lambda: chain(*((i * .3, fade(np.sign(np.sin(2 * np.pi * (950 if i % 2 else 700) * time(.27))), .005, .02)) for i in range(6))) * .09,
    "alarm2": lambda: fade(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(900 + 500 * ((time(1.8) * 4) % 1)) / SR)), .02, .2) * .1,
    "siren": lambda: fade(np.tanh(1.5 * np.sin(2 * np.pi * np.cumsum(900 + 350 * np.sin(2 * np.pi * 1.6 * time(1.9))) / SR)), .1, .4) * .13,
    "fart": lambda: fade(np.tanh(5 * np.sin(2 * np.pi * np.cumsum(88 + 30 * np.sin(2 * np.pi * 5 * time(.75)) - 30 * time(.75)) / SR)) * (1 + .9 * np.sign(np.sin(2 * np.pi * 27 * time(.75)))), .02, .15) * .24,
    "psst": lambda: chain(*((i * .17, fade(band(noise(.13), 3000, 9500), .03, .05)) for i in range(5))) * .4,
    "chop": lambda: chain(*((i * .085, band(noise(.06), 80, 900) * np.exp(-time(.06) * 45)) for i in range(16))) * .9,
    "breath": lambda: fade(band(noise(1.6), 600, 4200) * np.linspace(0, 1, int(1.6 * SR)) ** 1.5, .1, .05) * .5,
    "panic": lambda: fade(sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .08 * np.sin(2 * np.pi * (5 + i) * time(1.5) + i))) / SR) for i, f in enumerate((620, 760, 900, 1180))) + band(noise(1.5), 500, 2500) * 1.5, .05, .5) * .09,
    "wind": lambda: fade(band(noise(3), 200, 900) * (1 + .6 * np.sin(2 * np.pi * .5 * time(3))), .6, 1) * .35,
    "shake": lambda: chain(*((i * .06, pluck(90 + 2 * (i % 2), .07, 60)) for i in range(18))) * .14,
})
BEAT = 60 / 104
#           drums, hats, bass, pluck, pad
MOODS = {"fun": (1, 1, 1, 1, .5), "calm": (.45, .5, .7, .9, .9), "night": (.8, .5, 1, .35, .8), "sad": (0, 0, .3, .5, 1), "scary": (.35, 0, .9, 0, .9), "rush": (1.2, 1.3, 1.1, .8, .6), "hush": (0, .25, 0, .35, .35), "big": (.6, .4, .8, .9, 1.2)}
DARK = {"night", "sad", "scary", "hush", "rush"}
SUN = [(41, 60, 64, 67, 69), (43, 59, 62, 65, 69), (40, 59, 62, 64, 67), (45, 57, 60, 64, 67)]      # F, G, Em, Am
MOON = [(45, 57, 60, 64, 67), (41, 57, 60, 65, 69), (38, 57, 60, 62, 65), (40, 56, 59, 62, 64)]
VOICE = 3.6          # how much the narrator is raised


def level(x, top):
    """Holds back only the highest peaks, so a loud voice stays clean."""
    q = 96
    m = len(x) // q + 1
    peak = np.abs(np.pad(x, (0, m * q - len(x)))).reshape(m, q).max(1)
    peak = np.max([np.roll(peak, i) for i in range(-3, 4)], 0)
    k = np.hanning(9)
    g = np.convolve(np.pad(np.minimum(1, top / np.maximum(peak, 1e-9)), 4, "edge"), k / k.sum(), "valid")
    return np.clip(x * np.interp(np.arange(len(x)), np.arange(m) * q + q / 2, g), -.98, .98)


def score(voice, moods, sounds, seconds, n_story=1, season=""):
    key = (0, 2, -2, 3, -3, 1)[(n_story - 1) % 6]
    n = int(seconds * SR)
    v = np.interp(np.arange(len(voice) * SR // RATE) * RATE / SR, np.arange(len(voice)), voice)
    speech = np.zeros(n)
    speech[:min(n, len(v))] = v[:n]
    bus, fx = [np.zeros(n) for _ in range(5)], np.zeros(n)

    def put(x, a, at, g=1.0):
        i = int(at * SR)
        k = min(len(a), n - i)
        if i >= 0 and k > 0:
            x[i:i + k] += a[:k] * g

    q = time(.3)
    kick = np.sin(2 * np.pi * np.cumsum(48 + 130 * np.exp(-q * 38)) / SR) * np.exp(-q * 11) + band(noise(.3), 1500, 6000) * np.exp(-q * 160) * .25
    clap = sum(np.pad(band(noise(.2), 900, 5000) * np.exp(-time(.2) * 26), (int(d * SR), int((.03 - d) * SR)))[:int(.22 * SR)] for d in (0, .012, .024)) * .45
    hat, shaker = band(noise(.05), 7000, 14000) * np.exp(-time(.05) * 90), fade(band(noise(.07), 5000, 11000), .03, .03) * .5
    bass = lambda m, d: fade(np.tanh(2.2 * np.sin(2 * np.pi * note(m) * time(d)) + .5 * np.sin(4 * np.pi * note(m) * time(d))) * np.exp(-time(d) * 3.5), .006, .04)
    keys = lambda c, d: fade(sum((np.sin(2 * np.pi * note(m) * time(d)) + .4 * np.sin(4 * np.pi * note(m) * time(d) + np.sin(2 * np.pi * 5 * time(d)) * .3)) for m in c) / len(c) * np.exp(-time(d) * 1.4), .01, .1)
    mood = lambda t: next((m for a, b, m in moods if a <= t < b), moods[-1][2])
    bells = sum(np.sin(2 * np.pi * f * time(.16) + p) for f, p in ((4100, 0), (5230, 1), (6470, 2), (7820, 3), (9310, 4))) * np.exp(-time(.16) * 26) * .2       # sleigh bells, only around Christmas
    bar, i, t = BEAT * 4, 0, 0.0
    while t < seconds:
        c = tuple(x + key for x in (MOON if mood(t + bar / 2) in DARK else SUN)[i % 4])
        s16 = BEAT / 4
        for b in (0, 7, 10) if i % 2 else (0, 6, 10):
            put(bus[0], kick, t + b * s16, .8)
        if season == "christmas":
            for b in range(0, 16, 2):
                put(bus[3], bells, t + b * s16, .34 if b % 4 == 0 else .2)
        for b in (4, 12):
            put(bus[0], clap, t + b * s16, .75)
        for b in range(16):
            put(bus[1], hat if b % 2 == 0 else shaker, t + (b + (.18 if b % 2 else 0)) * s16, (.16, .1, .2, .1)[b % 4])
        for b, up, d in ((0, 0, .4), (3, 0, .2), (6, 12, .18), (7, 0, .2), (10, 7, .3), (13, 12, .15), (14, 10, .2)):
            put(bus[2], bass(c[0] - 12 + up, d), t + b * s16, .3)
        for k, b in enumerate((0, 3, 6, 8, 11, 14)):
            put(bus[3], pluck(c[1 + (k * 3 + i) % 4] + 12, .6, 7, (1, .5, .2, .1)), t + b * s16, .13)
        put(bus[4], keys(c[1:], bar), t, .2)
        for b in (6, 14):
            put(bus[4], keys(c[1:], .3), t + b * s16, .12)
        t, i = t + bar, i + 1
    at, k, music = np.arange(0, n, 480), np.hanning(25), np.zeros(n)
    k /= k.sum()
    for j in range(5):
        g = np.convolve(np.pad(np.array([MOODS.get(mood(x / SR), MOODS["fun"])[j] for x in at], float), 12, "edge"), k, "valid")
        music += bus[j] * np.interp(np.arange(n), at, g)
    for name, when, g in sounds:
        if name in SOUND:                                       # the writer sometimes invents a sound: then there is none
            put(fx, SOUND[name](), when, .6 * g)
    room = band(R.normal(size=int(.9 * SR)) * np.exp(-time(.9) * 6), 200, 6000)
    room /= np.sqrt((room ** 2).sum())
    wet = lambda x: fftconvolve(x, room)[:n]
    under = 1 - np.clip(np.sqrt(sosfilt(butter(1, 5, fs=SR, output="sos"), speech ** 2).clip(0)) * 8, 0, 1)
    rest = np.tanh(((music + .15 * wet(music)) * (.27 + .16 * under) + (fx + .15 * wet(fx)) * (.42 + .25 * under)) * 1.3)
    # OWNER RULE: the narrator is raised over the other sounds; the other sounds are not turned down for it.
    voice = level(speech * VOICE, .85)
    talk = np.abs(speech) > .02
    print(f"[score] the voice is {20 * np.log10(np.sqrt((voice[talk] ** 2).mean() / (rest[talk] ** 2).mean())):.0f} dB louder than what is behind it", flush=True)
    x = level(voice + .02 * wet(voice) + rest, .95)
    x *= np.interp(np.arange(n) / SR, [0, .02, seconds - .9, seconds], [0, 1, 1, 0])
    return np.stack([x, x], 1)
