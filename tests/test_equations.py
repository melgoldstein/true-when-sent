import random
import time
import unittest
from fractions import Fraction

from true_when_sent import equations

CASES = {  # line: the true sums in it
    "The result is 16 - 3 = 13.": ["16 - 3 = 13"],
    "- 50 - 10 = 40 left": ["50 - 10 = 40"],  # the first dash belongs to a list
    "4,000 \u00d7 220 = 880,000 $": ["4,000 \u00d7 220 = 880,000"],
    "$50 - $10 = $40": ["50 - $10 = $40"],
    "12:3=4 and 2 + 2 = 4": ["12:3=4", "2 + 2 = 4"],
    "(23 * (23-1)) / 2 = 253": ["(23 * (23-1)) / 2 = 253"],
    "65 * 1.5% = 97.5%": ["65 * 1.5% = 97.5%"],
    "\u06f1\u06f6 \u2212 \u06f3 = \u06f1\u06f3": ["\u06f1\u06f6 \u2212 \u06f3 = \u06f1\u06f3"],  # Persian digits
    "5 - 8 = -3": ["5 - 8 = -3"],
    "2 + 3 = 5 = 10 / 2": ["2 + 3 = 5 = 10 / 2"],
    "\u206616 - 3 = 13\u2069": ["16 - 3 = 13"],  # invisible signs around it
    "10 / 3 = 3.33": [],  # rounded, so not exactly true
    "16 - 3 = 14": [],
    "7 = 7": [],
    "x = 5": [],
    "1 / 0 = 0": [],
    "200 + 20 = 220 + 20 = 240": ["220 + 20 = 240"],  # the chain is not true, but its end is
    "2% \u05de-150 = 0.02 \u00d7 150 = 3": ["0.02 \u00d7 150 = 3"],  # "2% of 150", with a Hebrew prefix
    "2: 30 - 2 = 28": ["30 - 2 = 28"],  # a colon of the sentence, not a division
    "5 - 2 = 3 = 4 = 6 / 3 = 2": ["5 - 2 = 3", "6 / 3 = 2"],
    "-3 = -3": [],
    "16 - 3 = 13 (13 apples)": ["16 - 3 = 13"],
    "1) 600 - 200 = 400 (200 + 200)": ["600 - 200 = 400"],
    "Step 1 - 600 - 200 = 400": ["600 - 200 = 400"],
    "Step 20 - 9 - 5 = 4": ["9 - 5 = 4"],
    "Step 21 - 9 - 5 = 4": [],  # 21 is no number of a step, so this is a wrong sum
    "2^3 - 1 = 2": [],  # the sum begins with the 2, and powers are not calculated
    "\u06f2\u06f0\u06f0 * \u06f5\u06f0\u066a = \u06f1\u06f0\u06f0": ["\u06f2\u06f0\u06f0 * \u06f5\u06f0\u066a = \u06f1\u06f0\u06f0"],  # 200 * 50%
    "3\u00b2 - 5 = 4, 5 - 3 = 2": ["5 - 3 = 2"],
    "20 - 5 - 3 = 2": [],  # no word before it, so this is a wrong sum as well
    "8 - 3 = 5 - 5 * 2 = 10": ["8 - 3 = 5", "5 * 2 = 10"],  # two sums with a dash between them
    "[10 - 2] * 3 = 24": ["[10 - 2] * 3 = 24"],
    "100 - 20% = 80": [],  # true for a shop, but not for this judge
    "200 * 50% = 100": ["200 * 50% = 100"],
    "2 / 3 = 0.667": [],  # near is not enough
    "12 / 3 \u2248 4 and 12 / 3 = 4": ["12 / 3 = 4"],  # only the equals sign says that both sides are the same
    "\u06f1\u066b\u06f5 + \u06f1 = \u06f2\u066b\u06f5": ["\u06f1\u066b\u06f5 + \u06f1 = \u06f2\u066b\u06f5"],  # 1.5 + 1 = 2.5 with the Persian decimal sign
    "\u06f1\u066c\u06f0\u06f0\u06f0 - \u06f1 = \u06f9\u06f9\u06f9": ["\u06f1\u066c\u06f0\u06f0\u06f0 - \u06f1 = \u06f9\u06f9\u06f9"],
    "83=40 : (8 + 3) /2 = 5.5": ["(8 + 3) /2 = 5.5"],  # from a real answer
    "\u06f1\u06f2\u060c\u06f0\u06f0\u06f0 - \u06f3\u060c\u06f0\u06f0\u06f0 = \u06f9\u060c\u06f0\u06f0\u06f0": [
        "\u06f1\u06f2\u060c\u06f0\u06f0\u06f0 - \u06f3\u060c\u06f0\u06f0\u06f0 = \u06f9\u060c\u06f0\u06f0\u06f0"
    ],  # 12,000 - 3,000 = 9,000 with Persian commas
}


class Find(unittest.TestCase):
    def test_known_lines(self):
        for line, wanted in CASES.items():
            self.assertEqual([sum_.text for sum_ in equations.find(line)], wanted, line)

    def test_all_forms_of_a_sign(self):
        for signs, line in (("-\u2212\u2013\u2010\u2011\ufe63\uff0d", "16 {} 3 = 13"), ("\u00d7*\u00b7\u22c5\u2219\u2715xX", "5 {} 3 = 15"), ("\u00f7/:\u2215", "6 {} 3 = 2")):
            for sign in signs:
                self.assertEqual([sum_.text for sum_ in equations.find(line.format(sign))], [line.format(sign)], ascii(sign))
        for unit in "$\u20ac\u00a3\u20aa\ufdfc\u00b0":  # the screen glues them to the number
            for line in (f"so {unit}3 \u00d7 2 = 6", f"so 3 \u00d7 2 = 6{unit}"):
                self.assertEqual([formula.text for formula in equations.find_formulas(line)], [line[3:]], ascii(unit))

    def test_place_in_the_line(self):
        for line in CASES:
            for sum_ in equations.find(line):
                self.assertEqual(line[sum_.start : sum_.end], sum_.text)

    def test_formulas_that_a_repair_must_protect(self):
        for line, wanted in {
            "about 10 / 3 = 3.33 each": ["10 / 3 = 3.33"],  # rounded sums too
            "- 50 - 10 = 40 left": ["50 - 10 = 40"],
            "-3 + 5 = 2": ["-3 + 5 = 2"],
            "2% \u05de-300 = 300 \u00d7 2%": [],  # false without the words before it
            "8 times 22 = 176 cows": [],
            "8 times 22 + 4 = 180": [],
            "3 packs \u00d7 3$ = 9$": [],
            "so \u00bd \u00d7 600 = 300": ["\u00bd \u00d7 600 = 300"],
            "so \u221a16 - 2 = 2": ["\u221a16 - 2 = 2"],
            "%50 \u00d7 200 = 100": ["%50 \u00d7 200 = 100"],
            "2 / 3 = 0.66 or 67%": ["2 / 3 = 0.66"],
            "100 / 3 = 33, 100 / 3 = 30": ["100 / 3 = 33", "100 / 3 = 30"],  # a wrong sum should look as it was sent, too
            "3 boxes cost 100 / 3 = 33": ["100 / 3 = 33"],  # no sign in place of "boxes cost" makes this true
            "3 boxes cost 100 / 3 \u2248 34.5 and 1 = 3(4) - 11": ["100 / 3 \u2248 34.5", "1 = 3(4) - 11"],
            "8 times 22 + 4 = 181": ["22 + 4 = 181"],
            "1 1/2 + 1/4 = 1 3/4": ["1 1/2 + 1/4 = 1 3/4"],
            "1 000 - 250 = 750": ["1 000 - 250 = 750"],
            "100 / 3 = 33.(3) and 10 / 3 = 3.33... so": ["100 / 3 = 33.(3)", "10 / 3 = 3.33..."],
            "3 of 8 = 3 / 8 = 37.5% = 0.375": ["3 / 8 = 37.5% = 0.375"],
            "%12.5 = 100 \u00f7 8": ["%12.5 = 100 \u00f7 8"],  # a percent sign beside a sum belongs to it
            "100 \u00f7 8 = 12.5%": ["100 \u00f7 8 = 12.5%"],
            "it is +3 - 1 = 2": ["+3 - 1 = 2"],
            "{10 - 2} \u00d7 3 = 24": ["{10 - 2} \u00d7 3 = 24"],
            "10 - 3 >= 5 and 10 - 3 <= 9 and 10 / 3 ~ 3": ["10 - 3 >= 5", "10 - 3 <= 9", "10 / 3 ~ 3"],
            "16 - 3 = ? and ? = 8 \u00f7 2": ["16 - 3 = ?", "? = 8 \u00f7 2"],
            "so 3 x 4 = 12 and 4x = 32": ["3 x 4 = 12", "4x = 32"],
            "price: 100 - 20% = 80 - 5 = 75": ["100 - 20% = 80 - 5 = 75"],
            "price: 100 + 17% = 117": ["100 + 17% = 117"],
            "\u06f1\u06f2 \u00f7 \u06f5 = \u06f2/\u06f4": ["\u06f1\u06f2 \u00f7 \u06f5 = \u06f2/\u06f4"],  # a Persian way to write 2.4
            "so 8 - 3 = 5 \u2013 5 \u00d7 2 = 10 left": ["8 - 3 = 5", "5 \u00d7 2 = 10"],  # two sums and a dash
            "so 8 - 3 = 5 : 9 - 3 = 6 - 7 - 3 = 4": ["8 - 3 = 5", "9 - 3 = 6", "7 - 3 = 4"],
            "16 - 3 = 13   5 \u00d7 2 = 10": ["16 - 3 = 13", "5 \u00d7 2 = 10"],
            "so 8 - 3 = 5 \u2013 5 \u00d7 2 = 11": ["8 - 3 = 5 \u2013 5 \u00d7 2 = 11"],
            "5 - 2 = 3 = 4 = 6 / 3 = 2": ["5 - 2 = 3 = 4 = 6 / 3 = 2"],
            "20 - 5 - 3 = 2": ["20 - 5 - 3 = 2"],  # no word before the 20, so it is no number of a step
            "2 bills of 20 = 2 \u00d7 20 = 40": ["2 \u00d7 20 = 40"],
            "[10 - 2] \u00d7 3 = 24": ["[10 - 2] \u00d7 3 = 24"],
            "2(3 + 4) = 14": ["2(3 + 4) = 14"],
            "2(4) = 8 and 2^3 = 8 and \u221a16 = 4": ["2(4) = 8", "2^3 = 8", "\u221a16 = 4"],
            "10 - 3 > 5": ["10 - 3 > 5"],
            "so 10 - 3 \u2260 5": ["10 - 3 \u2260 5"],
            "<b>600 - 200 = 400</b>": ["600 - 200 = 400"],
            "600 - 200 = **400** and **5 - 3 = 2**": ["600 - 200 = **400**", "5 - 3 = 2"],
            "600 \u20aa - 200 \u20aa = 400 \u20aa left": ["600 \u20aa - 200 \u20aa = 400 \u20aa"],
            "2 less 8 = -6": [],  # nothing but the minus of a negative number
            "price = 3 \u00d7 15 = 45": ["3 \u00d7 15 = 45"],
            "1000 / 3 \u2248 330": ["1000 / 3 \u2248 330"],
            "5 + 3 \u2264 10": ["5 + 3 \u2264 10"],
            "2(x + 3) = 10": ["2(x + 3) = 10"],
            "so 200 + 20 = 220 + 20 = 240": ["200 + 20 = 220 + 20 = 240"],
            "10 - 20 days": [],  # may be a range: there the painted order can be the right one
            "so 4x + 8 = 40, and": ["4x + 8 = 40"],
            "x = 32 \u00f7 4 = 8": ["x = 32 \u00f7 4 = 8"],
            "max 10 \u00f7 3 \u2248 3.33": ["10 \u00f7 3 \u2248 3.33"],
            "a = b": [],  # nothing to calculate
            "22 = 176": [],
            "x = 5": [],
            "x 2 = 4 - 2": ["x 2 = 4 - 2"],  # a letter, because no number stands before it
            "84 / 4 = 20) 5": ["84 / 4 = 20"],  # wrong, but the lonely bracket still cuts it
            "1) 84 / 4 = 20": ["84 / 4 = 20"],
            "5 ; 16 - 3 = 18": ["16 - 3 = 18"],  # no word between, so nothing began with words
            "each 3 \u00d7 2 = 6$": ["3 \u00d7 2 = 6$"],  # the sign is glued to the number
            "so $5 + $3 = $8": ["$5 + $3 = $8"],
            "1) = (2 * price) - 3": [],  # only a piece of a formula
            "(or: 84 \u00d7 1/4 = 21)": ["84 \u00d7 1/4 = 21"],  # the bracket belongs to the sentence
            "(3 \u00d7 (2 + 1) = 9) and": ["3 \u00d7 (2 + 1) = 9"],
            "so (it is 3 \u00d7 (2 + 1) = 9)": ["3 \u00d7 (2 + 1) = 9"],
        }.items():
            self.assertEqual([formula.text for formula in equations.find_formulas(line)], wanted, line)

    def test_spaces_of_every_kind(self):
        for space in "\t \u00a0\u1680\u2002\u2007\u2009\u200a\u200b\u202f\u205f\u2060\u3000\ufeff":
            line = f"so 16{space}-{space}3{space}={space}13"
            for finder in (equations.find, equations.find_formulas):
                self.assertEqual([sum_.text for sum_ in finder(line)], [line[3:]], ascii(space))

    def test_long_lines_of_signs_are_no_work(self):
        start = time.perf_counter()
        for line in ("=" * 400, "= " * 400 + "5", "5 - 3 " + "=" * 400, "-" * 1200):
            self.assertEqual(equations.find(line) + equations.find_formulas(line), ())
        for line in ("-" * 1200 + " 16 - 3 = 13", "16 - 3 = 13 " + "-" * 1200):
            self.assertEqual([sum_.text for sum_ in equations.find(line)], ["16 - 3 = 13"])
        deep = "(" * 2000 + "1 - 1" + ")" * 2000 + " = 0"
        self.assertEqual((equations.find(deep), len(equations.find_formulas(deep))), ((), 1))  # too deep to calculate
        self.assertLess(time.perf_counter() - start, 4)

    def test_random_sums_are_found_and_wrong_ones_are_not(self):
        rng = random.Random(5)
        for _ in range(2_000):
            text, value = expression(rng, 2)
            for total, wanted in ((value, True), (value + 1, False)):
                line = f"\u05d9\u05e9 {text} = {number(total)} \u05e1\u05d5\u05e3"
                if number(total) is not None and any(sign in text for sign in "+-*/"):
                    self.assertEqual(bool(equations.find(line)), wanted, line)


class Read(unittest.TestCase):
    def test_true_false_and_unreadable(self):
        for text, wanted in {
            "13 = 3 - 16": False,
            "8 = 3 + 5": True,
            "%97.5 = %1.5 * 65": True,  # the Persian way to paint 97.5%
            "%1.5 = %1.5 - %3": False,
            "85- = 3,885 - 3,800": None,
            "x 3 = 15 5": None,
            "5 % % = 2 + 1": None,
            "%5% \u00d7 2 = 0.1": None,
            "13 = apples 3 - 16": None,
            "5 = (3 + 2(": None,  # a bracket that is not closed
            "(2 + 3( = 5": None,
            "%50 * 200 = 100": True,
        }.items():
            self.assertIs(equations.is_true(text), wanted, text)

    def test_bold_signs_do_not_cut_a_sum(self):
        for line in ("**16 - 3** = 13", "**16** - 3 = 13", "16 - 3 = **13**", "**16 - 3 =** 13"):
            self.assertEqual(len(equations.find(line)), 1, line)

    def test_only_minus_and_division_show_a_swap(self):
        found = {text: equations.find(text)[0].shows_a_swap for text in ("5 + 3 = 8", "5 * 3 = 15", "5 - 3 = 2", "6 : 3 = 2")}
        self.assertEqual(list(found.values()), [False, False, True, True])


def expression(rng: random.Random, depth: int) -> tuple[str, Fraction]:
    if depth == 0 or rng.random() < 0.2:
        value = rng.randint(1, 99)
        return str(value), Fraction(value)
    (left, a), (right, b) = expression(rng, depth - 1), expression(rng, depth - 1)
    sign = rng.choice("+-*/" if b else "+-*")
    wrap = lambda text: f"({text})" if any(c in text for c in "+-*/") else text  # noqa: E731
    value = {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: a / b}[sign]()
    return f"{wrap(left)} {sign} {wrap(right)}", value


def number(value: Fraction) -> str | None:
    """Write it out if that is possible without rounding."""
    return str(value) if value.denominator == 1 else None


if __name__ == "__main__":
    unittest.main()
