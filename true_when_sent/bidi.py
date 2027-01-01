"""The Unicode Bidirectional Algorithm (UAX #9), written from the text of the standard.

A Hebrew or Persian line is stored in reading order, but the screen paints it from right to left, and
numbers inside it from left to right again. This file answers one question: which character stands where?

The rule names in the comments (P2, X5a, W4 ...) are the ones of https://www.unicode.org/reports/tr9/
tests/test_unicode_conformance.py runs all of Unicode's own test cases against this file.
"""

from __future__ import annotations

import json
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

MAX_DEPTH = 125  # BD2
MAX_BRACKETS = 63  # BD16
EMBEDDINGS = {"RLE", "LRE", "RLO", "LRO"}
ISOLATES = {"RLI", "LRI", "FSI"}
REMOVED = EMBEDDINGS | {"PDF", "BN"}  # X9
NEUTRAL = {"B", "S", "WS", "ON", "PDI"} | ISOLATES  # "NI" in the standard
RAISE = ({"R": 1, "AN": 2, "EN": 2}, {"L": 1, "AN": 1, "EN": 1})  # I1 for even levels, I2 for odd ones
SAME_BRACKET = {"\u2329": "\u3008", "\u232a": "\u3009"}  # canonically equivalent, see BD16

_TABLES = json.loads(Path(__file__).with_name("unicode_tables.json").read_text(encoding="ascii"))
_STARTS, _CLASSES = _TABLES["class_starts"], _TABLES["classes"]
OPENING: dict[str, str] = {chr(int(a, 16)): chr(int(b, 16)) for a, b in _TABLES["brackets"].items()}
CLOSING = {b: a for a, b in OPENING.items()}
MIRROR: dict[str, str] = {chr(int(a, 16)): chr(int(b, 16)) for a, b in _TABLES["mirror"].items()}


@lru_cache(maxsize=None)
def bidi_class(char: str) -> str:
    return _CLASSES[bisect_right(_STARTS, ord(char)) - 1]


@dataclass(frozen=True)
class Shown:
    """One line as the screen paints it."""

    text: str
    base: int  # 0: the line runs from left to right, 1: from right to left
    levels: list[int | None]  # None: the character is never painted (rule X9)
    order: list[int]  # order[0] is the index of the leftmost character

    def glyph(self, index: int) -> str:
        """The painted character. Brackets and < > are mirrored in right-to-left parts (rule L4)."""
        char = self.text[index]
        return MIRROR.get(char, char) if self.levels[index] % 2 else char

    def read(self, start: int = 0, end: int | None = None) -> str:
        """What stands on the screen, from left to right, for the characters start to end."""
        end = len(self.text) if end is None else end
        return "".join(self.glyph(i) for i in self.order if start <= i < end and not is_invisible(self.text[i]))


@lru_cache(maxsize=None)
def is_invisible(char: str) -> bool:
    return bidi_class(char) in REMOVED | ISOLATES | {"PDI"} or char in "\u200e\u200f\u061c"


def show(line: str, base: int | None = None) -> Shown:
    """Paint one line. base 0: left-to-right app, 1: right-to-left app, None: the first letter decides."""
    types = [bidi_class(c) for c in line]
    base = base_level(types) if base is None else base
    levels = resolve(types, base, line)
    return Shown(line, base, levels, visual_order(levels))


def base_level(types: list[str], start: int = 0, end: int | None = None) -> int:
    """P2 and P3: the first strong letter decides, but letters inside isolates do not count."""
    depth = 0
    for kind in types[start:end]:
        if kind in ISOLATES:
            depth += 1
        elif kind == "PDI":
            depth = max(0, depth - 1)
        elif depth == 0 and kind in ("L", "R", "AL"):
            return int(kind != "L")
    return 0


def resolve(types: list[str], base: int, line: str = "") -> list[int | None]:
    """The embedding level of every character. Even levels run to the right, odd levels to the left."""
    partner = _isolate_partners(types)
    explicit, current = _explicit(types, base, partner)
    levels = list(explicit)
    for sequence in _sequences(types, explicit, partner):
        kinds = _resolve_sequence(sequence, types, current, explicit, base, line)
        for i, kind in zip(sequence, kinds):
            levels[i] += RAISE[levels[i] % 2].get(kind, 0)  # I1 and I2
    _reset_white_space(types, levels, base)
    return levels


def visual_order(levels: list[int | None]) -> list[int]:
    """L2: turn round every run, from the highest level down to the lowest odd one."""
    order = [i for i, level in enumerate(levels) if level is not None]
    odd = [level for level in levels if level is not None and level % 2]
    if not odd:
        return order
    for level in range(max(l for l in levels if l is not None), min(odd) - 1, -1):
        i = 0
        while i < len(order):
            j = i
            while j < len(order) and levels[order[j]] >= level:
                j += 1
            order[i:j] = order[i:j][::-1]
            i = j + 1
    return order


def _isolate_partners(types: list[str]) -> dict[int, int]:
    """BD9: which PDI closes which isolate?"""
    partner, waiting = {}, []
    for i, kind in enumerate(types):
        if kind in ISOLATES:
            waiting.append(i)
        elif kind == "PDI" and waiting:
            partner[waiting.pop()] = i
    return partner


def _explicit(types: list[str], base: int, partner: dict[int, int]) -> tuple[list[int | None], list[str]]:
    """X1 to X8: follow the invisible control characters."""
    levels: list[int | None] = [None] * len(types)
    current = list(types)
    stack: list[tuple[int, str | None, bool]] = [(base, None, False)]  # level, override, opened by an isolate
    too_deep_isolates = too_deep_embeddings = open_isolates = 0

    def place(i: int) -> None:
        levels[i] = stack[-1][0]
        current[i] = stack[-1][1] or current[i]

    for i, kind in enumerate(types):
        level = stack[-1][0]
        if kind in EMBEDDINGS or kind in ISOLATES:
            rtl = kind[0] == "R" or (
                kind == "FSI" and base_level(types, i + 1, partner.get(i, len(types))) == 1
            )
            deeper = level + 1 + (level % 2 == int(rtl))  # the next odd or even level
            fits = deeper <= MAX_DEPTH and not too_deep_isolates and not too_deep_embeddings
        if kind in EMBEDDINGS:  # X2 to X5
            if fits:
                stack.append((deeper, {"RLO": "R", "LRO": "L"}.get(kind), False))
            elif not too_deep_isolates:
                too_deep_embeddings += 1
        elif kind in ISOLATES:  # X5a to X5c
            place(i)
            if fits:
                open_isolates += 1
                stack.append((deeper, None, True))
            else:
                too_deep_isolates += 1
        elif kind == "PDI":  # X6a
            if too_deep_isolates:
                too_deep_isolates -= 1
            elif open_isolates:
                too_deep_embeddings = 0
                while not stack.pop()[2]:
                    pass
                open_isolates -= 1
            place(i)
        elif kind == "PDF":  # X7
            if too_deep_isolates:
                pass
            elif too_deep_embeddings:
                too_deep_embeddings -= 1
            elif len(stack) > 1 and not stack[-1][2]:
                stack.pop()
        elif kind == "B":  # X8
            levels[i] = base
        elif kind != "BN":  # X6
            place(i)
    return levels, current


def _sequences(types: list[str], levels: list[int | None], partner: dict[int, int]) -> list[list[int]]:
    """X10 and BD13: runs of one level, joined across the isolates between them."""
    runs: list[list[int]] = []
    for i, level in enumerate(levels):
        if level is None:
            continue
        if runs and levels[runs[-1][-1]] == level:
            runs[-1].append(i)
        else:
            runs.append([i])
    starts = {run[0]: run for run in runs}
    closed = set(partner.values())
    result = []
    for run in runs:
        if run[0] in closed:
            continue  # it belongs to the sequence of its isolate
        sequence = list(run)
        while sequence[-1] in partner:
            sequence += starts[partner[sequence[-1]]]
        result.append(sequence)
    return result


def _resolve_sequence(
    seq: list[int], original: list[str], current: list[str], levels: list[int | None], base: int, line: str
) -> list[str]:
    """L, R, EN or AN for every character of one sequence."""
    level = levels[seq[0]]
    kinds = [current[i] for i in seq]
    before = next((levels[i] for i in range(seq[0] - 1, -1, -1) if levels[i] is not None), base)
    after = next((levels[i] for i in range(seq[-1] + 1, len(levels)) if levels[i] is not None), base)
    if original[seq[-1]] in ISOLATES:
        after = base  # an isolate that is never closed
    start, end = ("LR"[max(level, side) % 2] for side in (before, after))
    _weak(kinds, start)
    _brackets(seq, kinds, original, start, "LR"[level % 2], line)
    _neutral(kinds, start, end, "LR"[level % 2])
    return kinds


def _weak(kinds: list[str], start: str) -> None:
    """W1 to W7: signs, separators and numbers take over properties of their neighbours."""
    previous = start
    for i, kind in enumerate(kinds):  # W1
        if kind == "NSM":
            kinds[i] = previous  # behind an isolate the rule says ON, and an isolate counts as neutral later anyway
        previous = kinds[i]
    strong = start
    for i, kind in enumerate(kinds):  # W2
        if kind in ("L", "R", "AL"):
            strong = kind
        elif kind == "EN" and strong == "AL":
            kinds[i] = "AN"
    kinds[:] = ["R" if kind == "AL" else kind for kind in kinds]  # W3
    for i in range(1, len(kinds) - 1):  # W4
        left, right = kinds[i - 1], kinds[i + 1]
        if left == right and (kinds[i] == "CS" and left in ("EN", "AN") or kinds[i] == "ES" and left == "EN"):
            kinds[i] = left
    i = 0
    while i < len(kinds):  # W5
        j = i
        while j < len(kinds) and kinds[j] == "ET":
            j += 1
        if j > i and ((i and kinds[i - 1] == "EN") or (j < len(kinds) and kinds[j] == "EN")):
            kinds[i:j] = ["EN"] * (j - i)
        i = max(j, i + 1)
    strong = start
    for i, kind in enumerate(kinds):
        if kind in ("ES", "ET", "CS"):  # W6
            kinds[i] = "ON"
        elif kind in ("L", "R"):
            strong = kind
        elif kind == "EN" and strong == "L":  # W7
            kinds[i] = "L"


def _direction(kind: str) -> str | None:
    """For neutral characters, numbers count as right-to-left."""
    return {"L": "L", "R": "R", "EN": "R", "AN": "R"}.get(kind)


def _brackets(seq: list[int], kinds: list[str], original: list[str], start: str, embedding: str, line: str) -> None:
    """N0: both brackets of a pair get the same direction."""
    if not line:
        return
    waiting: list[tuple[str, int]] = []
    pairs = []
    for at, i in enumerate(seq):  # BD16
        char = SAME_BRACKET.get(line[i], line[i])
        if kinds[at] != "ON":
            continue
        if char in OPENING:
            if len(waiting) == MAX_BRACKETS:
                break
            waiting.append((SAME_BRACKET.get(OPENING[char], OPENING[char]), at))
        elif char in CLOSING:
            for k in range(len(waiting) - 1, -1, -1):
                if waiting[k][0] == char:
                    pairs.append((waiting[k][1], at))
                    del waiting[k:]
                    break
    for opened, closed in sorted(pairs):
        inside = {_direction(kind) for kind in kinds[opened + 1 : closed]} - {None}
        if embedding in inside:
            chosen = embedding
        elif inside:
            chosen = next((d for k in kinds[:opened][::-1] if (d := _direction(k))), start)
        else:
            continue
        for at in (opened, closed):
            kinds[at] = chosen
            at += 1
            while at < len(seq) and original[seq[at]] == "NSM":
                kinds[at] = chosen
                at += 1


def _neutral(kinds: list[str], start: str, end: str, embedding: str) -> None:
    """N1 and N2: spaces and symbols follow their neighbours if both agree, otherwise the line."""
    i = 0
    while i < len(kinds):
        j = i
        while j < len(kinds) and kinds[j] in NEUTRAL:
            j += 1
        if j > i:
            left = _direction(kinds[i - 1]) if i else start
            right = _direction(kinds[j]) if j < len(kinds) else end
            kinds[i:j] = [left if left == right else embedding] * (j - i)
        i = max(j, i + 1)


def _reset_white_space(types: list[str], levels: list[int | None], base: int) -> None:
    """L1: tabs, line ends and the white space before them follow the line."""
    trailing = True
    for i in range(len(types) - 1, -1, -1):
        kind = types[i]
        if kind in ("S", "B"):
            trailing = True
            levels[i] = base
        elif kind in ("WS", "PDI") or kind in ISOLATES:
            if trailing:
                levels[i] = base
        elif kind not in REMOVED:
            trailing = False
