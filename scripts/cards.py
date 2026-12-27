"""Draw the picture that WhatsApp, Facebook, LinkedIn and X show for a link: 1200 x 630."""

from __future__ import annotations

import os
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parent / "fonts"
W, H, X = 1200, 630, 72
NIGHT, INK, SOFT, LILAC, PINK, BAR = "#11142B", "#FFFFFF", "#C9CCE3", "#B9B4FF", "#FF5C93", "#8B84FF"
PETALS = [((50, 54), (40, 40), (42, 22), (50, 10), (58, 22), (60, 40), (50, 54)), ((50, 54), (34, 50), (22, 38), (18, 26), (32, 26), (46, 36), (50, 54)),
          ((50, 54), (66, 50), (78, 38), (82, 26), (68, 26), (54, 36), (50, 54)), ((50, 56), (34, 62), (18, 62), (8, 54), (20, 46), (38, 46), (50, 56)),
          ((50, 56), (66, 62), (82, 62), (92, 54), (80, 46), (62, 46), (50, 56))]


@lru_cache(None)
def font(name: str, size: int):
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), size)


def shapla(size: int, petal: str, water: str, heart: str, bg: str) -> Image.Image:
    k = 4 * size / 100
    im = Image.new("RGB", (4 * size, 4 * size), bg)
    d = ImageDraw.Draw(im)
    dot = lambda x, y, r, c: d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=c)
    for p in PETALS:
        for a, b, c, e in (p[0:4], p[3:7]):
            for i in range(121):
                t = i / 120
                dot(*(sum(w * q[j] for w, q in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), (a, b, c, e))) for j in (0, 1)), 2.5, petal)
    for x0, x1, y in ((14, 86, 76), (30, 70, 86)):
        d.line([x0 * k, y * k, x1 * k, y * k], fill=water, width=round(5 * k))
        dot(x0, y, 2.5, water), dot(x1, y, 2.5, water)
    dot(50, 55, 7, heart)
    for x, y in ((50, 10), (18, 26), (82, 26), (8, 54), (92, 54)):
        dot(x, y, 4.5, water)
    return im.resize((size, size), Image.LANCZOS)


@lru_cache(None)
def base() -> Image.Image:
    im = Image.new("RGB", (W, H), NIGHT)
    im.paste(shapla(620, "#1C2147", "#1C2147", "#1C2147", NIGHT), (760, 120))      # a large quiet flower behind
    im.paste(shapla(72, LILAC, "#FFFFFF", PINK, NIGHT), (X - 4, 48))
    d = ImageDraw.Draw(im)
    d.text((X + 84, 50), "Awesome", font=font("Righteous-Regular", 30), fill=INK)
    d.text((X + 84, 82), "Bangla NLP", font=font("Righteous-Regular", 30), fill=LILAC)
    return im


def wrap(d, text: str, f, width: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        if cur and d.textlength(f"{cur} {w}", font=f) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def fit(d, text: str, sizes, width: int, rows: int, room: int):
    """The largest size at which the text fits the given lines and height."""
    for s in sizes:
        f = font("Roboto-Bold", s)
        lines = wrap(d, text, f, width)
        if len(lines) <= rows and len(lines) * round(s * 1.17) <= room and all(d.textlength(x, font=f) <= width for x in lines):
            return f, s, lines
    lines = lines[:rows]
    lines[-1] = lines[-1].rstrip(" ,:;") + "…"
    return f, s, lines


def cut(d, text: str, f, width: int) -> str:
    if d.textlength(text, font=f) <= width:
        return text
    while text and d.textlength(text + "…", font=f) > width:
        text = text[:-1]
    return text.rstrip(" ,") + "…"


def draw(job: dict) -> None:
    im = base().copy()
    d = ImageDraw.Draw(im)
    bars, foot = job.get("bars"), job.get("foot", "")
    y = 172
    room = (440 if bars else 536 if foot else 580) - y - (62 if job.get("sub") else 0)
    if job.get("big"):          # a name stays on one line for as long as it is still large
        f, s, lines = fit(d, job["title"], (112, 100, 88, 78, 70), W - 2 * X, 1, room)
        if lines[0].endswith("…"):
            f, s, lines = fit(d, job["title"], (84, 76, 68, 60), W - 2 * X, 2, room)
    else:
        f, s, lines = fit(d, job["title"], (76, 70, 64, 58, 53, 48, 44, 40, 36), W - 2 * X, 2 if bars else 5, room)
    lead = round(s * 1.17)
    y += max(0, (room - lead * len(lines)) // (2 if not bars else 3))
    for line in lines:
        d.text((X, y), line, font=f, fill=INK)
        y += lead
    if job.get("sub"):
        g = font("Hind-Medium", 32)
        d.text((X, y + 14), cut(d, job["sub"], g, W - 2 * X), font=g, fill=SOFT)
    if bars:
        n, top = len(bars), max(bars) or 1
        gap = 6 if n < 25 else 4
        w = min(44, (W - 2 * X - gap * (n - 1)) / n)
        for i, v in enumerate(bars):
            h = max(6, 104 * v / top) if v else 0
            if h:
                d.rounded_rectangle([X + i * (w + gap), 566 - h, X + i * (w + gap) + w, 566], 3, fill=PINK if job["from"] + i == job.get("mark") else BAR)
        d.line([X, 568, X + n * w + (n - 1) * gap, 568], fill="#3A3F73", width=2)
        g = font("Hind-Regular", 24)
        d.text((X, 576), str(job["from"]), font=g, fill="#9EA3C8")
        if n > 1:
            t = str(job["to"])
            d.text((max(X + 70, X + n * w + (n - 1) * gap - d.textlength(t, font=g)), 576), t, font=g, fill="#9EA3C8")
    elif foot:
        g = font("Hind-Medium", 28)
        d.text((X, 556), cut(d, foot, g, W - 2 * X), font=g, fill=LILAC)
    out = Path(job["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(48, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(out)


def render(jobs: list[dict]) -> None:
    base()
    with Pool(os.cpu_count()) as pool:
        for _ in pool.imap_unordered(draw, jobs, chunksize=40):
            pass
    print(f"Drew {len(jobs):,} share images")
