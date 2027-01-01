"""What does the reader see? Paint a message like three kinds of screens and read its sums back.

A program that shows text must decide for every line: does it run from left to right or from right to left?
    chat   one direction for the whole message, taken from its first letter (HTML dir="auto")
    line   every line takes its own first letter, without a letter it runs from left to right
           (the style "unicode-bidi: plaintext", which uses the rules P2 and P3 of Unicode)
    ltr    everything runs from left to right, because the page says nothing about direction
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from true_when_sent import bidi, equations

SCREENS = ("chat", "line", "ltr")
LRM, RLM = "\u200e", "\u200f"  # invisible letters: one from a left-to-right, one from a right-to-left alphabet
LRI, PDI = "\u2066", "\u2069"  # invisible: "a left-to-right island starts here", "it ends here"
MARKS = equations.MARKS

# What repair() may put around a formula. An island alone can still move, or make its neighbours move. So up to two
# invisible letters may stand on each side: the outer one is what the neighbours see, the inner one what the island sees.
_SIDES = ("", RLM, LRM, RLM + LRM, LRM + RLM)
_ISLANDS = [(before + LRI, PDI + after) for before in _SIDES for after in _SIDES]
CANDIDATES = [("", ""), (LRM, ""), *sorted(_ISLANDS, key=lambda pair: len(pair[0] + pair[1]))]


@dataclass(frozen=True)
class Reading:
    """One sum of a message: as it was sent, and as it stands on the screen."""

    line: int
    start: int
    end: int
    sent: str
    shown: str
    shown_true: bool | None  # None: nobody can read it as a sum any more
    shows_a_swap: bool

    @property
    def as_sent(self) -> bool:
        """20 = 4 x 5 is still true, but it is not what was sent."""
        return self.shown == _visible(self.sent)


def directions(lines: list[str], screen: str) -> list[int]:
    """0 for a line that runs from left to right, 1 for one that runs from right to left."""
    if screen == "chat":
        return [_first_letter("".join(lines))] * len(lines)
    if screen == "line":
        return [_own_direction(line) for line in lines]
    if screen == "ltr":
        return [0] * len(lines)
    raise ValueError(f"no such screen: {screen}")


@lru_cache(maxsize=65536)
def _own_direction(line: str) -> int:
    """The rule of Unicode: letters inside isolates do not count."""
    return bidi.base_level([bidi.bidi_class(char) for char in line])


def _first_letter(text: str) -> int:
    """The rule of HTML: the first letter decides, also inside isolates, and the invisible U+200E counts as one."""
    kinds = (bidi.bidi_class(char) for char in text)
    return int(next((kind for kind in kinds if kind in ("L", "R", "AL")), "L") != "L")


def paint(message: str, screen: str) -> list[bidi.Shown]:
    lines = message.split("\n")
    return [_show(line, base) for line, base in zip(lines, directions(lines, screen))]


_show = lru_cache(maxsize=65536)(bidi.show)  # repair() paints the same lines again and again


def read_sums(message: str, screen: str = "chat") -> list[Reading]:
    """Every sum that is true as sent, together with what the screen makes of it."""
    result, lines = [], message.split("\n")
    for number, (line, base) in enumerate(zip(lines, directions(lines, screen))):
        for sum_ in equations.find(line):
            shown = _show(line, base).read(sum_.start, sum_.end)
            result.append(
                Reading(number, sum_.start, sum_.end, sum_.text, shown, equations.is_true(shown), sum_.shows_a_swap)
            )
    return result


def turned_formulas(message: str, screen: str = "chat") -> tuple[int, list[Reading]]:
    """How many formulas does the message hold, and which of them does this screen show in another order than sent?"""
    lines, turned, total = message.split("\n"), [], 0
    for number, (line, base) in enumerate(zip(lines, directions(lines, screen))):
        for k, formula in enumerate(equations.find_formulas(line)):
            total += 1
            if not _stands_as_sent(_show(line, base), k):
                shown = _show(line, base).read(formula.start, formula.end)
                truth = equations.is_true(shown)
                turned.append(Reading(number, formula.start, formula.end, formula.text, shown, truth, formula.shows_a_swap))
    return total, turned


class RepairFailed(Exception):
    """No candidate shows this formula as it was sent and leaves all other words where they are."""


def repair(message: str) -> str:
    """Add invisible signs so that every formula reads on all three screens as it was sent.

    For each formula the candidates are tried from the shortest to the longest. A candidate is taken only if painting
    the message again shows that the formula is right and in one piece, and that no other word has moved.
    """
    for line, text in enumerate(message.split("\n")):
        for number, formula in reversed(list(enumerate(equations.find_formulas(text)))):  # last first: places stay valid
            for before, after in CANDIDATES:
                lines = message.split("\n")
                lines[line] = lines[line][: formula.start] + before + formula.text + after + lines[line][formula.end :]
                candidate = "\n".join(lines)
                if all(_holds(message, candidate, screen, line, number) for screen in SCREENS):
                    message = candidate
                    break
            else:
                raise RepairFailed(f"line {line + 1}: no invisible signs keep this in order: {formula.text}")
    return message


def words_moved(old: str, new: str, screen: str) -> bool:
    """Does a line change its direction, a word outside the formulas its place, or a formula the words it stands between?"""
    old_lines, new_lines = old.split("\n"), new.split("\n")
    for a, a_base, b, b_base in zip(old_lines, directions(old_lines, screen), new_lines, directions(new_lines, screen)):
        old_words, old_places = _around(a, a_base)
        new_words, new_places = _around(b, b_base)
        if a_base != b_base or new_words != old_words or any(not new_places[k] <= old_places[k] for k in new_places):
            return True
    return False


def _holds(old: str, new: str, screen: str, line: int, number: int) -> bool:
    """Does this formula of the new message read as sent, in one piece, with everything else where it stood?"""
    same_text = _visible(old) == _visible(new)
    return same_text and not words_moved(old, new, screen) and _stands_as_sent(paint(new, screen)[line], number)


def _stands_as_sent(painted: bidi.Shown, number: int) -> bool:
    formula = equations.find_formulas(painted.text)[number]
    in_one_piece = len(_around(painted.text, painted.base)[1][number]) == 1
    return in_one_piece and painted.read(formula.start, formula.end) == _visible(formula.text)


@lru_cache(maxsize=65536)
def _around(line: str, base: int) -> tuple[str, dict[int, set[int]]]:
    """The painted words without formulas and spaces, and the places between them where the parts of each formula stand."""
    painted = _show(line, base)
    owner = {i: k for k, formula in enumerate(equations.find_formulas(line)) for i in range(formula.start, formula.end)}
    words, places = "", {}
    for i in painted.order:
        sign = "" if bidi.is_invisible(line[i]) else painted.glyph(i).strip()
        if i not in owner:
            words += sign
        elif sign:
            places.setdefault(owner[i], set()).add(len(words))
    return words, places


def _visible(text: str) -> str:
    return "".join(char for char in text if char not in equations.MARKS)
