"""Every test case that Unicode publishes for its display rules, run against true_when_sent/bidi.py.

BidiTest.txt gives character classes and the expected order, BidiCharacterTest.txt gives real characters.
Set TRUE_WHEN_SENT_FAST=1 to run every 20th line only.
"""

import lzma
import os
import sys
import unicodedata
import unittest
from pathlib import Path

from true_when_sent.bidi import MIRROR, base_level, bidi_class, is_invisible, resolve, show, visual_order

FOLDER = Path(__file__).parent / "unicode"
README = FOLDER.parent.parent / "README.md"
CASES = {"BidiCharacterTest.txt": 91_707, "BidiTest.txt": 770_241}
STEP = 20 if os.environ.get("TRUE_WHEN_SENT_FAST") else 1


def lines(name: str):
    with lzma.open(FOLDER / f"{name}.xz", "rt", encoding="utf-8") as file:
        for number, line in enumerate(file, 1):
            if line.strip() and line[0] != "#":
                yield number, line.rstrip("\n")


def numbers(text: str) -> list:
    return [None if part == "x" else int(part) for part in text.split()]


class OfficialTestCases(unittest.TestCase):
    def test_every_case_with_real_characters(self):
        count = 0
        for number, line in lines("BidiCharacterTest.txt"):
            if number % STEP:
                continue
            codes, wanted_base, base, levels, order = line.split(";")
            text = "".join(chr(int(code, 16)) for code in codes.split())
            types = [bidi_class(char) for char in text]
            start = base_level(types) if wanted_base == "2" else int(wanted_base)
            found = resolve(types, start, text)
            self.assertEqual((start, found, visual_order(found)), (int(base), numbers(levels), numbers(order)), number)
            count += 1
        self.check_the_number(count, "BidiCharacterTest.txt")

    def test_every_case_with_classes(self):
        count, levels, order = 0, [], []
        for number, line in lines("BidiTest.txt"):
            if line.startswith("@Levels:"):
                levels = numbers(line[8:])
            elif line.startswith("@Reorder:"):
                order = numbers(line[9:])
            elif number % STEP == 0:
                names, bits = line.split(";")
                types = names.split()
                for bit, start in ((1, base_level(types)), (2, 0), (4, 1)):
                    if int(bits, 16) & bit:
                        found = resolve(types, start)
                        self.assertEqual((found, visual_order(found)), (levels, order), (number, start))
                        count += 1
        self.check_the_number(count, "BidiTest.txt")

    def check_the_number(self, count, name):
        self.assertEqual(count, CASES[name]) if STEP == 1 else self.assertGreater(count, 0.9 * CASES[name] / STEP)

    def test_the_readme_says_how_many(self):
        self.assertIn(f"**{sum(CASES.values()):,} test cases**", README.read_text(encoding="utf-8"))

    def test_the_tables_are_those_of_unicode(self):
        sys.path.insert(0, str(README.parent / "tools"))
        import make_tables

        self.assertEqual(make_tables.build(), make_tables.TABLES.read_text(encoding="ascii"))


class WhatTheFilesLeaveOut(unittest.TestCase):
    """Rules that a wrong program could break without one of the official cases failing."""

    def test_a_closing_sign_inside_an_isolate_that_is_too_deep(self):
        """X7: PDF does nothing there. 125 embeddings stay open, so a letter of our alphabet lands on level 126."""
        deep = ["RLE", "LRE"] * 62 + ["RLE"]
        self.assertEqual(resolve([*deep, "LRI", "PDF", "PDI", "L"], 0)[-1], 126)

    def test_a_pair_of_brackets_at_the_start_of_its_sequence(self):
        """N0: no letter stands before it in its own sequence, so the edge to the higher level before it decides."""
        text = "\u202aa\u202c(b)"  # an embedded "a", then "(b)", in a right-to-left line
        self.assertEqual(resolve([bidi_class(char) for char in text], 1, text), [None, 2, None, 2, 2, 2])

    def test_mirrored_signs(self):
        for left, right in ("()", "[]", "{}", "<>", "\u00ab\u00bb", "\u2264\u2265"):
            self.assertEqual((MIRROR[left], MIRROR[right]), (right, left))
        for sign, partner in MIRROR.items():
            self.assertEqual(MIRROR[partner], sign)
            self.assertTrue(unicodedata.mirrored(sign) or unicodedata.category(sign) == "Cn", ascii(sign))
        self.assertEqual(show("\u05d0 < \u05d1", 1).read(), "\u05d1 > \u05d0")

    def test_signs_without_a_picture(self):
        for char in "\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069":
            self.assertTrue(is_invisible(char), ascii(char))
        for char in "a1 -\u05d0":
            self.assertFalse(is_invisible(char), ascii(char))


if __name__ == "__main__":
    unittest.main()
