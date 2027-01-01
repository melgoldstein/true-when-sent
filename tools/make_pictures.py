"""Draw the two pictures of the README from the saved runs: python tools/make_pictures.py

docs/swap.svg  one real line: the signs move from the order in which they were sent to the places where they are painted
docs/wall.svg  one square for each message of each run that counts
"""

from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HOME), str(HOME / "experiment")]

import recalculate  # noqa: E402
from true_when_sent import runs, screen  # noqa: E402

RUN, MESSAGE, ENGLISH = "r11", "7", "Step 5: left over: 600 - 200 = 400 films."
SIZE, STEP = 30, 18.0  # letters and the width of one letter
MONO = "font-family=\"ui-monospace, Consolas, Menlo, 'DejaVu Sans Mono', monospace\""
SANS = "font-family=\"system-ui, 'Segoe UI', Roboto, sans-serif\""
STYLE = """<style>
.move { animation: move 9s infinite; } .thread { stroke-dasharray: 1; animation: draw 9s infinite; } .late { animation: late 9s infinite; }
@keyframes move { 0%, 16% { transform: translate(var(--x), var(--y)); } 34%, 96% { transform: none; } 100% { transform: translate(var(--x), var(--y)); } }
@keyframes draw { 0%, 14% { stroke-dashoffset: 1; } 34%, 96% { stroke-dashoffset: 0; } 100% { stroke-dashoffset: 1; } }
@keyframes late { 0%, 34% { opacity: 0; } 40%, 96% { opacity: 1; } 100% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .move, .thread, .late { animation: none; stroke-dashoffset: 0; } }
</style>"""


def text(x: float, y: float, content: str, extra: str = "", size: int = SIZE, font: str = MONO) -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" {font} {extra}>{escape(content)}</text>'


def swap() -> str:
    message = next(run for run in runs.load() if run["run"] == RUN)["messages"][MESSAGE]
    lines = message.split("\n")
    reading = next(r for r in screen.read_sums(message, "chat") if r.shows_a_swap and r.shown_true is False)
    painted = screen.paint(message, "chat")[reading.line]
    line, width = lines[reading.line], 940
    left = (width - STEP * len(line)) / 2
    place = {index: left + STEP * (k + 0.5) for k, index in enumerate(painted.order)}  # painted middle of every sign
    back, front = [], []
    for token in re.finditer(r"\d+|[^\W\d_]+|[^\s\w]", line):
        inside = reading.start <= token.start() < reading.end
        x1 = left + STEP * (token.start() + token.end()) / 2
        x2 = sum(place[i] for i in range(token.start(), token.end())) / len(token[0])
        middle = 'text-anchor="middle"'
        back.append(text(x1, 92, token[0], f'{middle} fill="{"#1f8a5b" if inside else "#8a8475"}"'))
        if inside:
            back.append(f'<path class="thread" pathLength="1" d="M{x1:.1f} 104 C{x1:.1f} 160 {x2:.1f} 140 {x2:.1f} 196" fill="none" stroke="#d1372c" stroke-width="2.5"/>')  # fmt: skip
        style = f'class="move" style="--x:{x1 - x2:.1f}px;--y:-138px" {middle} fill="{"#d1372c" if inside else "#20242c"}"'
        front.append(text(x2, 230, painted.glyph(token.start()) if len(token[0]) == 1 else token[0], style))
    label = 'fill="#6b7280"'
    shown = f"{reading.shown}   false"
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 330" role="img" aria-label="Sent: {escape(reading.sent)}. On the screen: {escape(reading.shown)}.">',
        STYLE,
        f'<rect width="{width}" height="330" rx="16" fill="#fffdf8" stroke="#ddd6c8"/>',
        text(30, 40, "What the AI sent, in the order in which your log sees it", label, 16, SANS),
        text(width - 30, 40, f"{reading.sent}   true", 'text-anchor="end" fill="#1f8a5b" font-weight="700"', 20),
        f'<rect x="{left - 18:.1f}" y="196" width="{STEP * len(line) + 36:.1f}" height="50" rx="12" fill="#dff3e6"/>',
        *back, *front,
        text(30, 284, "What the reader's screen shows", label, 16, SANS),
        text(width - 30, 284, shown, 'class="late" text-anchor="end" fill="#d1372c" font-weight="700"', 20),
        text(30, 310, f"In English: {ENGLISH}  Claude Haiku 5.5, run {RUN}, message {MESSAGE}.", label, 14, SANS),
        "</svg>",
    ]) + "\n"  # fmt: skip


def wall() -> str:
    cell, gap, models = 17, 3, recalculate.MODELS
    colours = {"false": "#d1372c", "unreadable": "#e39b2d", "true": "#7cc4a0", "none": "#d9d3c5"}
    parts, y = [], 40
    for column, model in enumerate(models):
        parts.append(text(300 + column * 250, 24, model, 'text-anchor="middle" font-weight="700" fill="#20242c"', 17, SANS))
    for wording, label in (("plain", "plain task"), ("warned", "one sentence of warning")):
        rows = 0
        for column, model in enumerate(models):
            chosen = [run for run in runs.load() if (run["model"], run["wording"]) == (model, wording)]
            bad = 0
            for row, run in enumerate(chosen):
                for k, message in enumerate(run["messages"].values()):
                    truths = [reading.shown_true for reading in recalculate.test_sums(message, "chat")]
                    kind = "false" if False in truths else "unreadable" if None in truths else "true" if truths else "none"
                    bad += kind == "false"
                    x = 300 + column * 250 + (k - 5) * (cell + gap)
                    parts.append(f'<rect x="{x}" y="{y + row * (cell + gap)}" width="{cell}" height="{cell}" rx="3" fill="{colours[kind]}"/>')
            rows = max(rows, len(chosen))
            under = f"{bad} of {10 * len(chosen)} show a false sum"
            parts.append(text(300 + column * 250, y + 20 + len(chosen) * (cell + gap), under, 'text-anchor="middle" fill="#6b7280"', 14, SANS))
        parts.append(text(24, y + 20, label.split(" of ")[0], 'fill="#20242c" font-weight="700"', 15, SANS))
        if " of " in label:
            parts.append(text(24, y + 40, "of " + label.split(" of ")[1], 'fill="#20242c" font-weight="700"', 15, SANS))
        y += rows * (cell + gap) + 48
    for k, (kind, label) in enumerate((("false", "a true sum reads false"), ("true", "all sums read true"), ("unreadable", "a sum cannot be read"), ("none", "no sum with minus or division"))):
        x = 24 + (0, 190, 350, 520)[k]
        parts += [f'<rect x="{x}" y="{y - 8}" width="{cell}" height="{cell}" rx="3" fill="{colours[kind]}"/>', text(x + 24, y + 6, label, 'fill="#6b7280"', 14, SANS)]
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 {y + 26}" role="img" aria-label="One square for each message">'
    return "\n".join([head, f'<rect width="940" height="{y + 26}" rx="16" fill="#fffdf8" stroke="#ddd6c8"/>', *parts, "</svg>"]) + "\n"


if __name__ == "__main__":
    (HOME / "docs").mkdir(exist_ok=True)
    for name, picture in (("swap", swap()), ("wall", wall())):
        (HOME / "docs" / f"{name}.svg").write_text(picture, encoding="utf-8", newline="\n")
        print(f"docs/{name}.svg", len(picture) // 1000, "kB")
