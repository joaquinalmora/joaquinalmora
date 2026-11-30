"""Build the profile README extras: animated name, daily Wordoku, commit card,
activity log and dithered banner, each in a light and a dark variant.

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

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
OUT = HERE / "assets"
FONT_WOFF2 = Path.home() / "code/ubc/portfolio/node_modules/@fontsource-variable/geist-mono/files/geist-mono-latin-wght-normal.woff2"
BANNER_FONT = "/System/Library/Fonts/SFNSMono.ttf"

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
        "@media (prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}.noise{opacity:0!important}}"
        f'</style><rect width="{width}" height="{height}" rx="8" fill="{theme["page"]}"/>{body}</svg>'
    )


def write(name: str, content: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content)


# 1. Name that denoises ------------------------------------------------------

NOISE_GLYPHS = "01{}[]<>/\\=+*#%&$@?;:~^|abcdefghijklmnopqrstuvwxyz"


def build_denoise(theme_name: str, theme: dict) -> None:
    rng = random.Random(7)
    name = "Joaquin Almora"
    size, width, height = 60, 840, 150
    step = 0.07
    x0 = width / 2 - len(name) * size * ADVANCE / 2
    style = (
        ".noise{opacity:0;animation:flash %.2fs steps(1)}" % step
        + "@keyframes flash{0%,100%{opacity:1}}"
        + ".final{opacity:0;animation:settle .25s ease-out forwards}"
        + "@keyframes settle{from{opacity:0}to{opacity:1}}"
    )
    parts = []
    for i, char in enumerate(name):
        if char == " ":
            continue
        x = x0 + (i + 0.5) * size * ADVANCE
        # Settling runs roughly left to right, with jitter, like a sampler
        # committing tokens out of order.
        settle = 0.5 + i * 0.12 + rng.uniform(0, 1.4)
        for k in range(int(settle / step)):
            glyph = html.escape(rng.choice(NOISE_GLYPHS))
            color = theme["amber"] if rng.random() < 0.08 else theme["gray"]
            fade = 0.35 + 0.65 * k * step / settle
            parts.append(
                f'<text class="noise" x="{x:.1f}" y="92" text-anchor="middle" font-size="{size}" '
                f'fill="{color}" fill-opacity="{fade:.2f}" style="animation-delay:{k * step:.2f}s">{glyph}</text>'
            )
        parts.append(
            f'<text class="final" x="{x:.1f}" y="92" text-anchor="middle" font-size="{size}" font-weight="600" '
            f'fill="{theme["ink"]}" style="animation-delay:{settle:.2f}s">{char}</text>'
        )
    write(f"denoise-{theme_name}.svg", svg(width, height, theme, style, "".join(parts), name))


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
    width, height = 760, 150
    style = ".l{opacity:0;animation:in .3s ease-out forwards}@keyframes in{to{opacity:1}}"
    lines = [
        (f'<tspan fill="{theme["gray"]}">$</tspan> git log -1 --format=%s', theme["ink"], 0.2),
        (html.escape(data["wrote"]), theme["ink"], 0.7),
        (f'<tspan fill="{theme["gray"]}">$</tspan> commitgen suggest', theme["ink"], 1.4),
        (html.escape(data["suggested"]), theme["green"], 2.1),
    ]
    body = [f'<text x="28" y="{34 + i * 26}" font-size="15" fill="{color}" class="l" style="animation-delay:{d}s">{t}</text>'
            for i, (t, color, d) in enumerate(lines)]
    body.append(f'<text x="{width - 28}" y="{height - 18}" text-anchor="end" font-size="11" fill="{theme["gray"]}">'
                f'{data["repo"]} · {data["sha"]}</text>')
    write(f"commitgen-{theme_name}.svg", svg(width, height, theme, style, "".join(body),
                                             f"I wrote '{data['wrote']}'. CommitGen suggested '{data['suggested']}'."))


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


# 7. Dithered banner ------------------------------------------------------------

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def smooth_noise(w: int, h: int, scale: int, rng: random.Random) -> list[list[float]]:
    gw, gh = w // scale + 2, h // scale + 2
    grid = [[rng.random() for _ in range(gw)] for _ in range(gh)]
    out = []
    for y in range(h):
        gy, fy = divmod(y / scale, 1)
        gy = int(gy); fy = fy * fy * (3 - 2 * fy)
        row = []
        for x in range(w):
            gx, fx = divmod(x / scale, 1)
            gx = int(gx); fx = fx * fx * (3 - 2 * fx)
            a = grid[gy][gx] + (grid[gy][gx + 1] - grid[gy][gx]) * fx
            b = grid[gy + 1][gx] + (grid[gy + 1][gx + 1] - grid[gy + 1][gx]) * fx
            row.append(a + (b - a) * fy)
        out.append(row)
    return out


def hex_rgb(color: str) -> tuple[int, int, int]:
    n = int(color[1:], 16)
    return (n >> 16) & 255, (n >> 8) & 255, n & 255


def build_banner(theme_name: str, theme: dict) -> None:
    w, h, px = 300, 60, 4
    rng = random.Random(11)
    shade = smooth_noise(w, h, 14, rng)
    light = smooth_noise(w, h, 22, rng)
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).text((w // 2, h // 2), "joaquin almora", font=ImageFont.truetype(BANNER_FONT, 26), anchor="mm", fill=255)
    text = list(mask.get_flattened_data())
    img = Image.new("RGB", (w, h), hex_rgb(theme["page"]))
    ink, accent = hex_rgb(theme["ink"]), hex_rgb(theme["amber"])
    for y in range(h):
        for x in range(w):
            t = (BAYER[y % 4][x % 4] + 0.5) / 16
            if text[y * w + x] > 110:
                img.putpixel((x, y), ink)
            elif max(0.0, light[y][x] - 0.68) * 1.3 > t:
                img.putpixel((x, y), accent)
            elif max(0.0, shade[y][x] - 0.5) * 0.5 > t:
                img.putpixel((x, y), ink)
    img.resize((w * px, h * px), Image.Resampling.NEAREST).save(OUT / f"banner-{theme_name}.png", optimize=True)


def main() -> None:
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    data = json.loads((HERE / "data.json").read_text())
    today, yesterday = make_puzzle(day), make_puzzle(day - dt.timedelta(days=1))
    for name, theme in THEMES.items():
        build_denoise(name, theme)
        build_wordoku(name, theme, today, yesterday)
        build_commitgen(name, theme, data["commitgen"])
        build_log(name, theme, data["log"])
        build_banner(name, theme)
    (OUT / "playable.html").write_text(playable_table(today))
    (OUT / "puzzles.json").write_text(json.dumps({"today": today, "yesterday": yesterday}))


if __name__ == "__main__":
    main()
