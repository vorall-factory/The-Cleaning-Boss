"""Films a scene from studio/ in a hidden browser, one exact frame at a time, and hands the frames to ffmpeg."""
from __future__ import annotations

import base64
import contextlib
import multiprocessing
import os
import shutil
import subprocess

from playwright.sync_api import sync_playwright

from .show import ROOT, SIZE, out, path

BROWSER = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
WORKERS = max(1, min(4, (os.cpu_count() or 2)))       # browsers drawing side by side on one computer
COLOR = "-colorspace bt709 -color_primaries bt709 -color_trc bt709".split()


def ffmpeg() -> str:
    """The computer's own ffmpeg, or the one that came with pip (nothing to install on GitHub)."""
    if found := shutil.which("ffmpeg"):
        return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def bundle(scene: str) -> str:
    """studio/<scene>.js and everything it uses, in one file."""
    file = out(f"{scene}.js")
    subprocess.run(["npx", "esbuild", path("studio", f"{scene}.js"), "--bundle", "--log-level=warning",
                    f"--outfile={file}"], cwd=ROOT, check=True)
    return file


@contextlib.contextmanager
def camera(scene: str, lines: list[dict], fmt: str = "short", give: dict | None = None):
    """Gives shoot(t) -> the picture at t seconds, as a JPEG. give = more things the scene needs (its shot list)."""
    w, h = SIZE[fmt]
    if not os.path.exists(out(f"{scene}.js")) or not multiprocessing.parent_process():
        bundle(scene)
    font = base64.b64encode(open(path("fonts", "Montserrat.ttf"), "rb").read()).decode()
    page_html = ("<style>@font-face{font-family:Montserrat;font-weight:100 900;src:url(data:font/ttf;base64," + font +
                 ")}body{margin:0;background:#000}</style><body></body>")
    problems: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=BROWSER)
        page = browser.new_page(viewport={"width": w, "height": h})
        page.on("pageerror", lambda e: problems.append(str(e)[:600]))
        page.set_content(page_html)
        page.evaluate("async () => { await document.fonts.load('900 90px Montserrat'); await document.fonts.load('800 90px Montserrat') }")
        page.evaluate("give => Object.assign(window, give)", {"LINES": lines, "FORMAT": fmt, **(give or {})})
        page.add_script_tag(path=out(f"{scene}.js"))
        if problems:
            raise RuntimeError(f"[film] {scene} did not start: {problems[0]}")
        page.evaluate("window.ready")
        shoot = lambda t: base64.b64decode(page.evaluate("t => window.draw(t)", t).split(",", 1)[1])
        shoot.page = page
        yield shoot
        browser.close()
    if problems:
        raise RuntimeError(f"[film] {scene}: {problems[0]}")


def _film(scene: str, lines: list[dict], first: int, last: int, file: str, fmt: str = "short", fps: int = 30, give: dict | None = None) -> str:
    """Frames first..last-1 into a silent video. It gets its real name only once it is complete."""
    part = file.replace(".mp4", ".part.mp4")
    with camera(scene, lines, fmt, give) as shoot:
        ff = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps),
                               "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                               "-crf", "19", "-preset", "veryfast", *COLOR, part], stdin=subprocess.PIPE)
        for i in range(first, last):
            ff.stdin.write(shoot(i / fps))
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("[film] ffmpeg stopped")
    os.replace(part, file)
    return file


def film(scene: str, lines: list[dict], first: int, last: int, file: str, fmt: str = "short", fps: int = 30, give: dict | None = None) -> str:
    """The same, with several browsers at once; their parts are put together at the end."""
    n = min(WORKERS, max(1, (last - first) // 30))
    if n == 1:
        return _film(scene, lines, first, last, file, fmt, fps, give)
    bundle(scene)
    parts = [file.replace(".mp4", f".w{i}.mp4") for i in range(n)]
    jobs = [(scene, lines, *(first + x for x in share(last - first, i + 1, n)), parts[i], fmt, fps, give) for i in range(n)]
    with multiprocessing.get_context("spawn").Pool(n) as pool:
        pool.starmap(_film, jobs)
    join(parts, None, file)
    for p in parts:
        os.remove(p)
    return file


def join(pieces: list[str], sound: str | None, file: str) -> str:
    listing = file + ".txt"
    with open(listing, "w") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in pieces)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing,
                    *(["-i", sound, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"] if sound else []),
                    "-c:v", "copy", "-movflags", "+faststart", file], check=True)
    os.remove(listing)
    return file


def share(frames: int, piece: int, of: int) -> tuple[int, int]:
    """The frames machine number `piece` (from 1) draws when `of` machines share the work."""
    return frames * (piece - 1) // of, frames * piece // of
