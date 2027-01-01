"""Find sums such as 16 - 3 = 13 in a line and check them with exact arithmetic.

Arithmetic is the judge of this project: a sum that is true in the stored text and false in the painted text
was turned round by the screen. Nobody has to decide that by eye.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import groupby

MINUS = "-\u2212\u2013\u2010\u2011\ufe63\uff0d"  # hyphen, minus sign, en dash and their relatives
TIMES = "\u00d7*\u00b7\u22c5\u2219\u2715xX"
DIVIDE = "\u00f7/:\u2215"
PERCENT = "%\u066a"
UNITS = "$\u20ac\u00a3\u20aa\ufdfc\u00b0"  # dollar, euro, pound, shekel, rial, degree
THOUSANDS = ",\u066c\u060c"  # 12,000 is also written with the Persian comma
RELATIONS = "=\u2248\u2245\u2243~\u223c\u2260\u2264\u2265<>"  # equal, four times about equal, not equal, at most, at least, less, more
JOINS = "+" + MINUS + TIMES[:-2] + DIVIDE
NOT_CALCULATED = "^\u00b2\u00b3\u221a\u00bc-\u00be\u2150-\u215e"  # powers, the root sign, 1/2 as one letter
SPACES = " \t\u00a0\u1680\u2000-\u200b\u202f\u205f\u2060\u3000\ufeff"  # thin and wide ones, and three without any width
_SIMPLER = str.maketrans("[]{}", "()()")
_POWER = re.compile(rf"[\{NOT_CALCULATED}]")
_LABELS = {str(number) for number in range(1, 21)}  # of steps and lists
MARKS = "\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"  # invisible

_TOKEN = re.compile(
    rf"(?P<number>\d+(?:[{THOUSANDS}]\d{{3}})*(?:[.\u066b](?:\d*\(\d+\)|\d+))?)"  # 3.(3) is 3.333 and so on
    rf"|(?P<stop>(?<! ):(?= )|={{2,}}|[{re.escape(MINUS)}]{{3,}})"  # "2: 30 - 2 = 28" has a colon, no division; ---- is a line
    rf"|(?P<skip>[{SPACES}{UNITS}{MARKS}]|(?<!\d)\*\*|\*\*(?![\d(]))"  # ** makes letters bold in Markdown
    rf"|(?P<sign>[=(){PERCENT}{re.escape(JOINS)}]|(?<![A-Za-z])[xX](?![A-Za-z]))"
    rf"|(?P<other>(?<![A-Za-z])[A-Za-z](?![A-Za-z])|[{RELATIONS[1:-2]}{NOT_CALCULATED}]"  # 4x + 8 = 40 is a formula, not a sum
    r"|(?<=[\s\d])[<>](?=[\s\d])"  # the signs of <b> are no part of it
    r"|(?<==)[?\u061f]|(?<== )[?\u061f]|[?\u061f](?= ?=))"  # 16 - 3 = ?
)


@dataclass(frozen=True)
class Equation:
    start: int  # position of the first character in the line
    end: int
    text: str

    @property
    def shows_a_swap(self) -> bool:
        """8 = 3 + 5 is as true as 5 + 3 = 8. Only a minus or a division turns false when it is turned round."""
        return any(char in MINUS + DIVIDE for char in self.text)


@lru_cache(maxsize=65536)
def find(line: str) -> tuple[Equation, ...]:
    """Every sum in the line that is exactly true as it was sent."""
    if "=" not in line:
        return ()
    return tuple(sum_ for run in _runs(line) for sum_ in _sums(line, run))


@lru_cache(maxsize=65536)
def find_formulas(line: str) -> tuple[Equation, ...]:
    """What a repair has to keep in order: every calculation with an equals sign, true or not, also with letters.

    Where a run of numbers and signs holds only true sums, each of them is one formula. In all other cases the whole
    run is one. Only a calculation that began with words belongs to its sentence and stays as it is.
    """
    found = []
    for run in _runs(line, wide=True):
        for piece in _cut_at_lonely_brackets(run):
            piece = _without_edges(line, piece)
            if _calculates(piece):
                sums = [] if any(_is_letter(piece, k) for k in range(len(piece))) else _sums(line, piece)
                signs = [token.start() for token in piece if token.group() in RELATIONS]
                complete = all(any(sum_.start <= sign < sum_.end for sum_ in sums) for sign in signs)
                found += sums if complete or _began_with_words(line, piece) else [_equation(line, piece)]
    return tuple(_with_neighbours(line, formula) for formula in found)


def _is_letter(run: list[re.Match], k: int) -> bool:
    """The x in 4x + 8 = 40 is a letter, the x in 4 x 8 = 32 is a sign."""
    if run[k].group() in "xX":
        return not (0 < k < len(run) - 1 and run[k - 1].lastgroup == "number" and run[k + 1].lastgroup == "number")
    return run[k].lastgroup == "other" and run[k].group() not in RELATIONS


def _without_edges(line: str, piece: list[re.Match]) -> list[re.Match]:
    """In "price = 3 x 15 = 45" the first sign belongs to the words. An x at the edge is a letter, not a sign."""
    loose = RELATIONS + JOINS
    while piece and piece[0].group() in loose and not _is_negative_sign(line, piece):
        piece = piece[1:]
    while piece and piece[-1].group() in loose:
        piece = piece[:-1]
    return piece


def _calculates(piece: list[re.Match]) -> bool:
    """16 - 3 = 13 and 2(4) = 8 do. 22 = 176 does not, and the minus in 8 = -6 joins nothing."""
    inside = [(a, b.group()) for a, b in zip(piece, piece[1:-1]) if a.group() not in RELATIONS + "("]
    joined = any(sign in "^xX" + JOINS or (sign == "(" and before.lastgroup == "number") for before, sign in inside)
    return any(sign in RELATIONS for _, sign in inside) and (joined or any(token.group() == "\u221a" for token in piece))


def _began_with_words(line: str, piece: list[re.Match]) -> bool:
    """In "8 times 22 + 4 = 180" the piece 22 + 4 = 180 is wrong, but it is true with a sign in place of the word."""
    before = re.search(rf"(\d[\d.\u066b{THOUSANDS}]*[{PERCENT}]?)(\D*)$", line[: piece[0].start()])
    if not before or not any(char.isalpha() for char in before[2]):
        return False
    rest = line[piece[0].start() : piece[-1].end()]
    return any(is_true(f"{before[1]} {sign} {rest}") for sign in "+-*/")


def _with_neighbours(line: str, formula: Equation) -> Equation:
    """3 x 2 = 6$: the screen glues the $ to the 6, so it belongs to the formula. In 6 $ - 2 $ = 4 $ so does the last one.

    In $5 - $3 = $2 $9 the last $ belongs to the 9. The same is true for a percent sign, for the dots of 3.33... and for the second ** of a result in bold letters.
    """
    space = "[ \u00a0\u202f]?" if re.search(rf"[ \u00a0\u202f][{UNITS}]", formula.text) else ""
    bold = r"(?:\*\*)?" if formula.text.count("**") % 2 else ""
    start = re.search(rf"(?:(?<![\w)])\+)?[{UNITS}{PERCENT}]?$", line[: formula.start]).start()
    end = formula.end + re.match(rf"(?:{space}[{UNITS}{PERCENT}](?!\d))?(?:\.{{3}}|\u2026)?{bold}", line[formula.end :]).end()
    return Equation(start, end, line[start:end])


_NOT_READABLE = (ValueError, ZeroDivisionError, IndexError, RecursionError)  # what _value() can raise


def is_true(text: str) -> bool | None:
    """True or false for something like 16 - 3 = 13, None if it cannot be read as a sum."""
    tokens = _tokens(text)
    return None if None in tokens else _judge(tokens)


def _judge(tokens: list[re.Match]) -> bool | None:
    sides = [[token.group() for token in side] for side in _split(tokens)]
    if len(sides) < 2 or max(sum(token[0].isdigit() for token in side) for side in sides) < 2:
        return None  # 3 = 3 is no calculation
    try:
        values = [_value(side) for side in sides]
    except _NOT_READABLE:
        return None
    return all(value == values[0] for value in values)


def _tokens(line: str, wide: bool = False) -> list[re.Match | None]:
    """The numbers and signs of the line. None stands where a word or another sign cuts them apart.

    wide: single letters such as the x in 4x + 8 = 40 and signs such as "about equal" do not cut. A power never cuts,
    because then 2^3 - 1 = 2 would leave the true sum 3 - 1 = 2.
    """
    tokens, at, line = [], 0, _ascii_digits(line)
    while at < len(line):
        token = _TOKEN.match(line, at)
        if not token or token.lastgroup == "stop" or (token.lastgroup == "other" and not wide and not _POWER.match(token.group())):
            tokens.append(None)
        elif token.lastgroup != "skip":
            tokens.append(token)
        at = token.end() if token else at + 1
    return tokens


def _runs(line: str, wide: bool = False) -> list[list[re.Match]]:
    """Numbers and signs that stand together around an equals sign."""
    if not any(sign in line for sign in RELATIONS):
        return []
    runs = [list(run) for is_cut, run in groupby(_tokens(line, wide), key=lambda token: token is None) if not is_cut]
    needed = "number", "relation"
    return [run for run in runs if {"relation" if t.group() in RELATIONS else t.lastgroup for t in run}.issuperset(needed)]


def _sums(line: str, run: list[re.Match]) -> list[Equation]:
    """All true sums of a run."""
    found = []
    for piece in _cut_where_parts_only_touch(run):
        sums = _true_parts(line, _split(piece)) or _joined_sums(line, piece)
        for k, token in enumerate(piece[:-4]):  # "Step 1 - 600 - 200 = 400" or "Task 7 : 600 - 200 = 400"
            words = line[: piece[0].start()].rstrip()
            is_label = k == 1 and token.group() in MINUS and piece[0].group() in _LABELS and words[-1:].isalpha()
            if not sums and (is_label or token.group() == ":"):
                sums = _true_parts(line, _split(piece[k + 1 :]))
        found += sums
    return found


def _joined_sums(line: str, piece: list[re.Match]) -> list[Equation]:
    """8 - 3 = 5 - 5 x 2 = 10 can be two sums with a dash between them, if both are true."""
    signs = [k for k, token in enumerate(piece) if token.group() in RELATIONS]
    for k in range(signs[0] + 2, signs[-1]) if len(signs) > 1 else ():
        if piece[k].group() in JOINS and (first := _true_parts(line, _split(piece[:k]))):
            rest = _true_parts(line, _split(piece[k + 1 :])) or _joined_sums(line, piece[k + 1 :])
            if rest and first[-1].end == piece[k - 1].end():
                return first + rest
    return []


def _cut_where_parts_only_touch(run: list[re.Match]) -> list[list[re.Match]]:
    """16 - 3 = 13 (13 apples) and 1) 16 - 3 = 13 hold one sum and one number that only stands beside it.

    So do two sums with nothing but a space between them.
    """
    pieces: list[list[re.Match]] = []
    for part in _cut_at_lonely_brackets(run):
        pieces.append([])
        for token in part:
            before = pieces[-1][-1] if pieces[-1] else None
            if before and (
                (before.group() in RELATIONS and token.group() in RELATIONS)
                or (token.group() == "(" and (before.lastgroup == "number" or before.group() == ")"))
                or (token.lastgroup == "number" and (before.lastgroup == "number" or before.group() == ")"))
            ):
                pieces.append([])
            pieces[-1].append(token)
    return [piece for piece in pieces if len(piece) > 2]


def _true_parts(line: str, sides: list[list[re.Match]]) -> list[Equation]:
    """In a chain a = b = c, take the longest part that is true, then look at what is left on both sides of it."""
    for length in range(len(sides), 1, -1):
        for first in range(len(sides) - length + 1):
            rest = first + length
            for part in _without_loose_signs([token for side in sides[first:rest] for token in side]):
                if _judge(part):
                    return _true_parts(line, sides[:first]) + [_equation(line, part)] + _true_parts(line, sides[rest:])
    return []


def _without_loose_signs(tokens: list[re.Match]) -> list[list[re.Match]]:
    """A list dash may stand before the sum, or a sign after it, at most five of them. The longest version comes first."""

    def loose(edge: list[re.Match]) -> int:
        return next((k for k, token in enumerate(edge[:5]) if token.lastgroup == "number"), min(len(edge) - 1, 5))

    lefts, rights = range(loose(tokens) + 1), range(loose(tokens[::-1]) + 1)
    parts = [tokens[left : len(tokens) - right] for left in lefts for right in rights]
    return sorted((part for part in parts if part), key=len, reverse=True)


def _is_negative_sign(line: str, run: list[re.Match]) -> bool:
    """-3 + 5 = 2 starts with a negative number, but the dash of a list or of a Hebrew prefix is no part of a sum."""
    start, end = run[0].span()
    return run[0].group() in MINUS and line[end : end + 1].isdecimal() and not line[max(0, start - 1) : start].isalpha()


def _cut_at_lonely_brackets(run: list[re.Match]) -> list[list[re.Match]]:
    """In "(or: 84 / 4 = 21)" the last bracket belongs to the sentence, its partner stands before a word."""
    lonely: list[int] = []
    for k, token in enumerate(run):
        if token.group() == ")" and lonely and run[lonely[-1]].group() == "(":
            lonely.pop()
        elif token.group() in "()":
            lonely.append(k)
    edges = [-1, *lonely, len(run)]
    return [run[a + 1 : b] for a, b in zip(edges, edges[1:])]


def _equation(line: str, tokens: list[re.Match]) -> Equation:
    start, end = tokens[0].start(), tokens[-1].end()
    return Equation(start, end, line[start:end])


def _ascii_digits(text: str) -> str:
    """Persian and Arabic digits become 0 to 9, all brackets become round, >= becomes one sign. The length stays the same."""
    text = text.translate(_SIMPLER).replace(">=", "\u2265 ").replace("<=", "\u2264 ")
    return "".join(str(unicodedata.digit(char)) if char.isdecimal() else char for char in text)


def _split(tokens: list[re.Match]) -> list[list[re.Match]]:
    """The sides of an equation. Every side but the first starts with its equals sign, _value() skips it."""
    sides: list[list[re.Match]] = [[]]
    for token in tokens:
        if token.group() in RELATIONS:
            sides.append([])
        sides[-1].append(token)
    return sides


def _value(tokens: list[str]) -> Fraction:
    """Evaluate one side: brackets first, then times and divide, then plus and minus."""
    tokens = tokens[1:] if tokens and tokens[0] in RELATIONS else list(tokens)

    def factor() -> Fraction:
        token = tokens.pop(0)
        if token in MINUS:
            return -factor()
        percent = token in PERCENT  # Persian screens show %20 for 20%
        if percent:
            token = tokens.pop(0)
        if token == "(":
            value = total()
            if tokens.pop(0) != ")":
                raise ValueError("bracket")
        elif token[0].isdigit():
            value = Fraction(re.sub(f"[{THOUSANDS}]", "", token).replace("\u066b", "."))
        else:
            raise ValueError(token)
        if tokens and tokens[0] in PERCENT:
            if percent:
                raise ValueError("two percent signs")
            tokens.pop(0)
            percent = True
        return value / 100 if percent else value

    def product() -> Fraction:
        value = factor()
        while tokens and tokens[0] in TIMES + DIVIDE:
            value = value * factor() if tokens.pop(0) in TIMES else value / factor()
        return value

    def total() -> Fraction:
        value = product()
        while tokens and tokens[0] in "+" + MINUS:
            value = value + product() if tokens.pop(0) == "+" else value - product()
        return value

    value = total()
    if tokens:
        raise ValueError("something is left over")
    return value
