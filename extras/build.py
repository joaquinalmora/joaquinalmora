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
        "@media (prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}g[class^=s]{opacity:0!important}path[class^=t]{opacity:1!important}}"
        f'</style><rect width="{width}" height="{height}" rx="8" fill="{theme["page"]}"/>{body}</svg>'
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content)


# 1. Pixel name that denoises ---------------------------------------------------

def build_pixel_name(theme_name: str, theme: dict) -> None:
    """The name in the portfolio's MesloLGS bold glyphs. Every pixel starts as
    noise and settles at its own moment, left to right with jitter (as the
    portfolio's denoise.mjs does), holds, then breaks back into noise."""
    font = json.loads((HERE / "glyphs.json").read_text())
    adv, gh = font["advance"], font["height"]
    name = "Joaquin Almora"
    on = set()
    for i, char in enumerate(name):
        if char == " ":
            continue
        bits = font["glyphs"][char]
        for y in range(gh):
            for x in range(adv):
                if bits[y * adv + x] == "1":
                    on.add((i * adv + x, y))
    top = min(y for _, y in on); bottom = max(y for _, y in on)
    pad_x, pad_y, px = 16, 9, 3
    gw, gh2 = len(name) * adv + 2 * pad_x, bottom - top + 1 + 2 * pad_y
    on = {(x + pad_x, y - top + pad_y) for x, y in on}

    rng = random.Random(5)
    cycle, flicker, frames, batches = 10.0, 0.08, 3, 18
    pct = lambda t: f"{100 * t / cycle:.2f}%"
    # Which batch a pixel settles in: mostly its x position, partly chance.
    def batch(x: int) -> int:
        return min(batches - 1, int((rng.random() * 0.6 + x / gw * 0.4) * batches))

    text = [[] for _ in range(batches)]
    noise = [[[] for _ in range(frames)] for _ in range(batches)]
    accent = [[[] for _ in range(frames)] for _ in range(batches)]
    for y in range(gh2):
        for x in range(gw):
            k = batch(x)
            if (x, y) in on:
                text[k].append((x, y))
            for f in range(frames):
                if rng.random() < 0.3:
                    (accent if rng.random() < 0.1 else noise)[k][f].append((x, y))

    def path(cells: list) -> str:
        # Merge horizontal runs so each run is one rectangle.
        out, cells = [], sorted(cells, key=lambda c: (c[1], c[0]))
        i = 0
        while i < len(cells):
            x, y = cells[i]
            n = 1
            while i + n < len(cells) and cells[i + n] == (x + n, y):
                n += 1
            out.append(f"M{x * px} {y * px}h{n * px}v{px}h-{n * px}z")
            i += n
        return "".join(out)

    style = [f".n{{opacity:0;animation:flick {frames * flicker:.2f}s steps(1) infinite}}"
             f"@keyframes flick{{0%{{opacity:1}}{100 / frames:.2f}%,100%{{opacity:0}}}}"]
    body = []
    for k in range(batches):
        settle = 0.25 + 1.3 * k / batches
        unsettle = 8.4 + 1.0 * (batches - k) / batches
        style.append(
            f"@keyframes s{k}{{0%,{pct(settle)}{{opacity:1}}{pct(settle + .01)},{pct(unsettle)}{{opacity:0}}{pct(unsettle + .01)},100%{{opacity:1}}}}"
            f"@keyframes t{k}{{0%,{pct(settle)}{{opacity:0}}{pct(settle + .01)},{pct(unsettle)}{{opacity:1}}{pct(unsettle + .01)},100%{{opacity:0}}}}"
            f".s{k}{{animation:s{k} {cycle}s linear infinite}}.t{k}{{opacity:0;animation:t{k} {cycle}s linear infinite}}"
        )
        group = []
        for f in range(frames):
            delay = f"animation-delay:{-f * flicker:.2f}s"
            group.append(f'<path class="n" style="{delay}" fill="{theme["gray"]}" fill-opacity=".55" d="{path(noise[k][f])}"/>')
            group.append(f'<path class="n" style="{delay}" fill="{theme["amber"]}" d="{path(accent[k][f])}"/>')
        body.append(f'<g class="s{k}">{"".join(group)}</g>')
        body.append(f'<path class="t{k}" fill="{theme["ink"]}" d="{path(text[k])}"/>')
    W, H = gw * px, gh2 * px
    write(f"pixel-name-{theme_name}.svg", svg(W, H, theme, "".join(style), "".join(body), name))


# 2 and 6. Daily Wordoku --------------------------------------------------------

WORDS = ["CAMPFIRES", "NIGHTMARE", "WORKPLACE", "COMPANIES", "BLUEPRINT",
         "AUTHORIZE", "DOWNRIGHT", "LONGITUDE", "DUPLICATE"]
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


def board(p: dict, theme: dict, ox: int, oy: int, solved: bool) -> str:
    cell = 34
    out = [f'<rect x="{ox}" y="{oy}" width="{cell * 9}" height="{cell * 9}" fill="none" stroke="{theme["ink"]}" stroke-width="2"/>']
    for i in range(81):
        r, c = divmod(i, 9)
        x, y = ox + c * cell, oy + r * cell
        in_word = solved and r == p["word_row"]
        if in_word:
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{theme["amber"]}" fill-opacity=".16"/>')
        given = p["puzzle"][i] is not None
        if given or solved:
            letter = p["word"][p["solution"][i]]
            color = theme["amber"] if in_word else theme["ink"] if given else theme["gray"]
            weight = 650 if given or in_word else 400
            out.append(f'<text x="{x + cell / 2}" y="{y + cell / 2 + 6}" text-anchor="middle" font-size="17" '
                       f'font-weight="{weight}" fill="{color}">{letter}</text>')
    for k in range(1, 9):
        w, color = (1.6, theme["ink"]) if k % 3 == 0 else (1, theme["line"])
        out.append(f'<line x1="{ox + k * cell}" y1="{oy}" x2="{ox + k * cell}" y2="{oy + 9 * cell}" stroke="{color}" stroke-width="{w}"/>')
        out.append(f'<line x1="{ox}" y1="{oy + k * cell}" x2="{ox + 9 * cell}" y2="{oy + k * cell}" stroke="{color}" stroke-width="{w}"/>')
    return "".join(out)


def build_wordoku(theme_name: str, theme: dict, today: dict, yesterday: dict) -> None:
    width, height = 760, 410
    left, right = 46, 408
    label = 'font-size="13" letter-spacing=".08em"'
    body = (
        f'<text x="{left}" y="40" {label} fill="{theme["ink"]}">TODAY · {today["date"]}</text>'
        f'<text x="{right}" y="40" {label} fill="{theme["ink"]}">YESTERDAY, SOLVED</text>'
        + board(today, theme, left, 56, solved=False)
        + board(yesterday, theme, right, 56, solved=True)
        + f'<text x="{left}" y="392" font-size="12" fill="{theme["gray"]}">Every puzzle hides a nine-letter word in one row.</text>'
        + f'<text x="{right}" y="392" font-size="12" fill="{theme["gray"]}">Hidden word: <tspan fill="{theme["amber"]}" font-weight="650">{yesterday["word"]}</tspan></text>'
    )
    write(f"wordoku-{theme_name}.svg", svg(width, height, theme, "", body, f"Today's Wordoku, and yesterday's solved: {yesterday['word']}"))


def playable_table(p: dict, repo: str = "joaquinalmora/joaquinalmora") -> str:
    from urllib.parse import quote
    rows = ["<table>", "<tr><th></th>" + "".join(f"<th>{c}</th>" for c in range(1, 10)) + "</tr>"]
    for r in range(9):
        cells = [f"<th>{'ABCDEFGHI'[r]}</th>"]
        for c in range(9):
            v = p["puzzle"][r * 9 + c]
            if v is not None:
                cells.append(f"<td><b>{p['word'][v]}</b></td>")
            else:
                ref = f"{'ABCDEFGHI'[r]}{c + 1}"
                title = quote(f"wordoku: {ref}=")
                body = quote(f"Add one letter after the = in the title, then submit. Letters in play: {' '.join(sorted(p['word']))}")
                cells.append(f'<td><a href="https://github.com/{repo}/issues/new?title={title}&body={body}" title="Play {ref}">·</a></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    rows.append("</table>")
    return "\n".join(rows)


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
    body.append(f'<text x="22" y="46" font-size="13" fill="{theme["ink"]}"><tspan fill="{theme["gray"]}">$</tspan> kubectl logs -f joaquin --since=1y</text>')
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
    write(f"log-{theme_name}.svg", svg(width, height, theme, style, "".join(body), "Recent public activity as a log stream"))


def main() -> None:
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    data = json.loads((HERE / "data.json").read_text())
    today, yesterday = make_puzzle(day), make_puzzle(day - dt.timedelta(days=1))
    for name, theme in THEMES.items():
        build_pixel_name(name, theme)
        build_wordoku(name, theme, today, yesterday)
        build_commitgen(name, theme, data["commitgen"])
        build_log(name, theme, data["log"])
    (OUT / "playable.html").write_text(playable_table(today))
    (OUT / "puzzles.json").write_text(json.dumps({"today": today, "yesterday": yesterday}))


if __name__ == "__main__":
    main()
