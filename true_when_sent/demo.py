"""Build the demo page from the saved runs and open it in the browser."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from true_when_sent import bidi, equations, runs, screen

MODELS = ("Opus 5.6", "Sonnet 5.6", "Haiku 5.5")


def build(records: list[dict] | None = None) -> str:
    """The page with all messages, their sums on three screens, and the painted order that the program predicts."""
    records = runs.load() if records is None else records
    if not records:
        raise SystemExit(f"No saved runs in {runs.HOME}. Start the demo from a full copy of the repository.")
    print(f"painting {10 * len(records)} messages on three kinds of screens, this takes about 10 seconds ...", flush=True)
    records.sort(key=lambda run: (run["language"], run["block"], run["run"]))
    messages = [_message(run, number, text) for run in records for number, text in run["messages"].items()]
    data = {"models": MODELS, "first": min(range(len(messages)), key=lambda k: _opening(messages[k])), "messages": messages}
    page = Path(__file__).with_name("page.html").read_text(encoding="utf-8")
    return page.replace("/*DATA*/", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def _message(run: dict, number: str, text: str) -> dict:
    repaired = screen.repair(text)
    return {
        **{key: run[key] for key in ("run", "model", "language", "wording")},
        "number": number,
        "text": text,
        "sums": _sums(text),
        "repaired": repaired,
        "sums_repaired": _sums(repaired),
        "painted": {kind: [_visible_order(line) for line in screen.paint(text, kind)] for kind in screen.SCREENS},
    }


def _sums(text: str) -> list[dict]:
    """The place of every sum in the message, and whether it reads true on each kind of screen."""
    lines = text.split("\n")
    by_screen = {kind: screen.read_sums(text, kind) for kind in screen.SCREENS}
    bases = {kind: screen.directions(lines, kind) for kind in screen.SCREENS}
    return [
        {
            "line": r.line,
            "at": _length(lines[r.line][: r.start]),
            "size": _length(r.sent),
            "sent": "".join(char for char in r.sent if char not in equations.MARKS),
            "swap": r.shows_a_swap,
            "true": {kind: by_screen[kind][k].shown_true for kind in screen.SCREENS},
            "rtl": {kind: bases[kind][r.line] for kind in screen.SCREENS},
        }
        for k, r in enumerate(by_screen["chat"])
    ]


def _length(text: str) -> int:
    """JavaScript counts characters above U+FFFF twice."""
    return len(text.encode("utf-16-le")) // 2


def _visible_order(painted: bidi.Shown) -> str:
    """The painted line without spaces and without signs that have no width of their own."""
    chars = (painted.text[i] for i in painted.order)
    return "".join(c for c in chars if not c.isspace() and unicodedata.category(c)[0] != "M" and unicodedata.category(c) != "Cf")


def _opening(message: dict) -> tuple[bool, int]:
    """The page opens with a false subtraction in a line that is neither very short nor very long."""
    lines = message["text"].split("\n")
    shown = [s for s in message["sums"] if "-" in s["sent"] and s["true"]["chat"] is False]
    return not shown, min((abs(len(lines[s["line"]]) - 36) for s in shown), default=0)
