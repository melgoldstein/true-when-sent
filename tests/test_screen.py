import random
import unittest

from true_when_sent import equations, runs, screen

HEBREW, PERSIAN = "\u05d4\u05ea\u05d5\u05e6\u05d0\u05d4", "\u0646\u062a\u06cc\u062c\u0647"  # "the result"
APPLES = "\u05ea\u05e4\u05d5\u05d7\u05d9\u05dd"


def shown(message: str, kind: str = "chat") -> list:
    return [(reading.shown, reading.shown_true) for reading in screen.read_sums(message, kind)]


def visible(text: str) -> str:
    return "".join(char for char in text if char not in equations.MARKS)


def random_message(rng: random.Random) -> str:
    """Hebrew, Persian and English words, sums and punctuation in any order, on one to three lines."""
    parts = [HEBREW, PERSIAN, APPLES, "apples", "16 - 3 = 13", "16-3=13", "\u06f1\u06f6 \u2212 \u06f3 = \u06f1\u06f3",
             "3% - 1.5% = 1.5%", "5 \u00d7 3 = 15", "20 / 4 = 5", "(2 + 3) \u00d7 4 = 20", "5 - 8 = -3", "4x + 8 = 40", "x = 5",
             "10 / 3 \u2248 3.33", ":", ".", ",", "7", "-"]  # fmt: skip
    return "\n".join(" ".join(rng.choices(parts, k=rng.randint(1, 6))) for _ in range(rng.randint(1, 3)))


class Paint(unittest.TestCase):
    def test_the_swap(self):
        self.assertEqual(shown(f"{HEBREW} 16 - 3 = 13"), [("13 = 3 - 16", False)])
        self.assertEqual(shown(f"{PERSIAN} 16 - 3 = 13"), [("13 = 3 - 16", False)])
        self.assertEqual(shown("The result is 16 - 3 = 13"), [("16 - 3 = 13", True)])

    def test_without_spaces_hebrew_and_persian_differ(self):
        """Rule W4 glues 16-3 together in Hebrew. In Persian, rule W2 has changed the class of the digits first."""
        self.assertEqual(shown(f"{HEBREW} 16-3=13"), [("13=16-3", True)])
        self.assertEqual(shown(f"{PERSIAN} 16-3=13"), [("13=3-16", False)])

    def test_brackets_are_mirrored(self):
        self.assertEqual(shown(f"{HEBREW} (2 + 3) \u00d7 4 = 20"), [("20 = 4 \u00d7 (3 + 2)", True)])

    def test_a_sum_on_its_own_line_depends_on_the_screen(self):
        message = f"{HEBREW}:\n50 - 10 = 40"
        self.assertEqual(shown(message, "chat"), [("40 = 10 - 50", False)])
        self.assertEqual(shown(message, "line"), [("50 - 10 = 40", True)])
        self.assertEqual(shown(message, "ltr"), [("50 - 10 = 40", True)])

    def test_first_letter_of_a_chat_message(self):
        """HTML takes the very first letter. Letters inside isolates and the invisible letter U+200E count too."""
        for start, wanted in ((HEBREW, 1), ("GSM " + HEBREW, 0), ("5) " + HEBREW, 1), ("\u200e" + HEBREW, 0), ("\u2066x\u2069" + HEBREW, 0)):
            self.assertEqual(screen.directions([start, "50"], "chat"), [wanted, wanted], ascii(start))

    def test_every_line_for_itself(self):
        """The first letter of the line, but not one inside an isolate. Without a letter: from left to right."""
        self.assertEqual(screen.directions([HEBREW, "50", "", "GSM " + HEBREW, "5) " + HEBREW], "line"), [1, 0, 0, 0, 1])
        self.assertEqual(screen.directions(["\u2066x\u2069 " + HEBREW, "\u2066" + HEBREW + "\u2069 5"], "line"), [1, 0])

    def test_unknown_screen(self):
        with self.assertRaises(ValueError):
            screen.directions([""], "phone")


class Repair(unittest.TestCase):
    def test_smallest_repair_that_holds(self):
        """The two well-known repairs each fail somewhere: U+200E first, an isolate alone second."""
        LRM, RLM, LRI, PDI = "\u200e", "\u200f", "\u2066", "\u2069"
        for message, wanted in {
            f"{HEBREW}\n50 - 10 = 40": f"{HEBREW}\n{LRM}50 - 10 = 40",
            f"{HEBREW} 50 - 10 = 40 {APPLES}": f"{HEBREW} {LRI}50 - 10 = 40{PDI} {APPLES}",
            f"{HEBREW} 50 - 10 = 40": f"{HEBREW} {LRI}50 - 10 = 40{PDI}{RLM}",
            "The result is 50 - 10 = 40": "The result is 50 - 10 = 40",
            f"{HEBREW} 10 / 3 = 3.33 {APPLES}": f"{HEBREW} {LRI}10 / 3 = 3.33{PDI} {APPLES}",  # rounded
            f"{HEBREW} 10 - 20 {APPLES}": f"{HEBREW} 10 - 20 {APPLES}",  # may be a range, so nothing is done
            f"{HEBREW} x = 32 / 4 = 8": f"{HEBREW} x = 32 / 4 = 8",  # the letter x keeps it in order already
            f"{HEBREW} 4x + 8 = 40": f"{HEBREW} {LRM}4x + 8 = 40",  # a left-to-right app had torn it apart
        }.items():
            self.assertEqual(ascii(screen.repair(message)), ascii(wanted))

    def test_shortest_first_and_two_letters_when_one_is_not_enough(self):
        lengths = [len(before + after) for before, after in screen.CANDIDATES]
        self.assertEqual(lengths, sorted(lengths))
        message = f"{PERSIAN} 5 \u00d7 3 = 15 . 4x + 8 = 40 apples"
        self.assertIn("\u200f\u200e\u20664x + 8 = 40", screen.repair(message))

    def test_true_is_not_the_same_as_sent(self):
        """15 = 3 x 5 is still true, but somebody sent 5 x 3 = 15."""
        (reading,) = screen.read_sums(f"{HEBREW} 5 \u00d7 3 = 15")
        self.assertEqual((reading.shown, reading.shown_true, reading.as_sent), ("15 = 3 \u00d7 5", True, False))
        (reading,) = screen.read_sums(f"{HEBREW} \u20665 \u00d7 3 = 15\u2069")
        self.assertEqual((reading.shown_true, reading.as_sent), (True, True))

    def test_a_bracket_that_turns_round_has_moved(self):
        self.assertTrue(screen.words_moved(f"{HEBREW} (", f"{HEBREW} (\u200e x", "ltr"))
        self.assertTrue(screen.words_moved(f"{HEBREW} ( {HEBREW}", f"{HEBREW} \u200e(\u200e {HEBREW}", "chat"))

    def test_a_piece_of_a_longer_calculation_is_left_alone(self):
        """8 times 22 = 176: with its words it reads right from right to left. An island 22 = 176 would spoil that."""
        for calculation in ("8 \u05db\u05e4\u05d5\u05dc 22 = 176", "3 \u05d7\u05d1\u05d9\u05dc\u05d5\u05ea \u00d7 3$ = 9$"):
            message = f"{HEBREW}: {calculation} {APPLES}"
            self.assertEqual(ascii(screen.repair(message)), ascii(message))

    def test_the_sign_of_the_next_amount_is_not_taken(self):
        """The $ of $9 once went into the first formula. The repaired text then held one $ more, and a false sum."""
        for rest in ("$9 - $2 = $7", f"$5 {APPLES}"):
            message = f"{HEBREW} $5 - $3 = $2 {rest}"
            after = screen.repair(message)
            self.assertEqual(visible(after), message)
            for kind in screen.SCREENS:
                self.assertEqual(screen.turned_formulas(after, kind)[1], [], kind)
                self.assertIn("$5 - $3 = $2", screen.paint(after, kind)[0].read())
        self.assertFalse(screen._holds(f"{HEBREW} 5 - 3 = 2", f"{HEBREW} \u20665 - 3 = 2$\u2069", "chat", 0, 0))  # a new letter

    def test_the_refused_persian_lines_of_the_readme(self):
        """A limit, not a wish: without a proof the repair stops, and the README says so."""
        line = "(ب) ۲۰ - ۵ = ۱۵"
        self.assertTrue(screen.repair(line))
        with self.assertRaises(screen.RepairFailed):
            screen.repair(line + " (۲۵٪)")

    def test_the_message_keeps_its_direction(self):
        """U+200E before the first sum would turn the whole message of a web chat from right to left to left to right."""
        message = f"16 - 3 = 13\n{HEBREW} {APPLES}"
        after = screen.repair(message)
        for kind in screen.SCREENS:
            self.assertEqual(screen.directions(after.split("\n"), kind), screen.directions(message.split("\n"), kind), kind)
        self.assertTrue(screen.words_moved(message, "\u200e" + message, "chat"))

    def test_the_same_sum_twice_on_one_line(self):
        message = f"20 / 4 = 5 {HEBREW} apples 20 / 4 = 5 {APPLES}"  # only the first one is turned round
        self.assertEqual([true for _, true in shown(message)], [False, True])
        self.assertEqual([true for _, true in shown(screen.repair(message))], [True, True])

    def test_every_saved_message(self):
        """All sums of all runs read as they were sent, on every kind of screen, and no word moves."""
        blocks = runs.PLANNED + runs.LAST_SET + runs.SETS_OF_REPAIR
        messages = [text for run in runs.load(blocks, also_not_counted=True) for text in run["messages"].values()]
        for message in messages:
            after = screen.repair(message)
            for kind in screen.SCREENS:
                self.assertTrue(all(reading.as_sent for reading in screen.read_sums(after, kind)), ascii(message))
                self.assertFalse(screen.words_moved(message, after, kind))

    def test_random_messages(self):
        rng, repaired = random.Random(7), 0
        for _ in range(400):
            message = random_message(rng)
            after = screen.repair(message)
            repaired += after != message
            self.assertEqual(visible(after), visible(message))  # no letter was changed
            self.assertEqual(ascii(screen.repair(after)), ascii(after))  # a second repair changes nothing
            for kind in screen.SCREENS:
                self.assertFalse(screen.words_moved(message, after, kind))
                for painted in screen.paint(after, kind):
                    for formula in equations.find_formulas(painted.text):
                        self.assertIn(visible(formula.text), painted.read(), ascii(message))  # in one piece
        self.assertGreater(repaired, 150)


if __name__ == "__main__":
    unittest.main()
