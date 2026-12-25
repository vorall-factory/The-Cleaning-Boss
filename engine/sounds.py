"""Every sound of the show, made from numbers (nothing to license)."""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt


SR = 48000
R = np.random.default_rng(11)
time = lambda d: np.arange(int(d * SR)) / SR
note = lambda n: 440 * 2 ** ((n - 69) / 12)
band = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
noise = lambda d: R.normal(size=int(d * SR))
fade = lambda x, a=.004, b=.02: x * np.minimum(1, time(len(x) / SR + 1e-3)[:len(x)] / a) * np.minimum(1, time(len(x) / SR + 1e-3)[:len(x)][::-1] / b)


def glide(f0, f1, d, power=1.0, shape=np.sin):
    q = time(d)
    return shape(2 * np.pi * np.cumsum(f0 + (f1 - f0) * (q / d) ** power) / SR)


def pluck(n, d=.45, decay=8, h=(1, .35, .16, .06)):
    q = time(d)
    return sum(a * np.sin(2 * np.pi * note(n) * (k + 1) * q) * np.exp(-q * decay * (1 + .5 * k)) for k, a in enumerate(h)) * np.minimum(1, q * 400)


def brass(n, d, vib=0.0):
    q = time(d)
    ph = 2 * np.pi * np.cumsum(note(n) * (1 + vib * np.sin(2 * np.pi * 6 * q))) / SR
    return fade(sum(np.sin(ph * k) / k ** 1.1 for k in range(1, 9)), .025, .06) * .5


def chain(*parts):
    """[(start, sound)] -> one sound."""
    n = max(int(s * SR) + len(a) for s, a in parts)
    x = np.zeros(n)
    for s, a in parts:
        i = int(s * SR)
        x[i:i + len(a)] += a
    return x


def honk():
    q = time(.36)
    f = 300 * (1 + .16 * np.sin(np.pi * q / .36)) * (1 + .03 * np.sin(2 * np.pi * 34 * q))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * k) * w for k, w in ((1, .5), (2, .9), (3, 1), (4, .7), (5, .5), (7, .3)))
    return fade(np.tanh(1.4 * band(x, 380, 2600)), .02, .07) * .55


def thunder():
    q = time(1.5)
    return (band(noise(1.5), 40, 260) * 3 * np.exp(-q * 2.6) * (1 + .5 * np.sin(2 * np.pi * 7 * q)) + band(noise(1.5), 800, 5000) * np.exp(-q * 16)) * .5


SOUND = {
    "pop": lambda: fade(glide(420, 980, .1), .002, .04) * .5,
    "ding": lambda: chain((0, pluck(88, 1.0, 5, (1, 0, .3))), (.07, pluck(95, 1.0, 5, (1, 0, .3)))) * .32,
    "boing": lambda: fade(glide(150, 420, .5, .5) * (1 + .7 * np.sin(2 * np.pi * 21 * time(.5))) * np.exp(-time(.5) * 5)) * .5,
    "whoosh": lambda: band(noise(.45), 400, 4500) * np.sin(np.pi * time(.45) / .45) ** 2 * .5,
    "honk": honk,
    "thunder": thunder,
    "rain": lambda: fade(band(noise(2.6), 1500, 9000), .25, .9) * .10,
    "drum": lambda: chain((0, fade(glide(150, 48, .35, .4)) * np.exp(-time(.35) * 8)), (0, band(noise(.2), 900, 7000) * np.exp(-time(.2) * 22) * .5)) * .8,
    "airhorn": lambda: chain(*((i * .17, fade(np.tanh(sum(np.sign(np.sin(2 * np.pi * f * time(.13 if i < 2 else .45))) for f in (466, 554, 622)) * .5), .004, .03)) for i in range(3))) * .17,
    "waddle": lambda: chain(*((i * .24, fade(glide(300 - 60 * (i % 2), 180, .07)) * .6) for i in range(6)), *((i * .24, pluck(55 + 5 * (i % 2), .25, 14)) for i in range(6))) * .55,
    "magic": lambda: chain(*((i * .055, pluck(n, .8, 6, (1, 0, .25))) for i, n in enumerate((74, 78, 81, 86, 90, 93)))) * .17,
    "snore": lambda: chain((0, band(noise(.55), 90, 420) * np.sin(np.pi * time(.55) / .55) * (1 + np.sign(np.sin(2 * np.pi * 31 * time(.55)))) * .9), (.62, fade(glide(700, 1100, .4)) * .16)),
    "cricket": lambda: chain(*((j * .5 + i * .045, fade(np.sin(2 * np.pi * 4300 * time(.028)), .004, .01)) for j in range(3) for i in range(4))) * .16,
    "choir": lambda: fade(sum(np.sin(2 * np.pi * note(n) * time(1.5) + .5 * np.sin(2 * np.pi * 5 * time(1.5))) for n in (65, 69, 72, 77, 81)), .3, .5) * .09,
    "inflate": lambda: chain((0, fade(glide(180, 620, .75, .8, lambda p: np.tanh(3 * np.sin(p)))) * .22), (.78, fade(glide(420, 980, .1), .002, .04) * .5)),
    "fanfare": lambda: chain(*((s, brass(n, d)) for s, n, d in ((0, 67, .1), (.12, 67, .1), (.24, 72, .12), (.38, 76, .42)))) * .16,
    "tumble": lambda: chain(*((i * .145, fade(glide(230 - 14 * i, 80, .12, .5)) * .8) for i in range(9)), *((i * .145, pluck(84 - i * 3, .2, 16)) for i in range(9))) * .55,
    "wrong": lambda: chain((0, fade(np.sign(np.sin(2 * np.pi * 155 * time(.16))))), (.2, fade(np.sign(np.sin(2 * np.pi * 116 * time(.4)))))) * .14,
    "powerdown": lambda: fade(glide(620, 45, .8, .6, lambda p: np.tanh(2 * np.sin(p)))) * .32,
    "owl": lambda: chain((0, fade(glide(390, 350, .2), .04, .08)), (.3, fade(glide(400, 330, .42), .05, .2))) * .32,
    "slam": lambda: chain((0, band(noise(.3), 80, 1800) * np.exp(-time(.3) * 16) * 1.6), (0, fade(glide(120, 40, .4)) * np.exp(-time(.4) * 7))) * .8,
    "clank": lambda: chain(*((i * .13, sum(np.sin(2 * np.pi * f * (1 + .06 * i) * time(.3)) for f in (523, 1217, 2093, 3331)) * np.exp(-time(.3) * 17)) for i in range(3))) * .09,
    "bonk": lambda: chain((0, sum(np.sin(2 * np.pi * f * time(1.2)) * np.exp(-time(1.2) * d) for f, d in ((196, 4), (411, 5), (733, 7), (1290, 9)))), (0, band(noise(.08), 300, 3000) * 1.5)) * .28,
    "creak": lambda: fade(glide(240, 640, .7, 1.4, lambda p: np.tanh(4 * np.sin(p))) * (1 + np.sin(2 * np.pi * 27 * time(.7))), .05, .1) * .09,
    "splash": lambda: chain((0, band(noise(.5), 500, 5000) * np.exp(-time(.5) * 9) * .8), *((.1 + i * .08, fade(glide(300 + 90 * i, 700 + 120 * i, .06)) * .4) for i in range(4))) * .5,
    "bubbles": lambda: chain(*((i * .13 + .03 * (i % 3), fade(glide(260 + 70 * (i * 3 % 5), 560 + 90 * (i * 2 % 5), .07)) * .4) for i in range(9))) * .5,
    "cheers": lambda: fade(sum(band(noise(1.4), f, f * 1.35) for f in (500, 820, 1300, 2100)), .12, .6) * .16,
    "gallop": lambda: chain(*((j * .34 + s, fade(glide(210, 90, .05)) * v) for j in range(5) for s, v in ((0, .7), (.09, .5), (.18, .9)))) * .7,
    "beep": lambda: chain((0, fade(np.sin(2 * np.pi * 1760 * time(.11)), .003, .01)), (.15, fade(np.sin(2 * np.pi * 2349 * time(.17)), .003, .02))) * .28,
    "sparkle": lambda: chain(*((i * .06, pluck(n, .5, 8, (1, 0, .3))) for i, n in enumerate((91, 95, 98, 103, 98, 103)))) * .15,
    "run": lambda: chain(*((i * .125, band(noise(.05), 200, 2400) * np.exp(-time(.05) * 60)) for i in range(16))) * .7,
    "tick": lambda: chain(*((i * .25, pluck(96 - 5 * (i % 2), .08, 60)) for i in range(4))) * .5,
    "rumble": lambda: fade(band(noise(1.9), 28, 110), .3, .5) * 2.4,
    "roll": lambda: fade(band(noise(.9), 300, 900) * (1 + np.sin(2 * np.pi * 13 * time(.9))), .05, .15) * .3,
    "wave": lambda: chain((0, fade(band(noise(2.4), 60, 900), .5, .5) * 1.3), *((i * .17, fade(glide(180 + 40 * (i % 4), 420, .09)) * .3) for i in range(12))) * .7,
    "stomp": lambda: chain((0, fade(glide(85, 26, .7, .5)) * np.exp(-time(.7) * 4) * 1.5), (0, band(noise(.4), 50, 700) * np.exp(-time(.4) * 11) * 1.3), (.12, chain(*((i * .05, pluck(80 + 3 * (i % 4), .12, 25)) for i in range(6))) * .25)),
    "sneeze": lambda: chain((0, band(noise(.42), 900, 3800) * np.linspace(0, 1, int(.42 * SR)) ** 2 * .35), (.46, band(noise(.35), 500, 6500) * np.exp(-time(.35) * 9) * 1.1)),
    "chew": lambda: chain(*((i * .27, band(noise(.16), 200, 2800) * np.exp(-time(.16) * 22) * (1 if i % 2 else 1.4)) for i in range(4))) * .9,
    "squeak": lambda: fade(glide(520, 900, .5, .5, lambda p: np.tanh(2 * np.sin(p))) * (1 + .5 * np.sin(2 * np.pi * 24 * time(.5))), .03, .12) * .16,
    "mouse": lambda: chain((0, fade(glide(1900, 3300, .3, .6)) * .25), (.3, fade(glide(3300, 1500, .4)) * .25), (0, fade(band(noise(.7), 100, 1200) * (1 + np.sin(2 * np.pi * 40 * time(.7))), .05, .2) * .7)),
    "roar": lambda: fade(np.tanh(2 * (band(noise(1.5), 60, 700) * 2.2 + glide(130, 62, 1.5, 1, np.sign) * .5)) * (1 + .4 * np.sin(2 * np.pi * 27 * time(1.5))), .08, .4) * .5,
    "gulp": lambda: chain(*((i * .19, fade(glide(420, 130, .13)) * .6) for i in range(7))) * .8,
    "burp": lambda: fade(glide(135, 95, .32, 1, lambda p: np.tanh(4 * np.sin(p))) * (1 + .6 * np.sin(2 * np.pi * 38 * time(.32))), .02, .08) * .3,
    "elevator": lambda: chain(*((i * .19, pluck(n, .5, 6, (1, .1, .2))) for i, n in enumerate((76, 79, 83, 81, 79, 76, 74, 76, 79, 76)))) * .22,
    "crash": lambda: chain((0, band(noise(1.1), 150, 7000) * np.exp(-time(1.1) * 4.5) * 1.1), *((.07 * i, sum(np.sin(2 * np.pi * f * (1 + .05 * i) * time(.35)) for f in (830, 1470, 2650)) * np.exp(-time(.35) * 12) * .12) for i in range(8))),
    "wake": lambda: chain(*((i * .07, fade(np.sin(2 * np.pi * note(n) * time(1.6)) * np.minimum(1, time(1.6) / .6), .01, .7) * .09) for i, n in enumerate((62, 69, 74, 78, 81, 86, 90)))),
    "shutter": lambda: chain(*((i * .09, band(noise(.03), 2000, 9000) * np.exp(-time(.03) * 120)) for i in range(9))) * .5,
    "dawn": lambda: chain(*((i * .1, brass(n, .9 - .06 * i)) for i, n in enumerate((60, 64, 67, 72)))) * .12,
    "stretch": lambda: fade(glide(170, 330, 1.1, 1.3, lambda p: np.tanh(3 * np.sin(p))) * (1 + .3 * np.sin(2 * np.pi * 11 * time(1.1))), .05, .1) * .16,
    "splat": lambda: chain((0, band(noise(.35), 150, 2400) * np.exp(-time(.35) * 13) * 1.6), (0, fade(glide(240, 60, .22)))) * .8,
}



SOUND.update({
    "sea": lambda: fade(band(noise(6), 120, 900) * (.55 + .45 * np.sin(2 * np.pi * .3 * time(6))), 1, 2) * .5,
    "low": lambda: fade(sum(np.tanh(2 * np.sin(2 * np.pi * f * time(2.6))) for f in (36.7, 55, 55.6)), .02, 2.2) * np.exp(-time(2.6) * 1.1) * .42,
    "bell": lambda: sum(a * np.sin(2 * np.pi * f * time(2.4)) * np.exp(-time(2.4) * d) for f, a, d in ((330, 1, 1.6), (662, .7, 2.2), (990, .45, 3), (1385, .3, 4), (1980, .2, 6))) * np.minimum(1, time(2.4) * 600) * .3,
    "steps": lambda: chain(*((i * .52, band(noise(.09), 90, 900) * np.exp(-time(.09) * 45) * 2.2) for i in range(3))) * .8,
    "chime": lambda: chain(*((i * .16, pluck(n, 2.2, 2.2, (1, 0, .22, .05))) for i, n in enumerate((81, 88, 93)))) * .2,
    "puff": lambda: fade(band(noise(.4), 500, 5200) * np.exp(-time(.4) * 9), .03, .1) * .7,
    "row": lambda: chain((0, fade(band(noise(.6), 200, 1800) * np.sin(np.pi * time(.6) / .6), .05, .2) * .8), (.1, fade(glide(300, 210, .2, 1, lambda p: np.tanh(3 * np.sin(p)))) * .06)),
    "click": lambda: chain((0, band(noise(.04), 900, 6000) * np.exp(-time(.04) * 110)), (.0, fade(glide(520, 260, .06)) * .4)) * .8,
    "gulls": lambda: chain(*((s, fade(glide(1500 * k, 950 * k, .28, .7, lambda p: np.tanh(1.5 * np.sin(p))), .03, .1)) for s, k in ((0, 1), (.36, .96), (.72, .9), (2.3, 1.1), (2.65, 1.05)))) * .07,
    "ribbit": lambda: chain(*((s, fade(glide(170, 260, .17, 1, lambda p: np.tanh(3 * np.sin(p))) * (1 + np.sin(2 * np.pi * 45 * time(.17))), .02, .05)) for s in (0, .2))) * .3,
})
