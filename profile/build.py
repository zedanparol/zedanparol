#!/usr/bin/env python3
"""Builds the story-style profile cards, the rotating 3D skyline and the STL model.

    python3 profile/build.py            # render from profile/data.json
    python3 profile/build.py --fetch    # refresh data.json from GitHub first (needs GITHUB_TOKEN)

Standard library only.
"""
import argparse
import base64
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


ICONS = load("icons.json")
WIDTHS = load("widths.json")

# ----------------------------------------------------------------- palette
GREEN, BLUE, TS_BLUE, PURPLE, ORANGE, RED, PINK = (
    "#1a7f37", "#0969da", "#3178c6", "#8250df", "#bc4c00", "#cf222e", "#bf3989")
GRADIENTS = {
    "purple": (PURPLE, "#512f90"),
    "orange": (ORANGE, "#742f00"),
    "red": (RED, "#82101a"),
    "pink": (PINK, "#752356"),
    "blue": (BLUE, "#044289"),
    "green": (GREEN, "#115023"),
}
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

# ----------------------------------------------------------------- helpers
FONT_FILES = {
    "400": ("zSans", 400, "open-sans-latin-400-normal.woff2"),
    "700": ("zSans", 700, "open-sans-latin-700-normal.woff2"),
    "800": ("zSans", 800, "open-sans-latin-800-normal.woff2"),
    "mono": ("zMono", 700, "inconsolata-latin-700-normal.woff2"),
}
SANS = "zSans,'Segoe UI',-apple-system,Helvetica,Arial,sans-serif"
MONO = "zMono,Consolas,'SFMono-Regular',Menlo,monospace"
EASE_OUT = "cubic-bezier(0.23,1,0.32,1)"


def font_css(keys):
    rules = []
    for key in keys:
        family, weight, filename = FONT_FILES[key]
        data = base64.b64encode((HERE / "fonts" / filename).read_bytes()).decode()
        rules.append(f"@font-face{{font-family:{family};font-weight:{weight};"
                     f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(rules)


def width(text, key, size, tracking=0.0):
    table = WIDTHS[key]
    return sum(table.get(ch, 0.6) for ch in text) * size + tracking * len(text)


def fit(text, key, size, max_width, tracking_em=0.0):
    """Largest size <= `size` at which `text` fits in `max_width`."""
    w = width(text, key, size, tracking_em * size)
    return size if w <= max_width else round(size * max_width / w, 2)


def wrap(text, key, size, max_width, max_lines):
    words, lines, line = text.split(), [], ""
    for i, word in enumerate(words):
        trial = f"{line} {word}".strip()
        if width(trial, key, size) <= max_width or not line:
            line = trial
            continue
        lines.append(line)
        line = word
        if len(lines) == max_lines:
            line = ""
            last = lines[-1]
            while last and width(last + "...", key, size) > max_width:
                last = last[:-1]
            lines[-1] = last.rstrip(" .,;:") + "..."
            break
    if line:
        lines.append(line)
    # a single unbreakable word can still be too wide
    out = []
    for ln in lines[:max_lines]:
        if width(ln, key, size) > max_width:
            while ln and width(ln + "...", key, size) > max_width:
                ln = ln[:-1]
            ln += "..."
        out.append(ln)
    return out


def text(x, y, content, size, *, weight=400, mono=False, opacity=1.0, tracking=0.0, anchor=None, extra=""):
    family = MONO if mono else SANS
    attrs = f'x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{700 if mono else weight}" fill="#fff"'
    if opacity != 1:
        attrs += f' fill-opacity="{opacity}"'
    if tracking:
        attrs += f' letter-spacing="{round(tracking, 3)}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    return f"<text {attrs} {extra}>{escape(str(content))}</text>"


def icon(language, x, y, size, fill="#fff", opacity=1.0):
    path = ICONS.get(language)
    if not path:
        r = size / 2
        return f'<circle cx="{x + r}" cy="{y + r}" r="{r * .7}" fill="{fill}" fill-opacity="{opacity}"/>'
    return (f'<path transform="translate({x} {y}) scale({size / 24:.4f})" d="{path}" '
            f'fill="{fill}" fill-opacity="{opacity}"/>')


def star(cx, cy, r, opacity=0.9):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(a):.2f},{cy + rr * math.sin(a):.2f}")
    return f'<polygon points="{" ".join(pts)}" fill="#fff" fill-opacity="{opacity}"/>'


def fork(x, y, opacity=0.9):
    return (f'<g stroke="#fff" stroke-opacity="{opacity}" stroke-width="1" fill="none" stroke-linecap="round">'
            f'<path d="M{x} {y - 3}v1.2q0 2 2.4 2q2.4 0 2.4-2v-1.2M{x + 2.4} {y + .4}v3"/></g>')


def plural(n, word, many=None):
    return f"{n:,} {word if n == 1 else (many or word + 's')}"


def svg(w, h, body, *, fonts, label, css="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * 2}" height="{h * 2}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">'
            f"<title>{escape(label)}</title>"
            f"<style>{font_css(fonts)}text{{text-rendering:geometricPrecision}}{css}</style>"
            f"<defs>{defs}</defs>{body}</svg>")


def gradient(name):
    a, b = GRADIENTS[name]
    return (f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')


def story_bars(card_width, filled, total=4, y=9, margin=13.5, gap=3):
    seg = (card_width - 2 * margin - gap * (total - 1)) / total
    return "".join(
        f'<rect x="{margin + i * (seg + gap):.2f}" y="{y}" width="{seg:.2f}" height="1.8" rx=".9" '
        f'fill="#fff" fill-opacity="{0.95 if i < filled else 0.35}"/>'
        for i in range(total))


def avatar_uri():
    raw = (HERE / "avatar.jpg").read_bytes()
    mime = "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def avatar(uri, cx, cy, r, ring, clip_id):
    return (f'<clipPath id="{clip_id}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<image href="{uri}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip_id})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#fff" stroke-width="{ring}"/>')


# ----------------------------------------------------------------- 1. story hero
SLIDE_SECONDS, FADE_SECONDS = 3.6, 0.6


def build_story(d):
    W, H, n = 489, 264, 6
    total = SLIDE_SECONDS * n
    pct = lambda t: f"{max(0.0, min(100.0, t / total * 100)):.3f}%"
    uri = avatar_uri()
    langs = d["languages"]
    top_lang = langs[0] if langs else {"name": "Code", "pct": 100}
    busy = d["busiestDay"]
    top = d["topRepo"]

    def block(title, sub, desc, *, max_width=300, big=47, sub_extra=""):
        size = big
        if width(title, "800", big, -0.02 * big) > max_width:
            size = min(25.5, fit(title, "800", 25.5, 420, -0.02))
        return (text(32, 123, title, size, weight=800, tracking=-0.02 * size)
                + text(32, 152, sub, 13, weight=700, opacity=0.9, extra=sub_extra)
                + text(32, 174, desc, 9.5, opacity=0.85))

    day_word = "day" if d["longestStreak"] == 1 else "days"
    made = [(d["commits"], "commit", "commits"), (d["pullRequests"], "pull request", "pull requests"),
            (d.get("newRepos", 0), "new repository", "new repositories")]
    made = " and ".join([plural(n, one, many) for n, one, many in made if n][:2])
    noun = "contribution" if d["contributions"] == 1 else "contributions"
    noun += {"own": " to my own repos", "projects": " to my own projects"}.get(d.get("count"), "")
    slides = [
        (GREEN, block(f'{d["year"]} on GitHub', f'@{d["login"]}', "A year of building, in a few slides.",
                      max_width=270, big=34) + avatar(uri, 384, 124, 62, 3, "heroAvatar")),
        (BLUE, block(f'{d["contributions"]:,}', noun, f"{made}." if made else "A fresh start.")),
        (TS_BLUE, block(top_lang["name"], "was my top language", f'{top_lang["pct"]}% of the code I pushed.',
                        max_width=270) + icon(top_lang["name"], 323, 41, 122, opacity=0.92)),
        (PURPLE, block(f'{busy["name"]}s', "were my busiest day",
                       f'{plural(busy["count"], "contribution")} landed on a {busy["name"]}.', max_width=340)),
        (ORANGE, block(f'{d["longestStreak"]} {day_word}', "my longest streak", "Showing up, day after day.")),
        (RED, block(top["name"], f'my most-starred project · ★ {top["stars"]}', "Built in the open.")),
    ]

    css = []
    # background colour cross-fades between slides
    stops = []
    for i, (colour, _) in enumerate(slides):
        s = i * SLIDE_SECONDS
        stops += [f"{pct(s)}{{fill:{slides[i - 1][0]}}}", f"{pct(s + FADE_SECONDS)}{{fill:{colour}}}",
                  f"{pct(s + SLIDE_SECONDS)}{{fill:{colour}}}"]
    css.append("@keyframes bg{" + "".join(stops) + "}")
    timing = f"{total}s linear -{FADE_SECONDS}s infinite both"
    css.append(f".bg{{animation:bg {timing}}}")

    for i in range(n):
        s, e = i * SLIDE_SECONDS, (i + 1) * SLIDE_SECONDS
        if i < n - 1:
            k = [(0, 0), (s, 0), (s + FADE_SECONDS, 1), (e, 1), (e + FADE_SECONDS, 0), (total, 0)]
        else:  # the last slide fades out at the start of the next loop
            k = [(0, 1), (FADE_SECONDS, 0), (s, 0), (s + FADE_SECONDS, 1), (total, 1)]
        css.append(f"@keyframes s{i}{{" + "".join(f"{pct(t)}{{opacity:{o}}}" for t, o in k) + "}")
        css.append(f".s{i}{{animation:s{i} {timing}}}")

    margin, gap = 15.5, 4.7
    seg = (W - margin - 13.8 - gap * (n - 1)) / n
    bars = []
    for i in range(n):
        s, e = i * SLIDE_SECONDS, (i + 1) * SLIDE_SECONDS
        x = margin + i * (seg + gap)
        k = [(0, 0), (s, 0), (e, 1), (total, 1)]
        css.append(f"@keyframes p{i}{{" + "".join(f"{pct(t)}{{transform:scaleX({v})}}" for t, v in k) + "}")
        css.append(f".p{i}{{transform-origin:{x:.2f}px 8px;animation:p{i} {timing}}}")
        bars.append(f'<rect x="{x:.2f}" y="7.5" width="{seg:.2f}" height="2" rx="1" fill="#fff" fill-opacity=".35"/>'
                    f'<rect class="p{i}" x="{x:.2f}" y="7.5" width="{seg:.2f}" height="2" rx="1" fill="#fff"/>')

    body = [f'<rect class="bg" width="{W}" height="{H}" rx="14" fill="{GREEN}"/>']
    for i, (_, content) in enumerate(slides):
        body.append(f'<g class="s{i}" opacity="{1 if i == 0 else 0}">{content}'
                    + text(32, 246.5, f'github.com/{d["login"]}', 6.5, mono=True, opacity=0.7)
                    + text(467, 246.5, f"{i + 1} / {n}", 6.5, mono=True, opacity=0.7, anchor="end")
                    + "</g>")
    body.append("".join(bars))
    label = (f'{d["year"]} on GitHub, @{d["login"]}: {d["contributions"]} contributions, '
             f'top language {top_lang["name"]}, busiest day {busy["name"]}, '
             f'longest streak {d["longestStreak"]} {day_word}, top project {top["name"]}')
    return svg(W, H + 14, "".join(body), fonts=["400", "700", "800", "mono"], label=label, css="".join(css))


# ----------------------------------------------------------------- shared entrance motion
ENTRANCE_CSS = (
    f".fade{{animation:fade .6s {EASE_OUT} both}}"
    f".rise{{animation:rise .7s {EASE_OUT} both}}"
    f".grow{{transform-box:fill-box;transform-origin:left center;animation:grow .9s {EASE_OUT} both}}"
    f".pop{{transform-box:fill-box;transform-origin:center;animation:pop .5s {EASE_OUT} both}}"
    "@keyframes fade{from{opacity:0}}"
    "@keyframes rise{from{opacity:0;transform:translateY(6px)}}"
    "@keyframes grow{from{transform:scaleX(0)}}"
    "@keyframes pop{from{opacity:0;transform:scale(.6)}}"
    "@media (prefers-reduced-motion:reduce){.rise,.grow,.pop{animation-name:fade}}"
)


def delay(seconds):
    return f'style="animation-delay:{seconds:.2f}s"'


# ----------------------------------------------------------------- 2. meet card
def build_meet(d):
    W, H = 489, 128
    lang = d["languages"][0]["name"] if d["languages"] else "Software"
    tagline = d.get("tagline") or f'{lang} developer. Working on {d["currentProject"]} right now.'
    lines = wrap(tagline, "400", 9, 262, 2)
    body = [f'<rect width="{W}" height="{H}" rx="13" fill="url(#bg)"/>', story_bars(W, 1),
            f'<g class="rise">{text(19.5, 28.5, "MEET", 7, weight=800, tracking=0.9, opacity=0.95)}</g>',
            f'<g class="rise" {delay(.06)}>{text(19.5, 57, d["name"], fit(d["name"], "800", 16.5, 330), weight=800)}</g>',
            f'<g class="rise" {delay(.12)}>'
            + "".join(text(19.5, 77 + 14 * i, ln, 9, opacity=0.9) for i, ln in enumerate(lines)) + "</g>"]
    stats = (f'{plural(d["followers"], "follower")} · {plural(d["repoCount"], "repository", "repositories")} · '
             f'★ {plural(d["stars"], "star")}')
    body.append(f'<g class="rise" {delay(.18)}>{text(19.5, 106, stats, 8, mono=True, opacity=0.85)}</g>')
    body.append(f'<g class="fade" {delay(.1)}>{avatar(avatar_uri(), 434, 68.5, 36, 1.8, "meetAvatar")}</g>')
    return svg(W, H + 14, "".join(body), fonts=["400", "800", "mono"], label=f'Meet {d["name"]}. {tagline} {stats}',
               css=ENTRANCE_CSS, defs=gradient("purple"))


# ----------------------------------------------------------------- 3. project cards
PROJECT_STYLES = [("orange", 4), ("red", 1), ("pink", 2), ("purple", 3), ("blue", 4), ("green", 1)]


def describe(p):
    """The repository's own description, or a plain fact about it when it has none."""
    if p.get("description"):
        return p["description"]
    if not p.get("updated"):
        return "No description yet."
    day = dt.date.fromisoformat(p["updated"])
    return f"Last updated {day.day} {day:%b %Y}."


def build_project(p, index):
    W, H, PAD = 239, 114, 5.5
    colour, filled = PROJECT_STYLES[index % len(PROJECT_STYLES)]
    number = index + 1
    title_size = fit(p["name"], "mono", 10.4, 205)
    desc = wrap(describe(p), "400", 8, 150, 2)
    body = [f'<rect width="{W}" height="{H}" rx="11" fill="url(#bg)"/>', story_bars(W, filled, margin=12.5),
            text(15.5, 26.5, f"SLIDE {number:02d}", 8, mono=True, tracking=0.6),
            f'<g class="rise">{text(15.5, 49, p["name"], title_size, mono=True)}</g>',
            f'<g class="rise" {delay(.07)}>'
            + "".join(text(15.5, 63.5 + 11 * i, ln, 8, opacity=0.85) for i, ln in enumerate(desc)) + "</g>",
            f'<g class="fade" {delay(.2)}>'
            + text(222, 100, number, 34, weight=800, opacity=0.2, anchor="end") + "</g>"]
    x = 15.5
    for kind, value in (("star", p.get("stars", 0)), ("fork", p.get("forks", 0))):
        body.append(star(x + 3.4, 92.8, 3.8) if kind == "star" else fork(x + 1, 93))
        body.append(text(x + 9.5, 95.8, value, 8.5, mono=True, opacity=0.9))
        x += 15 + width(str(value), "mono", 8.5)
    if p.get("language"):
        body.append(icon(p["language"], x + 1, 88.5, 8.6))
        body.append(text(x + 13, 95.8, p["language"], 8.5, mono=True, opacity=0.95))
    card = "".join(body)
    # transparent padding on the inner edge so two 50%-wide cards line up with the full-width ones
    offset = 0 if index % 2 == 0 else PAD
    return svg(W + PAD, H, f'<g transform="translate({offset} 0)">{card}</g>', fonts=["400", "800", "mono"],
               label=f'{p["name"]}: {describe(p)}',
               css=ENTRANCE_CSS, defs=gradient(colour))


BUTTON_CSS = (".nudge{animation:nudge 1.8s ease-in-out infinite}"
              "@keyframes nudge{0%,70%,100%{transform:translate(0,0)}82%{transform:translate(1.6px,-1.6px)}}"
              "@media (prefers-reduced-motion:reduce){.nudge{animation:none}}")


def build_button(p, index):
    """The strip under a card. GitHub cannot link part of an image, so it is an image of its own."""
    W, H, PAD = 239, 26, 5.5
    colour, _ = PROJECT_STYLES[index % len(PROJECT_STYLES)]
    if p.get("website"):
        label = "Visit website"
        left = (W - (13 + width(label, "700", 9) + 13)) / 2
        globe = (f'<g transform="translate({left + 4:.1f} 13)" fill="none" stroke="#fff" stroke-width="1">'
                 '<circle r="4.6"/><ellipse rx="2.1" ry="4.6"/><path d="M-4.6 0H4.6"/></g>')
        end = left + 13 + width(label, "700", 9)
        arrow = (f'<g transform="translate({end + 5:.1f} 9.5)"><path class="nudge" d="M0 7L6.5 .5M1.5 .5H6.5V5.5" '
                 'fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></g>')
        body = f'<rect width="{W}" height="{H}" rx="9" fill="url(#bg)"/>' + globe + text(left + 13, 16.2, label, 9, weight=700) + arrow
        spoken = f'Visit the {p["name"]} website'
    else:
        label = "No code uploaded yet" if p.get("empty") else "No website yet"
        body = (f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="9" fill="#161b22" stroke="#30363d"/>'
                + text(W / 2, 16.2, label, 9, weight=700, anchor="middle", opacity=0.6))
        spoken = f'{p["name"]}: {label}'
    offset = 0 if index % 2 == 0 else PAD
    return svg(W + PAD, H + 3, f'<g transform="translate({offset} 0)">{body}</g>', fonts=["700"], label=spoken,
               css=BUTTON_CSS, defs=gradient(colour))


# ----------------------------------------------------------------- 4. languages
def build_languages(d):
    langs = d["languages"][:4] or [{"name": "Code", "pct": 100}]
    W, H = 489, 140
    top = max(l["pct"] for l in langs) or 1
    body = [f'<rect width="{W}" height="{H}" rx="13" fill="url(#bg)"/>', story_bars(W, 2),
            text(19.5, 29, "MOST USED", 7.2, weight=800, tracking=0.8)]
    for i, lang in enumerate(langs):
        cy = 57.5 + 20 * i
        bar = max(9.0, 300 * lang["pct"] / top)
        body.append(icon(lang["name"], 19.5, cy - 6, 12))
        body.append(text(37, cy + 3, lang["name"], fit(lang["name"], "700", 8.5, 84), weight=700))
        body.append(f'<rect x="127" y="{cy - 4.5}" width="300" height="9" rx="4.5" fill="#fff" fill-opacity=".22"/>')
        body.append(f'<rect class="grow" {delay(.15 + .08 * i)} x="127" y="{cy - 4.5}" width="{bar:.1f}" height="9" rx="4.5" fill="#fff"/>')
        body.append(text(469, cy + 2.7, f'{lang["pct"]}%', 8, mono=True, opacity=0.85, anchor="end"))
    label = "Most used languages: " + ", ".join(f'{l["name"]} {l["pct"]}%' for l in langs)
    return svg(W, H + 14, "".join(body), fonts=["700", "800", "mono"], label=label,
               css=ENTRANCE_CSS, defs=gradient("blue"))


# ----------------------------------------------------------------- 5. activity heatmap
HEAT_OPACITY = [0.14, 0.34, 0.55, 0.8, 1.0]


def weeks_of(days):
    """Group days into Sunday-first weeks: [(week_index, weekday, day), ...], week count."""
    if not days:
        return [], 0
    first = dt.date.fromisoformat(days[0]["date"])
    origin = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    cells = []
    for day in days:
        offset = (dt.date.fromisoformat(day["date"]) - origin).days
        cells.append((offset // 7, offset % 7, day))
    return cells, cells[-1][0] + 1


def build_activity(d):
    W, H = 489, 147
    cells, count = weeks_of(d["days"])
    first = count - 26
    body = [f'<rect width="{W}" height="{H}" rx="13" fill="url(#bg)"/>', story_bars(W, 3),
            text(19.5, 29, "THE LAST 26 WEEKS", 7.2, weight=800, tracking=0.6)]
    present = {(w - first, r): day for w, r, day in cells if w >= first}
    for col in range(26):
        for row in range(7):
            day = present.get((col, row))
            if day is None and col == 25:
                opacity = 0.14  # days of the current week that have not happened yet
            else:
                opacity = HEAT_OPACITY[day["level"] if day else 0]
            cls = f'class="pop" {delay(.2 + col * .025)}' if day and day["level"] else ""
            body.append(f'<rect {cls} x="{19.5 + col * 8.9:.1f}" y="{48 + row * 9}" width="7" height="7" rx="1.6" '
                        f'fill="#fff" fill-opacity="{opacity}"/>')
    unit = lambda n: f'{n} {"day" if n == 1 else "days"}'
    for i, (label, value) in enumerate((("STREAK", unit(d["currentStreak"])),
                                        ("LONGEST STREAK", unit(d["longestStreak"])),
                                        ("CONTRIBUTIONS THIS YEAR", f'{d["contributions"]:,}'))):
        y = 50.5 + i * 32
        body.append(f'<g class="rise" {delay(.1 + .07 * i)}>'
                    + text(289, y, label, 7, mono=True, tracking=0.8, opacity=0.75)
                    + text(289, y + 14.5, value, 12.5, weight=800) + "</g>")
    label = (f'Last 26 weeks of contributions. Current streak {unit(d["currentStreak"])}, longest '
             f'{unit(d["longestStreak"])}, {d["contributions"]} contributions this year.')
    return svg(W, H + 14, "".join(body), fonts=["800", "mono"], label=label,
               css=ENTRANCE_CSS, defs=gradient("green"))


# ----------------------------------------------------------------- 6. rotating 3D skyline
LEVEL_HEIGHT = {1: 3.0, 2: 5.0, 3: 7.5, 4: 10.0}
TOPS = ["#1f7a42", "#2ea043", "#3fc75a", "#5ae870"]
FRONTS = ["#136032", "#1f7f39", "#2b9e47", "#3abf55"]
SIDES = ["#0b4323", "#155d29", "#1e7534", "#289141"]


def bar_height(day, peak):
    if day.get("count") is not None and peak:
        return 2.0 + 9.0 * math.sqrt(day["count"] / peak) if day["count"] else 0.0
    return LEVEL_HEIGHT.get(day["level"], 0.0)


def build_skyline(d):
    W, H = 489, 286
    cells, count = weeks_of(d["days"])
    peak = max((c[2].get("count") or 0 for c in cells), default=0)
    U, K, C = 8.25, 0.52, 0.854            # px per cell, sin(pitch), cos(pitch)
    CX, CY = 244.5, 188.0
    busy = sum(1 for c in cells if c[2]["level"])
    T, FRAMES = 14.0, 28 if busy <= 120 else 16  # fewer keyframes keep a busy year light
    yaws = [22 + 12 * math.sin(2 * math.pi * i / FRAMES) for i in range(FRAMES + 1)]
    ox, oy = count / 2, 3.5

    def project(x, y, z, yaw):
        a = math.radians(yaw)
        rx = (x - ox) * math.cos(a) - (y - oy) * math.sin(a)
        ry = (x - ox) * math.sin(a) + (y - oy) * math.cos(a)
        return CX + rx * U, CY + ry * U * K - z * U * C

    def face(corners, fill, extra=""):
        frames = [" ".join("%.1f,%.1f" % project(*c, yaw) for c in corners) for yaw in yaws]
        return (f'<polygon points="{frames[0]}" fill="{fill}" {extra}>'
                f'<animate attributeName="points" dur="{T}s" repeatCount="indefinite" values="{";".join(frames)}"/>'
                "</polygon>")

    def plane(content, z, cls=""):
        """Anything flat and horizontal: drawn in plan view, then rotated and squashed."""
        spin = ";".join(f"{y:.3f}" for y in yaws)
        return (f'<g transform="translate({CX} {CY - z * U * C:.2f}) scale({U} {U * K:.4f})">'
                f'<g transform="rotate({yaws[0]:.3f})">'
                f'<animateTransform attributeName="transform" type="rotate" dur="{T}s" repeatCount="indefinite" values="{spin}"/>'
                f'<g transform="translate({-ox} {-oy})">{content}</g></g></g>')

    x0, x1, y0, y1, depth = -0.8, count + 0.8, -0.8, 7.8, -1.6
    body = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="13" fill="url(#bg)" stroke="#30363d"/>']
    # slab sides, then its top and the empty tiles
    body.append(face([(x0, y1, 0), (x1, y1, 0), (x1, y1, depth), (x0, y1, depth)], "#12171e"))
    body.append(face([(x1, y0, 0), (x1, y1, 0), (x1, y1, depth), (x1, y0, depth)], "#0b0f14"))
    tiles = [f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#1b212a"/>']
    tiles += [f'<rect x="{w + .08}" y="{r + .08}" width=".84" height=".84" rx=".18" fill="#2a313c"/>' for w, r, _ in cells]
    months, seen = [], None
    for w, r, day in cells:
        month = dt.date.fromisoformat(day["date"]).strftime("%b")
        if r == 0 and month != seen:
            if seen is not None and w < count - 2:
                months.append(f'<text x="{w}" y="10.3" font-family="{MONO}" font-size="1.9" fill="#8b949e">{month}</text>')
            seen = month
    body.append(plane("".join(tiles + months), 0))
    # shrink all bars together if any would climb into the header
    scale = 1.0
    for w, r, day in cells:
        h = bar_height(day, peak)
        if h:
            for yaw in yaws:
                px, ground = project(w + .08, r + .08, 0, yaw)
                limit = 66 if px < 270 else 48
                scale = min(scale, (ground - limit) / (h * U * C))
    # bars, painted back to front (weeks left to right, days top to bottom)
    for w, r, day in sorted(cells, key=lambda c: (c[0], c[1])):
        h = bar_height(day, peak) * scale
        if not h:
            continue
        lv = max(1, min(4, day["level"])) - 1
        a, b, c, e = w + .08, w + .92, r + .08, r + .92
        body.append(
            f'<g class="drop" {delay(.2 + w * .018)}>'
            + face([(a, e, 0), (b, e, 0), (b, e, h), (a, e, h)], FRONTS[lv])
            + face([(b, c, 0), (b, e, 0), (b, e, h), (b, c, h)], SIDES[lv])
            + face([(a, c, h), (b, c, h), (b, e, h), (a, e, h)], TOPS[lv])
            + "</g>")

    # header
    active = sum(1 for _, _, day in cells if day["level"])
    body.append("".join(
        f'<rect x="{13.5 + i * 116.25:.2f}" y="9" width="113.25" height="1.8" rx=".9" fill="#fff" fill-opacity=".22"/>'
        f'<rect x="{13.5 + i * 116.25:.2f}" y="9" width="0" height="1.8" rx=".9" fill="#fff">'
        f'<animate attributeName="width" dur="{T}s" repeatCount="indefinite" '
        f'values="0;0;113.25;113.25" keyTimes="0;{i / 4};{(i + 1) / 4};1"/></rect>'
        for i in range(4)))
    body.append(text(19.5, 29, "THE YEAR IN 3D", 7.2, weight=800, tracking=0.8))
    body.append(text(19.5, 55, f'{d["contributions"]:,}', 22, weight=800))
    offset = 19.5 + width(f'{d["contributions"]:,}', "800", 22) + 8
    body.append(text(round(offset, 1), 55, f'contributions · {plural(active, "active day")}', 9, opacity=0.8))
    body.append(text(385, 29, "LESS", 6.5, mono=True, opacity=0.6, anchor="end"))
    for i, colour in enumerate(["#2a313c"] + TOPS):
        body.append(f'<rect x="{389 + i * 9}" y="23" width="7" height="7" rx="1.6" fill="{colour}"/>')
    body.append(text(469, 29, "MORE", 6.5, mono=True, opacity=0.6, anchor="end"))
    body.append(text(469, 40, "taller = busier day", 6.5, mono=True, opacity=0.6, anchor="end"))

    css = (f".drop{{animation:drop .8s {EASE_OUT} both}}"
           "@keyframes drop{from{opacity:0;transform:translateY(-14px)}}"
           "@keyframes fade{from{opacity:0}}"
           "@media (prefers-reduced-motion:reduce){.drop{animation-name:fade}}")
    defs = ('<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#171d26"/>'
            '<stop offset="1" stop-color="#0d1117"/></linearGradient>')
    return svg(W, H + 14, "".join(body), fonts=["400", "800", "mono"],
               label=f'Rotating 3D skyline of the last year: {d["contributions"]} contributions on {active} days',
               css=css, defs=defs)


# ----------------------------------------------------------------- 7. STL model
def stl_box(x0, y0, z0, x1, y1, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [((0, 0, -1), (0, 2, 1), (0, 3, 2)), ((0, 0, 1), (4, 5, 6), (4, 6, 7)),
             ((0, -1, 0), (0, 1, 5), (0, 5, 4)), ((0, 1, 0), (3, 7, 6), (3, 6, 2)),
             ((-1, 0, 0), (0, 4, 7), (0, 7, 3)), ((1, 0, 0), (1, 2, 6), (1, 6, 5))]
    out = []
    for normal, *triangles in faces:
        for tri in triangles:
            out.append("facet normal %d %d %d" % normal)
            out.append("outer loop")
            out += ["vertex %g %g %g" % tuple(round(c, 2) for c in v[i]) for i in tri]
            out.append("endloop")
            out.append("endfacet")
    return out


def build_stl(d):
    cells, count = weeks_of(d["days"])
    peak = max((c[2].get("count") or 0 for c in cells), default=0)
    bars = [(w, 6 - r, bar_height(day, peak)) for w, r, day in cells]
    bars = [b for b in bars if b[2]]
    if len(bars) > 130:  # keep the README small: one tower per week once the year gets busy
        weekly = {}
        for w, _, h in bars:
            weekly[w] = weekly.get(w, 0) + h
        top = max(weekly.values())
        bars = [(w, 3, 2 + 14 * v / top) for w, v in sorted(weekly.items())]
    lines = ["solid contributions"]
    lines += stl_box(-1, -1, -1.5, count + 1, 8, 0)
    for x, y, h in bars:
        lines += stl_box(x + .08, y + .08, 0, x + .92, y + .92, h * .9)
    lines.append("endsolid contributions")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------- README blocks
def replace_block(readme, name, content):
    pattern = re.compile(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)", re.S)
    return pattern.sub(lambda m: f"{m[1]}\n{content}\n{m[2]}", readme)


def update_readme(d, stl):
    path = ROOT / "README.md"
    readme = path.read_text(encoding="utf-8")
    base = f'https://raw.githubusercontent.com/{d["login"]}/{d["login"]}/main/assets'
    def link(target, image, alt):
        quoted = {'"': "&quot;"}
        return f'<a href="{escape(target, quoted)}"><img src="{base}/{image}" width="50%" alt="{escape(alt, quoted)}"></a>'

    cards, buttons = [], []
    for i, p in enumerate(d["projects"]):
        repo = f'https://github.com/{p.get("owner") or d["login"]}/{p["name"]}'
        site = p.get("website")
        cards.append(link(repo, f"project-{i + 1}.svg", p["name"]))
        buttons.append(link(site or repo, f"project-{i + 1}-site.svg",
                            f'Visit the {p["name"]} website' if site
                            else f'{p["name"]}: {"no code uploaded yet" if p.get("empty") else "no website yet"}'))
    rows = [f'<p>{"".join(cards[i:i + 2])}<br>{"".join(buttons[i:i + 2])}</p>' for i in range(0, len(cards), 2)]
    readme = replace_block(readme, "projects", "\n".join(rows))
    readme = replace_block(readme, "stl", f"\n```stl\n{stl}```\n")
    path.write_text(readme, encoding="utf-8")


# ----------------------------------------------------------------- live data
QUERY = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    name login avatarUrl(size:460)
    followers { totalCount }
    allRepositories: repositories(ownerAffiliations:OWNER, privacy:PUBLIC) { totalCount }
    repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC,
                 orderBy:{field:PUSHED_AT, direction:DESC}) {
      nodes { ...card languages(first:20, orderBy:{field:SIZE, direction:DESC}) { edges { size node { name } } } }
    }
    forkRepositories: repositories(first:50, ownerAffiliations:OWNER, isFork:true, privacy:PUBLIC,
                                   orderBy:{field:PUSHED_AT, direction:DESC}) { nodes { ...card } }
    pinnedItems(first:6, types:REPOSITORY) { nodes { ... on Repository { ...card } } }
    year: contributionsCollection(from:$from, to:$to) { ...activity }
    rolling: contributionsCollection { ...activity }
  }
}
fragment card on Repository {
  name description homepageUrl isEmpty stargazerCount forkCount isFork isPrivate createdAt pushedAt
  defaultBranchRef { target { ... on Commit { committedDate } } }
  owner { login } primaryLanguage { name }
}
fragment source on Repository { name isFork owner { login } }
fragment activity on ContributionsCollection {
  totalCommitContributions totalPullRequestContributions totalRepositoryContributions
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount contributionLevel } } }
  commitContributionsByRepository(maxRepositories:100) {
    repository { ...source } contributions(first:100) { nodes { occurredAt commitCount } }
  }
  pullRequestContributionsByRepository(maxRepositories:100) {
    repository { ...source } contributions(first:100) { nodes { occurredAt } }
  }
  issueContributionsByRepository(maxRepositories:100) {
    repository { ...source } contributions(first:100) { nodes { occurredAt } }
  }
  pullRequestReviewContributionsByRepository(maxRepositories:100) {
    repository { ...source } contributions(first:100) { nodes { occurredAt } }
  }
  repositoryContributions(first:100) { nodes { occurredAt repository { ...source } } }
}
"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def flatten(collection):
    return [{"date": day["date"], "count": day["contributionCount"], "level": LEVELS[day["contributionLevel"]]}
            for week in collection["contributionCalendar"]["weeks"] for day in week["contributionDays"]]


def is_counted(repo, login, mode):
    """Does work in this repository count under the chosen "count" setting?"""
    if mode == "all":
        return True
    own = repo["owner"]["login"].lower() == login.lower() and not repo["isFork"]
    return own and (mode == "own" or repo["name"].lower() != login.lower())


def activity(collection, login, mode):
    """Daily numbers and totals, with the work that does not count taken out."""
    days = flatten(collection)
    totals = {"contributions": collection["contributionCalendar"]["totalContributions"],
              "commits": collection["totalCommitContributions"],
              "pullRequests": collection["totalPullRequestContributions"],
              "newRepos": collection["totalRepositoryContributions"]}
    if mode == "all":
        return days, totals
    items = []  # (date, amount, repository, which total it belongs to)
    for field, kind in (("commitContributionsByRepository", "commits"),
                        ("pullRequestContributionsByRepository", "pullRequests"),
                        ("issueContributionsByRepository", None),
                        ("pullRequestReviewContributionsByRepository", None)):
        for group in collection[field]:
            items += [(n["occurredAt"][:10], n.get("commitCount", 1), group["repository"], kind)
                      for n in group["contributions"]["nodes"]]
    items += [(n["occurredAt"][:10], 1, n["repository"], "newRepos")
              for n in collection["repositoryContributions"]["nodes"]]
    removed = {}
    for date, amount, repo, kind in items:
        if not is_counted(repo, login, mode):
            removed[date] = removed.get(date, 0) + amount
            totals["contributions"] -= amount
            if kind:
                totals[kind] -= amount
    for day in days:
        day["count"] = max(0, day["count"] - removed.get(day["date"], 0))
    peak = max((day["count"] for day in days), default=0)
    for day in days:
        day["level"] = min(4, math.ceil(day["count"] * 4 / peak)) if day["count"] else 0
    totals = {k: max(0, v) for k, v in totals.items()}
    return days, totals


def changed(repo):
    """When the code last changed, or when the repository appeared if that is later.

    The push time is not used: it also moves when only a website branch is uploaded.
    """
    commit = ((repo.get("defaultBranchRef") or {}).get("target") or {}).get("committedDate")
    return max(commit or "", repo.get("createdAt") or "") or repo.get("pushedAt") or ""


def pick_projects(user, config):
    """Newest work first, so a repository you add shows up on the next refresh.

    Your own public repositories, plus forks that are pinned or named in "includeForks".
    Names in "featured" always lead.
    """
    login = user["login"].lower()
    skip = set(config.get("excludeRepos", []))
    own = user["repositories"]["nodes"]
    pinned = [r for r in user["pinnedItems"]["nodes"] if r and not r["isPrivate"]]
    pool = [r for r in own if r["name"].lower() != login]
    wanted = set(config.get("includeForks", []))
    forks = [r for r in user["forkRepositories"]["nodes"] if r["name"] in wanted]
    pool += forks
    pool += [r for r in pinned if r["isFork"] or r["owner"]["login"].lower() != login]
    pool.sort(key=changed, reverse=True)
    featured = [r for name in config.get("featured", []) for r in own + forks + pinned if r["name"] == name]
    projects, seen = [], set()
    for r in featured + pool:
        key = (r["owner"]["login"], r["name"])
        if key in seen or r["name"] in skip:
            continue
        seen.add(key)
        projects.append({"name": r["name"], "owner": r["owner"]["login"], "description": r["description"],
                         "stars": r["stargazerCount"], "forks": r["forkCount"],
                         "language": (r["primaryLanguage"] or {}).get("name"),
                         "updated": changed(r)[:10] or None,
                         "homepage": r.get("homepageUrl") or None, "empty": bool(r.get("isEmpty"))})
    return projects[:config.get("projectCount", 6)]


def probe(url):
    """True if the page answers, False if it clearly does not exist, None if we cannot tell."""
    request = urllib.request.Request(url, headers={"User-Agent": "profile-cards"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            # a protected preview bounces to a sign-in page, which is no use to a visitor
            return response.status == 200 and "vercel.com/login" not in response.geturl() \
                and "vercel.com/sso" not in response.geturl()
    except urllib.error.HTTPError as error:
        return False if error.code in (401, 403, 404, 410) else None
    except (OSError, ValueError):
        return None


def deployed_url(owner, name, token):
    """Address of the latest successful production deployment (Vercel, Netlify and the like)."""
    def get(url):
        request = urllib.request.Request(url, headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"})
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)

    try:
        for deployment in get(f"https://api.github.com/repos/{owner}/{name}/deployments?environment=Production&per_page=5"):
            for status in get(deployment["statuses_url"]):
                if status["state"] == "success" and status.get("environment_url"):
                    return status["environment_url"]
    except (OSError, ValueError, KeyError):
        pass
    return None


def find_website(project, config, token, previous=None):
    """The address behind a card's "Visit website" button, or None.

    In order: "websites" in config.json, the repository's own Website field, a GitHub Pages
    site, then a production deployment. Detected addresses must answer before they are shown.
    """
    name, owner = project["name"], project["owner"]
    chosen = config.get("websites", {})
    if name in chosen:
        return chosen[name] or None  # an empty string hides the button
    home = (project.get("homepage") or "").strip()
    if home:
        home = home if "://" in home else f"https://{home}"
        if home.startswith(("https://", "http://")) and not home.split("://")[1].startswith(("github.com/", "www.github.com/")):
            return home
    pages = f"https://{owner.lower()}.github.io/{name}/"
    answered = probe(pages)
    if answered:
        return pages
    deployed = deployed_url(owner, name, token)
    if deployed and probe(deployed):
        return deployed
    return previous if answered is None else None  # keep the last known address through a hiccup


def streaks(days, today):
    longest = run = 0
    for day in days:
        run = run + 1 if day["count"] else 0
        longest = max(longest, run)
    past = [d for d in days if d["date"] <= today.isoformat()]
    if past and past[-1]["date"] == today.isoformat() and not past[-1]["count"]:
        past = past[:-1]  # today is not over yet
    current = 0
    for day in reversed(past):
        if not day["count"]:
            break
        current += 1
    return current, longest


def shape(user, config, today, year):
    """Turn the GraphQL response into the flat dictionary the renderers use."""
    login = user["login"]
    mode = config.get("count", "all")
    if mode not in ("all", "own", "projects"):
        sys.exit(f'config.json: "count" must be "all", "own" or "projects", not "{mode}"')
    skip_repos = set(config.get("excludeRepos", []))
    repos = [r for r in user["repositories"]["nodes"] if r["name"] not in skip_repos]
    work = sorted((r for r in repos if r["name"].lower() != login.lower()), key=changed, reverse=True)
    skip = set(config.get("excludeLanguages", []))
    sizes = {}
    for repo in work:  # the profile repository only holds the card generator, so it is left out
        for edge in repo["languages"]["edges"]:
            if edge["node"]["name"] not in skip:
                sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]
    total = sum(sizes.values()) or 1
    languages = [{"name": n, "pct": round(s * 100 / total)} for n, s in sorted(sizes.items(), key=lambda kv: -kv[1])[:4]]

    year_days, totals = activity(user["year"], login, mode)
    year_days = [d for d in year_days if d["date"] <= today.isoformat()]
    by_weekday = [0] * 7
    for day in year_days:
        by_weekday[(dt.date.fromisoformat(day["date"]).weekday() + 1) % 7] += day["count"]
    best = max(range(7), key=lambda i: by_weekday[i])
    rolling, _ = activity(user["rolling"], login, mode)
    current, _ = streaks(rolling, today)
    _, longest = streaks(year_days, today)

    latest = work[0]["name"] if work else login
    top = max(work, key=lambda r: r["stargazerCount"]) if work else {"name": login, "stargazerCount": 0}

    return {
        "year": year, "count": mode, "login": login, "name": user["name"] or login, "tagline": config.get("tagline"),
        "followers": user["followers"]["totalCount"], "repoCount": user["allRepositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        **totals,
        "busiestDay": {"name": DAY_NAMES[best], "count": by_weekday[best]},
        "currentStreak": current, "longestStreak": longest,
        "topRepo": {"name": top["name"], "stars": top["stargazerCount"]},
        "currentProject": latest, "languages": languages, "projects": pick_projects(user, config), "days": rolling,
    }


def fetch(config):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    today = dt.datetime.now(dt.timezone.utc).date()
    year = today.year - 1 if today.month == 1 else today.year  # January shows last year's recap
    end = min(today, dt.date(year, 12, 31))
    payload = {"query": QUERY, "variables": {"login": config["login"], "from": f"{year}-01-01T00:00:00Z",
                                              "to": f"{end}T23:59:59Z"}}
    request = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(payload).encode(),
                                     headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.load(response)
    if result.get("errors"):
        sys.exit(f"GitHub API error: {result['errors']}")
    user = result["data"]["user"]
    data = shape(user, config, today, year)
    old = load("data.json") if (HERE / "data.json").exists() else {}
    known = {(p.get("owner"), p["name"]): p.get("website") for p in old.get("projects", [])}
    for project in data["projects"]:
        project["website"] = find_website(project, config, token, known.get((project["owner"], project["name"])))
    with urllib.request.urlopen(user["avatarUrl"], timeout=60) as response:
        (HERE / "avatar.jpg").write_bytes(response.read())
    (HERE / "data.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def render():
    d = load("data.json")
    d["tagline"] = load("config.json").get("tagline")
    ASSETS.mkdir(exist_ok=True)
    stl = build_stl(d)
    files = {"story.svg": build_story(d), "meet.svg": build_meet(d), "languages.svg": build_languages(d),
             "activity.svg": build_activity(d), "skyline.svg": build_skyline(d), "contributions.stl": stl}
    for i, project in enumerate(d["projects"]):
        files[f"project-{i + 1}.svg"] = build_project(project, i)
        files[f"project-{i + 1}-site.svg"] = build_button(project, i)
    for stale in ASSETS.glob("project-*.svg"):
        if stale.name not in files:
            stale.unlink()
    for name, content in files.items():
        (ASSETS / name).write_text(content, encoding="utf-8")
    update_readme(d, stl)
    print("built", ", ".join(files))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true", help="refresh data from GitHub before rendering")
    if parser.parse_args().fetch:
        fetch(load("config.json"))
    render()
