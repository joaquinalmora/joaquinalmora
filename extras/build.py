"""Build the profile README extras: animated name, daily Wordoku, commit card,
and activity log, each in a light and a dark variant.

Run: python3 extras/build.py [YYYY-MM-DD]
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "assets"
FONT_WOFF2 = HERE / "geist-mono.woff2"

# The portfolio's palette (src/styles/global.css, src/lib/project-visuals.mjs).
THEMES = {
    "light": {"page": "#f0f0eb", "ink": "#242424", "gray": "#646464", "line": "#dcdcd6",
              "blue": "#2458b8", "amber": "#9a6b12", "green": "#23734d"},
    "dark": {"page": "#181818", "ink": "#ededed", "gray": "#a3a3a3", "line": "#373737",
             "blue": "#8fb9ff", "amber": "#e8c267", "green": "#7acf9d"},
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
        "@media (prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}.cur,[style*=hint]{opacity:0!important}g[class^=s]{opacity:0!important}path[class^=t]{opacity:1!important}}"
        f'</style><rect width="{width}" height="{height}" rx="8" fill="{theme["page"]}"/>{body}</svg>'
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content)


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


# 2. Daily Wordoku --------------------------------------------------------

WORDS = ["CAMPFIRES", "NIGHTMARE", "WORKPLACE", "COMPANIES", "BLUEPRINT",
         "AUTHORIZE", "DOWNRIGHT", "LONGITUDE", "DUPLICATE", "FARMHOUSE",
         "EDUCATION", "MOTHERING", "COPYRIGHT", "STOCKPILE"]
WORDS = [w for w in WORDS if len(set(w)) == 9 and len(w) == 9]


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


def make_puzzle(day: dt.date) -> dict:
    rng = random.Random(day.isoformat())
    word = WORDS[day.toordinal() % len(WORDS)]
    bands = rng.sample(range(3), 3)
    stacks = rng.sample(range(3), 3)
    row_order = [b * 3 + r for b in bands for r in rng.sample(range(3), 3)]
    col_order = [s * 3 + c for s in stacks for c in rng.sample(range(3), 3)]
    base = [[(3 * (r % 3) + r // 3 + c) % 9 for c in range(9)] for r in range(9)]
    grid = [[base[row_order[r]][col_order[c]] for c in range(9)] for r in range(9)]
    # Relabel so one row spells the word in order: that row is the hidden word.
    word_row = rng.randrange(9)
    relabel = {grid[word_row][c]: c for c in range(9)}
    solution = [relabel[grid[r][c]] for r in range(9) for c in range(9)]
    puzzle: list[int | None] = list(solution)
    for i in rng.sample(range(81), 81):
        if sum(v is not None for v in puzzle) <= 30:
            break
        keep = puzzle[i]
        puzzle[i] = None
        if count_solutions(list(puzzle)) != 1:
            puzzle[i] = keep
    return {"date": day.isoformat(), "word": word, "word_row": word_row, "puzzle": puzzle, "solution": solution}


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
    """The board solves itself: a cursor fills the blanks one by one, then the
    hidden word lights up, holds, and the board clears and starts over."""
    cell, ox, oy = 34, 46, 56
    width, height = 398, 410
    cycle, start, step = 13.0, 0.8, 0.12
    order = solve_order(p, random.Random(p["date"]))
    done = start + len(order) * step
    reveal, clear = done + 0.4, cycle - 0.8
    pct = lambda t: f"{100 * t / cycle:.2f}%"
    ink, gray, amber, line = theme["ink"], theme["gray"], theme["amber"], theme["line"]
    word_y = oy + p["word_row"] * cell

    style = [
        f".a{{animation:{cycle}s linear infinite}}",
        f"@keyframes glow{{0%,{pct(reveal)}{{opacity:0}}{pct(reveal + .3)},{pct(clear)}{{opacity:1}}{pct(clear + .3)},100%{{opacity:0}}}}",
        f"@keyframes hint{{0%,{pct(reveal)}{{opacity:1}}{pct(reveal + .01)},100%{{opacity:0}}}}",
        f"@keyframes answer{{0%,{pct(reveal)}{{opacity:0}}{pct(reveal + .01)},{pct(clear)}{{opacity:1}}{pct(clear + .3)},100%{{opacity:0}}}}",
    ]
    # The cursor jumps to each blank just before it fills, then leaves.
    stops = [f"0%,{pct(start - 0.01)}{{opacity:0;transform:translate({ox}px,{oy}px)}}"]
    for k, i in enumerate(order):
        r, c = divmod(i, 9)
        stops.append(f"{pct(start + k * step)}{{opacity:1;transform:translate({ox + c * cell}px,{oy + r * cell}px)}}")
    stops.append(f"{pct(done)},100%{{opacity:0}}")
    style.append(f"@keyframes cursor{{{''.join(stops)}}}")
    style.append(".cur{animation-name:cursor;animation-timing-function:steps(1)}")

    body = [f'<text x="{ox}" y="40" font-size="13" letter-spacing=".08em" fill="{ink}">WORDOKU</text>',
            f'<rect class="a" style="animation-name:glow" x="{ox}" y="{word_y}" width="{cell * 9}" height="{cell}" fill="{amber}" fill-opacity=".18"/>',
            f'<rect class="a cur" x="0" y="0" width="{cell}" height="{cell}" fill="{amber}" fill-opacity=".28"/>']
    letter = lambda i, color, weight, extra="": (
        f'<text {extra}x="{ox + i % 9 * cell + cell / 2}" y="{oy + i // 9 * cell + cell / 2 + 6}" text-anchor="middle" '
        f'font-size="17" font-weight="{weight}" fill="{color}">{p["word"][p["solution"][i]]}</text>')
    for i in range(81):
        if p["puzzle"][i] is not None:
            body.append(letter(i, ink, 650))
    for k, i in enumerate(order):
        t = start + k * step
        style.append(f"@keyframes f{k}{{0%,{pct(t)}{{opacity:0}}{pct(t + .01)},{pct(clear)}{{opacity:1}}{pct(clear + .3)},100%{{opacity:0}}}}")
        body.append(letter(i, gray, 400, f'class="a" style="animation-name:f{k}" '))
    # The word row redrawn in amber on top once it is complete.
    for c in range(9):
        body.append(letter(p["word_row"] * 9 + c, amber, 650, 'class="a" style="animation-name:answer" '))
    body.append(f'<rect x="{ox}" y="{oy}" width="{cell * 9}" height="{cell * 9}" fill="none" stroke="{ink}" stroke-width="2"/>')
    for k in range(1, 9):
        w, color = (1.6, ink) if k % 3 == 0 else (1, line)
        body.append(f'<line x1="{ox + k * cell}" y1="{oy}" x2="{ox + k * cell}" y2="{oy + 9 * cell}" stroke="{color}" stroke-width="{w}"/>')
        body.append(f'<line x1="{ox}" y1="{oy + k * cell}" x2="{ox + 9 * cell}" y2="{oy + k * cell}" stroke="{color}" stroke-width="{w}"/>')
    body.append(f'<text class="a" style="animation-name:hint" x="{ox}" y="392" font-size="12" fill="{gray}">Every puzzle hides a nine-letter word in one row.</text>')
    body.append(f'<text class="a" style="animation-name:answer" x="{ox}" y="392" font-size="12" fill="{gray}">Hidden word: '
                f'<tspan fill="{amber}" font-weight="650">{p["word"]}</tspan></text>')
    write(f"wordoku-{theme_name}.svg", svg(width, height, theme, "".join(style), "".join(body), f"A Wordoku solving itself to reveal {p['word']}"))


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
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    data = json.loads((HERE / "data.json").read_text())
    today = make_puzzle(day)
    for name, theme in THEMES.items():
        build_pixel_name(name, theme)
        build_wordoku(name, theme, today)
        build_commitgen(name, theme, data["commitgen"])
        build_log(name, theme, data["log"])


if __name__ == "__main__":
    main()
