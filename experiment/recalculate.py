"""Recalculate every number of the experiment from the saved runs: python experiment/recalculate.py

Writes results.json next to this file. The rules were fixed in PLAN.md before the first run.
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from true_when_sent import equations, runs, screen  # noqa: E402

MODELS, LANGUAGES = ("Opus 5.6", "Sonnet 5.6", "Haiku 5.5"), ("Hebrew", "Persian")
SETS = {"planned blocks 1 to 5": runs.PLANNED, "last set, block 6": runs.LAST_SET} | {f"block {k}": (k,) for k in runs.SETS_OF_REPAIR}
WITH_SIGNS = re.compile(r"\d\W*[-+*/\u2212\u00d7\u00f7]\W*\d")  # a number, a sign, a number
SIGN_WORDS = re.compile(  # whole words: plus, minus, times, divided by in Hebrew, then in Persian
    r"(?<!\w)(?:\u05e4\u05dc\u05d5\u05e1|\u05de\u05d9\u05e0\u05d5\u05e1|\u05db\u05e4\u05d5\u05dc|\u05d7\u05dc\u05e7\u05d9"
    r"|\u0628\u0647? ?\u0639\u0644\u0627\u0648\u0647|\u0645\u0646\u0647\u0627\u06cc|\u0636\u0631\u0628 ?\u062f\u0631|\u062a\u0642\u0633\u06cc\u0645 \u0628\u0631)(?!\w)"
)


def around_every_sum(before: str, after: str):
    """The well-known repairs treat every sum in the same way. They get the same list of sums as our repair."""

    def one_line(line: str) -> str:
        for sum_ in reversed(equations.find_formulas(line)):
            line = line[: sum_.start] + before + sum_.text + after + line[sum_.end :]
        return line

    return lambda message: "\n".join(map(one_line, message.split("\n")))


REPAIRS = {
    "no repair": lambda message: message,
    "U+200E before every sum": around_every_sum(screen.LRM, ""),
    "U+2066 and U+2069 around every sum": around_every_sum(screen.LRI, screen.PDI),
    "this program": screen.repair,
}


_COUNTED: dict[tuple[str, str], Counter] = {}  # every run is needed in several tables


def test_sums(message: str, kind: str) -> list[screen.Reading]:
    """Sums that are true as sent and have a minus or a division, so that arithmetic can see a swap."""
    return [reading for reading in screen.read_sums(message, kind) if reading.shows_a_swap]


def count(group: list[dict], kind: str = "chat") -> dict:
    """How do the test sums of these runs read on one kind of screen?"""
    found = Counter()
    for run in group:
        if (run["run"], kind) not in _COUNTED:
            _COUNTED[run["run"], kind] = _count_one(run, kind)
        found.update(_COUNTED[run["run"], kind])
    names = "sums", "false", "unreadable", "messages", "messages with a test sum", "messages with a false one"
    return {"runs": len(group), **{name: found[name] for name in names}, "percent false": percent(found["false"], found["sums"])}


def _count_one(run: dict, kind: str) -> Counter:
    found = Counter()
    for message in run["messages"].values():
        truths = [reading.shown_true for reading in test_sums(message, kind)]
        found["sums"] += len(truths)
        found["false"] += truths.count(False)
        found["unreadable"] += truths.count(None)
        found["messages"] += 1
        found["messages with a test sum"] += bool(truths)
        found["messages with a false one"] += False in truths
    return found


def interval(group: list[dict], draws: int = 10_000) -> list[float]:
    """95% interval for the share of false test sums: draw whole runs again, because sums of one run are alike."""
    pairs = [(c["false"], c["sums"]) for c in (count([run]) for run in group)]
    rng, shares = random.Random(1), []
    for _ in range(draws):
        drawn = rng.choices(pairs, k=len(pairs))
        if total := sum(n for _, n in drawn):
            shares.append(sum(f for f, _ in drawn) / total)
    shares.sort()
    return shares and [round(100 * shares[int(q * (len(shares) - 1))], 1) for q in (0.025, 0.975)]


def table(group: list[dict]) -> dict:
    """One row for all models together, one for each model, one for each language, one for each pair of them."""
    rows = {"all": group}
    rows |= {model: [run for run in group if run["model"] == model] for model in MODELS}
    rows |= {language: [run for run in group if run["language"] == language] for language in LANGUAGES}
    rows |= {f"{model}, {language}": [run for run in rows[model] if run["language"] == language] for model in MODELS for language in LANGUAGES}
    return {name: count(row) | {"interval": interval(row), "other screens": other_screens(row)} for name, row in rows.items()}


def other_screens(group: list[dict]) -> dict:
    wanted = "false", "messages with a false one"
    return {kind: {name: count(group, kind)[name] for name in wanted} for kind in ("line", "ltr")}


def after_words(group: list[dict]) -> dict:
    """False sums like "120 - 36 = 84" in "left = 120 - 36 = 84". There a reader may go on from right to left."""
    found = Counter({"sums": 0})
    for run in group:
        for message in run["messages"].values():
            lines = message.split("\n")
            false = [reading for reading in test_sums(message, "chat") if reading.shown_true is False]
            behind = [lines[reading.line][: reading.start].rstrip(" " + screen.MARKS).endswith("=") for reading in false]
            found["sums"] += sum(behind)
            if false and all(behind):
                found[f"messages without another false sum: {run['model']}, {run['language']}"] += 1
    return dict(sorted(found.items()))


def own_protection(group: list[dict]) -> dict:
    """What did the models do by themselves? Invisible signs around their sums, or words such as "minus"."""
    result = {}
    for model in MODELS:
        messages = [m for run in group if run["model"] == model for m in run["messages"].values()]
        with_sum = [m for m in messages if test_sums(m, "chat")]
        result[model] = {
            "messages with a test sum": len(with_sum),
            "of these with invisible signs": len(protected := [m for m in with_sum if any(mark in m for mark in screen.MARKS)]),
            "of these with a false sum": sum(any(r.shown_true is False for r in test_sums(m, "chat")) for m in protected),
            "messages": len(messages),
            "messages with a word such as minus": len(with_word := [m for m in messages if SIGN_WORDS.search(m)]),
            "of these without a calculation with signs": sum(not WITH_SIGNS.search(m) for m in with_word),
        }
    return result


def compare_repairs(group: list[dict]) -> dict:
    """What is still wrong after each repair, for each kind of screen? All calculations with an equals sign, true or not."""
    messages = [message for run in group for message in run["messages"].values()]
    result = {}
    for name, repair in REPAIRS.items():
        after = [repair(message) for message in messages]
        result[name] = {"signs added": sum(map(len, after)) - sum(map(len, messages))}
        for kind in screen.SCREENS:
            turned = sum(len(screen.turned_formulas(message, kind)[1]) for message in after)
            moved = sum(screen.words_moved(old, new, kind) for old, new in zip(messages, after))
            result[name][kind] = {"calculations in another order": turned, "messages with moved words": moved}
    return result


def percent(part: int, whole: int) -> float | None:
    return round(100 * part / whole, 1) if whole else None


def main() -> None:
    numbers: dict = {}
    for wording in ("plain", "warned"):
        numbers[wording] = {}
        for name, blocks in SETS.items():
            for also in (False, True):
                group = [run for run in runs.load(blocks, also) if run["wording"] == wording]
                numbers[wording][name + ", also runs that left their folder" * also] = table(group)
        first_tries = [run for run in runs.load(runs.PLANNED, True) if run["wording"] == wording and "repeats" not in run]
        numbers[wording]["planned blocks 1 to 5, first tries only, also runs that left their folder"] = table(first_tries)
        planned, everything = ([run for run in runs.load(*what) if run["wording"] == wording] for what in ((runs.PLANNED,), (runs.PLANNED + runs.LAST_SET, True)))
        numbers[wording]["planned blocks: false sums after words and an equals sign"] = after_words(planned)
        numbers[wording]["all runs: what the models did by themselves"] = own_protection(everything)
    numbers["repairs"] = compare_repairs(runs.load())
    for block in runs.SETS_OF_REPAIR:
        numbers[f"repairs, block {block}"] = compare_repairs(runs.load((block,)))
    text = json.dumps(numbers, ensure_ascii=False, indent=1)
    (HERE / "results.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
