"""Build the profile README extras: animated name, daily Wordoku, commit card,
and activity log, each in a light and a dark variant.

Run: python3 extras/build.py
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import random
import re
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "assets"
FONT_WOFF2 = HERE / "geist-mono.woff2"

# GitHub's light and dark page colors, so the cards read as part of the page.
THEMES = {
    "light": {"page": "#ffffff", "ink": "#1f2328", "gray": "#59636e", "line": "#d1d9e0",
              "blue": "#0969da", "amber": "#9a6b12", "green": "#1a7f37",
              "wash": "#f9f2da", "select": "#e8edf7", "focus": "#33598f",
              "accent": "#33599e", "card": "#ffffff", "button2": "#f6f5f3"},
    "dark": {"page": "#0d1117", "ink": "#f0f6fc", "gray": "#9198a1", "line": "#3d444d",
             "blue": "#4493f8", "amber": "#e3b341", "green": "#3fb950",
             "wash": "#332f1c", "select": "#1b2638", "focus": "#6d8fc9",
             "accent": "#6d8fc9", "card": "#161b22", "button2": "#21262d"},
}

FONT_FACE = (
    "@font-face{font-family:G;font-weight:100 900;src:url(data:font/woff2;base64,"
    + base64.b64encode(FONT_WOFF2.read_bytes()).decode()
    + ") format('woff2')}"
)
MONO = "G,ui-monospace,SFMono-Regular,Menlo,monospace"
ADVANCE = 0.6  # Geist Mono advance width, in em


def svg(width: int, height: int, theme: dict, style: str, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(label)}">'
        f"<style>{FONT_FACE}text{{font-family:{MONO}}}{style}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}.cur,[style*=scrim],[style*=label],[style*=word],[style*=meaning],[style*=prompt],[style*=dim],[style*=card]{opacity:0!important}.a{transform:none!important}g[class^=s]{opacity:0!important}path[class^=t]{opacity:1!important}}"
        f'</style><rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="8" fill="{theme["page"]}" stroke="{theme["line"]}"/>{body}</svg>'
    )


def write(name: str, content: str) -> None:
    """Write assets/<stem>.<hash>.svg and point the README at it. GitHub caches
    README images by URL, so a changed image needs a new name to show up."""
    stem = name.removesuffix(".svg")
    digest = hashlib.sha256(content.encode()).hexdigest()[:8]
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob(f"{stem}.*.svg"):
        old.unlink()
    (OUT / name).unlink(missing_ok=True)
    (OUT / f"{stem}.{digest}.svg").write_text(content)
    readme = HERE.parent / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(rf"extras/assets/{re.escape(stem)}(\.[0-9a-f]{{8}})?\.svg", f"extras/assets/{stem}.{digest}.svg", text))


# 1. Pixel name that denoises ---------------------------------------------------

def build_pixel_name(theme_name: str, theme: dict) -> None:
    """The name in the portfolio's MesloLGS bold pixel glyphs. Each letter
    cycles through the symbols the portfolio's denoise.mjs uses, settles at its
    own moment (left to right, with jitter), holds, then scrambles again."""
    font = json.loads((HERE / "glyphs.json").read_text())
    adv, gh = font["advance"], font["height"]
    name = "Joaquin Almora"
    symbols = "#%&@$*+=?/<>{}[]~^"
    pad_x, pad_y, px = 16, 6, 3
    rows = [y for c in font["glyphs"].values() for y in range(gh) if "1" in c[y * adv:(y + 1) * adv]]
    top, bottom = min(rows), max(rows)
    W, H = (len(name) * adv + 2 * pad_x) * px, (bottom - top + 1 + 2 * pad_y) * px

    def glyph_path(char: str, col: int) -> str:
        bits, out = font["glyphs"][char], []
        for y in range(top, bottom + 1):
            x = 0
            while x < adv:
                if bits[y * adv + x] == "1":
                    n = 1
                    while x + n < adv and bits[y * adv + x + n] == "1":
                        n += 1
                    gx, gy = (pad_x + col * adv + x) * px, (pad_y + y - top) * px
                    out.append(f"M{gx} {gy}h{n * px}v{px}h-{n * px}z")
                    x += n
                else:
                    x += 1
        return "".join(out)

    rng = random.Random(7)
    cycle, flicker, frames = 10.0, 0.07, 8
    pct = lambda t: f"{100 * t / cycle:.2f}%"
    style = [f".n{{opacity:0;animation:flick {frames * flicker:.2f}s steps(1) infinite}}"
             f"@keyframes flick{{0%{{opacity:1}}{100 / frames:.2f}%,100%{{opacity:0}}}}"]
    body = []
    for i, char in enumerate(name):
        if char == " ":
            continue
        settle = 0.3 + i * 0.07 + rng.uniform(0, 0.5)
        unsettle = 9.0 + rng.uniform(0, 0.8)
        style.append(
            f"@keyframes s{i}{{0%,{pct(settle)}{{opacity:1}}{pct(settle + .01)},{pct(unsettle)}{{opacity:0}}{pct(unsettle + .01)},100%{{opacity:1}}}}"
            f"@keyframes t{i}{{0%,{pct(settle)}{{opacity:0}}{pct(settle + .01)},{pct(unsettle)}{{opacity:1}}{pct(unsettle + .01)},100%{{opacity:0}}}}"
            f".s{i}{{animation:s{i} {cycle}s linear infinite}}.t{i}{{opacity:0;animation:t{i} {cycle}s linear infinite}}"
        )
        offset = rng.random()
        noise = []
        for k in range(frames):
            color = theme["amber"] if rng.random() < 0.15 else theme["gray"]
            noise.append(f'<path class="n" style="animation-delay:{-k * flicker - offset:.2f}s" fill="{color}" '
                         f'd="{glyph_path(rng.choice(symbols), i)}"/>')
        body.append(f'<g class="s{i}">{"".join(noise)}</g>')
        body.append(f'<path class="t{i}" fill="{theme["ink"]}" d="{glyph_path(char, i)}"/>')
    write(f"pixel-name-{theme_name}.svg", svg(W, H, theme, "".join(style), "".join(body), name))


# 2. Wordoku --------------------------------------------------------

# A real exported level from the Wordoku app (ios-app-20260613-en-easy-59-v0-discovery),
# as used by the portfolio's playable demo. The word runs along the anti-diagonal.
LEVEL = {
    "word": "DISCOVERY",
    "meaning": "The act of finding something new",  # WordMeaningProvider.swift
    "solution": [
        4, 8, 2, 7, 1, 5, 6, 3, 0,
        0, 6, 3, 8, 2, 4, 7, 1, 5,
        7, 5, 1, 0, 3, 6, 2, 4, 8,
        6, 0, 4, 1, 7, 3, 8, 5, 2,
        5, 3, 8, 6, 4, 2, 1, 0, 7,
        1, 2, 7, 5, 8, 0, 4, 6, 3,
        3, 1, 6, 2, 0, 8, 5, 7, 4,
        2, 7, 0, 4, 5, 1, 3, 8, 6,
        8, 4, 5, 3, 6, 7, 0, 2, 1,
    ],
    "word_cells": [r * 9 + 8 - r for r in range(9)],
}


def count_solutions(grid: list[int | None], limit: int = 2) -> int:
    rows = [0] * 9
    cols = [0] * 9
    boxes = [0] * 9
    for i, v in enumerate(grid):
        if v is not None:
            r, c = divmod(i, 9)
            bit = 1 << v
            rows[r] |= bit
            cols[c] |= bit
            boxes[r // 3 * 3 + c // 3] |= bit
    blanks = [i for i, v in enumerate(grid) if v is None]
    found = 0

    def search() -> None:
        nonlocal found
        best, best_mask, best_count = -1, 0, 10
        for i in blanks:
            if grid[i] is not None:
                continue
            r, c = divmod(i, 9)
            mask = ~(rows[r] | cols[c] | boxes[r // 3 * 3 + c // 3]) & 0x1FF
            n = bin(mask).count("1")
            if n < best_count:
                best, best_mask, best_count = i, mask, n
                if n == 0:
                    return
        if best < 0:
            found += 1
            return
        r, c = divmod(best, 9)
        b = r // 3 * 3 + c // 3
        for v in range(9):
            bit = 1 << v
            if best_mask & bit:
                grid[best] = v
                rows[r] |= bit; cols[c] |= bit; boxes[b] |= bit
                search()
                rows[r] ^= bit; cols[c] ^= bit; boxes[b] ^= bit
                grid[best] = None
                if found >= limit:
                    return

    search()
    return found


def make_puzzle() -> dict:
    """The app level's solution with blanks cut down to 30 givens, keeping
    exactly one solution."""
    rng = random.Random(59)
    solution = LEVEL["solution"]
    puzzle: list[int | None] = list(solution)
    for i in rng.sample(range(81), 81):
        if sum(v is not None for v in puzzle) <= 30:
            break
        keep = puzzle[i]
        puzzle[i] = None
        if count_solutions(list(puzzle)) != 1:
            puzzle[i] = keep
    return {**LEVEL, "puzzle": puzzle}


def solve_order(p: dict, rng: random.Random) -> list[int]:
    """The order a person would fill the blanks: always a cell with the fewest
    candidates left, ties broken by chance."""
    grid = list(p["puzzle"])
    order = []
    while None in grid:
        best, fewest = [], 10
        for i, v in enumerate(grid):
            if v is not None:
                continue
            r, c = divmod(i, 9)
            seen = {grid[r * 9 + k] for k in range(9)} | {grid[k * 9 + c] for k in range(9)} | {
                grid[(r // 3 * 3 + k // 3) * 9 + c // 3 * 3 + k % 3] for k in range(9)}
            n = 9 - len(seen - {None})
            if n < fewest:
                best, fewest = [i], n
            elif n == fewest:
                best.append(i)
        i = rng.choice(best)
        grid[i] = p["solution"][i]
        order.append(i)
    return order


def build_wordoku(theme_name: str, theme: dict, p: dict) -> None:
    """Plays like the app (GridView.swift, WordRevealTiming.swift,
    GameHeaderViews.swift, GameControlsOverlays.swift): a selected cell fills
    the blanks, the hidden word climbs its diagonal one cell at a time, the
    word and its meaning fade up over the board, then the completion card
    appears. It holds, clears and loops."""
    cell, ox, oy = 36, 37, 22
    width, height = 398, 368
    start, step = 0.8, 0.11
    order = solve_order(p, random.Random(1))
    done = start + len(order) * step
    reveal = done + 0.22                       # initialRevealDelay
    stagger, lift = 0.10, 0.38                 # cellStagger, activeLiftDuration
    intro = reveal + 8 * stagger + 0.44 + 0.7  # last cell + springResponse + definition delay
    intro_out = intro + 3.6
    popup = intro_out + 0.3
    popup_out = popup + 4.2
    cycle = popup_out + 1.2
    clear = popup_out
    pct = lambda t: f"{100 * t / cycle:.2f}%"
    ink, gray, line = theme["ink"], theme["gray"], theme["line"]
    cx = lambda i: ox + i % 9 * cell
    cy = lambda i: oy + i // 9 * cell
    sans = "-apple-system,BlinkMacSystemFont,'SF Pro Text','Segoe UI',Helvetica,Arial,sans-serif"
    serif = "ui-serif,'New York',Georgia,'Times New Roman',serif"

    def fade(name: str, t_in: float, t_out: float, rise: float = 0, dur: float = 0.4) -> str:
        """Fade (and rise) in at t_in, fade out at t_out."""
        a = f"translateY({rise}px)" if rise else "none"
        return (f"@keyframes {name}{{0%,{pct(t_in)}{{opacity:0;transform:{a}}}"
                f"{pct(t_in + dur)},{pct(t_out)}{{opacity:1;transform:none}}"
                f"{pct(t_out + .35)},100%{{opacity:0;transform:none}}}}")

    def letter(i: int, attrs: str) -> str:
        return (f'<text x="{cx(i) + cell / 2}" y="{cy(i) + cell / 2 + 6.5}" text-anchor="middle" '
                f'font-size="18" {attrs}>{p["word"][p["solution"][i]]}</text>')

    style = [
        f".b text{{font-family:{sans}}}.b .serif{{font-family:{serif}}}",
        f".a{{animation:{cycle:.2f}s ease-out infinite;transform-box:fill-box;transform-origin:center}}",
        "line,rect.grid{shape-rendering:crispEdges}",
        f"@keyframes cursor{{0%,{pct(start - .01)}{{opacity:0;transform:translate({cx(order[0])}px,{cy(order[0])}px)}}"
        + "".join(f"{pct(start + k * step)}{{opacity:1;transform:translate({cx(i)}px,{cy(i)}px)}}" for k, i in enumerate(order))
        + f"{pct(done)},100%{{opacity:0}}}}",
        f".cur{{animation:cursor {cycle:.2f}s steps(1) infinite}}",
        fade("scrim", intro, intro_out),
        fade("label", intro + .15, intro_out),
        fade("word", intro + .15, intro_out, rise=10, dur=.5),
        fade("meaning", intro + .75, intro_out, rise=12, dur=.5),
        fade("prompt", intro + 1.5, intro_out),
        fade("dim", popup, popup_out, dur=.3),
        f"@keyframes card{{0%,{pct(popup)}{{opacity:0;transform:scale(.94)}}{pct(popup + .35)},{pct(popup_out)}{{opacity:1;transform:scale(1)}}"
        f"{pct(popup_out + .35)},100%{{opacity:0;transform:scale(1)}}}}",
    ]
    body = ['<g class="b">',
            f'<rect class="cur" x="0" y="0" width="{cell}" height="{cell}" fill="{theme["select"]}" stroke="{theme["focus"]}" stroke-width="2.4"/>']
    for i in range(81):
        if p["puzzle"][i] is not None:
            body.append(letter(i, f'font-weight="600" fill="{ink}"'))
    for k, i in enumerate(order):
        t = start + k * step
        style.append(f"@keyframes f{k}{{0%,{pct(t)}{{opacity:0}}{pct(t + .12)},{pct(clear)}{{opacity:1}}{pct(clear + .4)},100%{{opacity:0}}}}")
        body.append(letter(i, f'class="a" style="animation-name:f{k}" fill="{ink}" fill-opacity=".78"'))
    grid = []
    for k in range(1, 9):
        if k % 3:
            grid.append(f'<line x1="{ox + k * cell}" y1="{oy}" x2="{ox + k * cell}" y2="{oy + 9 * cell}" stroke="{line}"/>')
            grid.append(f'<line x1="{ox}" y1="{oy + k * cell}" x2="{ox + 9 * cell}" y2="{oy + k * cell}" stroke="{line}"/>')
    for k in (3, 6):
        grid.append(f'<line x1="{ox + k * cell}" y1="{oy}" x2="{ox + k * cell}" y2="{oy + 9 * cell}" stroke="{ink}" stroke-width="2"/>')
        grid.append(f'<line x1="{ox}" y1="{oy + k * cell}" x2="{ox + 9 * cell}" y2="{oy + k * cell}" stroke="{ink}" stroke-width="2"/>')
    grid.append(f'<rect class="grid" x="{ox}" y="{oy}" width="{cell * 9}" height="{cell * 9}" fill="none" stroke="{ink}" stroke-width="2"/>')
    body.append("".join(grid))
    # The staircase: each word cell gets the yellow wash and lifts, one after another.
    for n, i in enumerate(p["word_cells"]):
        t = reveal + n * stagger
        style.append(
            f"@keyframes w{n}{{0%,{pct(t)}{{opacity:0;transform:none}}"
            f"{pct(t + .12)}{{opacity:1;transform:translateY(-3px) scale(1.035)}}"
            f"{pct(t + lift)}{{opacity:1;transform:translateY(-3px) scale(1.035)}}"
            f"{pct(t + .64)},{pct(clear)}{{opacity:1;transform:none}}"
            f"{pct(clear + .4)},100%{{opacity:0;transform:none}}}}")
        body.append(f'<g class="a" style="animation-name:w{n}">'
                    f'<rect x="{cx(i) + 1}" y="{cy(i) + 1}" width="{cell - 2}" height="{cell - 2}" fill="{theme["wash"]}"/>'
                    + letter(i, f'font-weight="600" fill="{ink}"') + '</g>')

    # Word intro (WordIntroOverlay): label, word, meaning, prompt over the board.
    mid = width / 2
    body.append(f'<rect class="a" style="animation-name:scrim" x="1" y="1" width="{width - 2}" height="{height - 2}" rx="8" fill="{theme["page"]}" fill-opacity=".96"/>')
    body.append(f'<text class="a" style="animation-name:label" x="{mid}" y="118" text-anchor="middle" font-size="12" font-weight="600" letter-spacing="1.3" fill="{gray}">YOUR HIDDEN WORD</text>')
    body.append(f'<text class="a serif" style="animation-name:word" x="{mid + 3.5}" y="172" text-anchor="middle" font-size="36" font-weight="600" letter-spacing="7" fill="{ink}">{p["word"]}</text>')
    body.append(f'<text class="a" style="animation-name:meaning" x="{mid}" y="214" text-anchor="middle" font-size="17" fill="{gray}">{p["meaning"]}</text>')
    body.append(f'<text class="a" style="animation-name:prompt" x="{mid}" y="262" text-anchor="middle" font-size="12" fill="{gray}" fill-opacity=".9">Tap anywhere to continue</text>')

    # Completion card (CompletionPopupOverlay) over a dimmed board.
    cw, ch = 300, 286
    kx, ky = (width - cw) / 2, (height - ch) / 2
    body.append(f'<rect class="a" style="animation-name:dim" x="1" y="1" width="{width - 2}" height="{height - 2}" rx="8" fill="#000" fill-opacity=".18"/>')
    card = [
        f'<rect x="{kx}" y="{ky + 6}" width="{cw}" height="{ch}" rx="22" fill="#000" fill-opacity=".10"/>',
        f'<rect x="{kx}" y="{ky}" width="{cw}" height="{ch}" rx="22" fill="{theme["card"]}" stroke="{line}"/>',
        f'<circle cx="{mid}" cy="{ky + 44}" r="22" fill="{theme["accent"]}"/>',
        f'<path d="M{mid - 9} {ky + 44} l6 6 l12 -13" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<text x="{mid}" y="{ky + 96}" text-anchor="middle" font-size="20" font-weight="600" fill="{ink}">Level 59 Complete!</text>',
        f'<text x="{mid}" y="{ky + 118}" text-anchor="middle" font-size="13" fill="{gray}">You found the word</text>',
        f'<text class="serif" x="{mid + 2}" y="{ky + 154}" text-anchor="middle" font-size="25" font-weight="600" letter-spacing="4" fill="{theme["accent"]}">{p["word"]}</text>',
        f'<rect x="{kx + 24}" y="{ky + 180}" width="{cw - 48}" height="38" rx="11" fill="{theme["accent"]}"/>',
        f'<text x="{mid}" y="{ky + 204}" text-anchor="middle" font-size="14" font-weight="600" fill="#fff">Next Level</text>',
        f'<rect x="{kx + 24}" y="{ky + 228}" width="{cw - 48}" height="38" rx="11" fill="{theme["button2"]}" stroke="{line}"/>',
        f'<text x="{mid}" y="{ky + 252}" text-anchor="middle" font-size="13" font-weight="600" fill="{ink}">Back to Levels</text>',
    ]
    body.append(f'<g class="a" style="animation-name:card">{"".join(card)}</g>')
    body.append("</g>")
    write(f"wordoku-{theme_name}.svg", svg(width, height, theme, "".join(style), "".join(body),
                                           f"A Wordoku solving itself to reveal {p['word']}: {p['meaning']}"))


# 4. CommitGen card -------------------------------------------------------------

def build_commitgen(theme_name: str, theme: dict, data: dict) -> None:
    """A real CommitGen AI run on a staged diff, replayed line by line."""
    width = 760
    g, ink = theme["gray"], theme["ink"]
    lines = [(f'<tspan fill="{g}">$</tspan> git diff --cached --stat', ink)]
    for path, changed in data["stat"]:
        lines.append((f' {html.escape(path):<36}<tspan fill="{g}">|</tspan> {changed:>2} <tspan fill="{theme["green"]}">++++</tspan><tspan fill="{theme["amber"]}">--</tspan>', ink))
    lines.append((f'<tspan fill="{g}">$</tspan> commitgen suggest --ai', ink))
    lines.append((html.escape(data["suggested"]), theme["green"]))
    height = 34 + len(lines) * 24 + 16
    style = ".l{opacity:0;animation:in .3s ease-out forwards}@keyframes in{to{opacity:1}}"
    delays = [0.2, 0.6, 0.7, 0.8, 1.5, 2.6]
    body = [f'<text x="28" y="{34 + i * 24}" font-size="14" fill="{color}" class="l" xml:space="preserve" '
            f'style="animation-delay:{delays[i]}s">{t}</text>' for i, (t, color) in enumerate(lines)]
    body.append(f'<text x="{width - 28}" y="{height - 14}" text-anchor="end" font-size="11" fill="{g}">'
                f'staged diff from {data["source"]}</text>')
    write(f"commitgen-{theme_name}.svg", svg(width, height, theme, style, "".join(body),
                                             f"CommitGen suggests: {data['suggested']}"))


# 5. kubectl logs --------------------------------------------------------------

def build_log(theme_name: str, theme: dict, entries: list) -> None:
    width, line_h, top = 840, 22, 58
    height = top + len(entries) * line_h + 40
    style = (".l{opacity:0;animation:in .2s ease-out forwards}@keyframes in{to{opacity:1}}"
             ".cur{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")
    body = [f'<circle cx="{22 + k * 16}" cy="20" r="5" fill="{theme["line"]}"/>' for k in range(3)]
    body.append(f'<text x="22" y="46" font-size="13" fill="{theme["ink"]}"><tspan fill="{theme["gray"]}">$</tspan> kubectl logs -f joaquin -l contrib=open-source</text>')
    for i, (date, kind, ref, msg) in enumerate(entries):
        y = top + 16 + i * line_h
        level, color = ("MERGE", theme["green"]) if kind == "merge" else ("PUSH ", theme["blue"])
        short = ref.replace("COSC-499-W2025/capstone-project-team-7", "devfolio")
        msg = msg if len(msg) <= 50 else msg[:49] + "…"
        body.append(
            f'<text x="22" y="{y}" font-size="12.5" class="l" style="animation-delay:{0.4 + i * 0.22:.2f}s" xml:space="preserve">'
            f'<tspan fill="{theme["gray"]}">{date}</tspan>  <tspan fill="{color}" font-weight="600">{level}</tspan>  '
            f'<tspan fill="{theme["ink"]}">{html.escape(short):<28}</tspan> <tspan fill="{theme["gray"]}">{html.escape(msg)}</tspan></text>'
        )
    y = top + 16 + len(entries) * line_h
    body.append(f'<rect class="cur" x="22" y="{y - 12}" width="8" height="15" fill="{theme["ink"]}"/>')
    write(f"log-{theme_name}.svg", svg(width, height, theme, style, "".join(body), "Merged open-source pull requests as a log stream"))


def main() -> None:
    data = json.loads((HERE / "data.json").read_text())
    puzzle = make_puzzle()
    for name, theme in THEMES.items():
        build_pixel_name(name, theme)
        build_wordoku(name, theme, puzzle)
        build_commitgen(name, theme, data["commitgen"])
        build_log(name, theme, data["log"])


if __name__ == "__main__":
    main()
