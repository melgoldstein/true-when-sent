"""The three commands and the demo page."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from true_when_sent import demo, runs, screen
from true_when_sent.__main__ import main

HOME = Path(__file__).resolve().parent.parent

HEBREW = "\u05e0\u05e9\u05d0\u05e8\u05d5 16 - 3 = 13 \u05ea\u05e4\u05d5\u05d7\u05d9\u05dd.\n"  # 16 - 3 = 13 apples are left
ARABIC_DIGITS = "\u062c\u0648\u0627\u0628: \u0667\u0663 \u00d7 \u0661\u0660\u0660 = \u0667\u0663\u0660\u0660"


class Output(io.StringIO):
    def reconfigure(self, **_):
        """The program sets the encoding of the real output."""


def call(command: str, text: str, *options: str) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "message.txt"
        path.write_bytes(text.encode("utf-8"))
        out, err = Output(), Output()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([command, str(path), *options])
        return code, out.getvalue(), err.getvalue()


class Commands(unittest.TestCase):
    def test_check_finds_the_false_sum(self):
        code, out, _ = call("check", HEBREW)
        self.assertEqual(code, 1)
        self.assertIn(":1: sent 16 - 3 = 13   on the screen 13 = 3 - 16   false", out)

    def test_repaired_message_passes_the_check_on_every_screen(self):
        code, repaired, _ = call("repair", HEBREW)
        self.assertEqual(code, 0)
        self.assertNotEqual(repaired, HEBREW)
        self.assertEqual(re.sub("[\u200e\u200f\u2066\u2069]", "", repaired), HEBREW)
        for kind in ("chat", "line", "ltr"):
            code, out, _ = call("check", repaired, "--screen", kind)
            self.assertEqual((code, out.count("\n"), out.split(": ")[-1]), (0, 1, "1 formula, 0 in another order\n"))

    def test_check_finds_what_repair_repairs(self):
        """Also what is not exactly true, and what stays true when it is turned round."""
        word = HEBREW.split()[0]
        for formula, verdict in (("100 / 3 = 33.33", "another order"), ("5 + 3 = 8", "still true"), ("100 - 20% = 80", "another order")):
            code, out, _ = call("check", f"{word} {formula} {word}")
            self.assertEqual(code, 1)
            self.assertIn(f"sent {formula}   on the screen", out)
            self.assertIn(f"   {verdict}\n", out)
            self.assertEqual(call("check", call("repair", f"{word} {formula} {word}")[1])[0], 0)
        self.assertIn("0 formulas, 0 in another order", call("check", f"{word} 7\n")[1])

    def test_check_looks_at_a_web_chat_first(self):
        """The second line has no letters. In a chat it still runs from right to left, because the message does."""
        message = HEBREW + "50 - 10 = 40\n"
        self.assertIn("message.txt:2: sent 50 - 10 = 40   on the screen 40 = 10 - 50   false", call("check", message)[1])
        self.assertIn("2 formulas, 1 in another order", call("check", message, "--screen", "line")[1])

    def test_a_sum_that_nobody_can_read_is_found_too(self):
        code, out, _ = call("check", "\u05e0\u05e9\u05d0\u05e8 2 - 8 = -6")
        self.assertEqual(code, 1)
        self.assertIn("not readable", out)

    def test_as_a_real_program(self):
        """The exit code reaches the shell, and Hebrew letters come out in UTF-8 on every computer."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "message.txt"
            path.write_bytes(HEBREW.encode("utf-8"))
            for command, code in (("check", 1), ("repair", 0)):
                done = subprocess.run(
                    [sys.executable, "-m", "true_when_sent", command, str(path)],
                    capture_output=True, cwd=HOME, env=os.environ | {"PYTHONIOENCODING": "ascii"},
                )  # fmt: skip
                self.assertEqual((done.returncode, done.stderr), (code, b""))
            self.assertEqual(done.stdout, call("repair", HEBREW)[1].encode("utf-8"))

    def test_the_demo_opens_a_browser_only_without_a_file_name(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(Output()):
            with mock.patch.object(demo, "build", lambda: "<p>page"), mock.patch("webbrowser.open") as browser:
                self.assertEqual(main(["demo", "--out", str(Path(folder) / "demo.html")]), 0)
                browser.assert_not_called()
                self.assertEqual((Path(folder) / "demo.html").read_text(encoding="utf-8"), "<p>page")
                for found, words in ((True, "page written"), (False, "no browser found")):
                    browser.return_value = found
                    with mock.patch("tempfile.mkdtemp", lambda prefix: folder), contextlib.redirect_stdout(Output()) as out:
                        self.assertEqual(main(["demo"]), 0)
                    self.assertIn(words, out.getvalue())
                    self.assertEqual("no browser" in out.getvalue(), not found)
                self.assertEqual(browser.call_count, 2)

    def test_nothing_is_printed_when_a_repair_is_impossible(self):
        code, out, err = call("repair", ARABIC_DIGITS)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("line 1: no invisible signs keep this in order", err)

    def test_windows_line_ends_and_byte_order_mark(self):
        self.assertEqual(call("check", "\ufeff" + HEBREW.replace("\n", "\r\n"))[0], 1)
        repaired = call("repair", HEBREW)[1]
        self.assertEqual(call("repair", "\ufeff" + HEBREW.replace("\n", "\r\n"))[1], repaired.replace("\n", "\r\n"))


    def test_a_file_without_a_message_is_no_false_sum(self):
        """2 and one line of text. 1 would mean: a sum reads false. The other files are still checked."""
        with tempfile.TemporaryDirectory() as folder:
            good, missing, other = (Path(folder) / name for name in ("good.txt", "missing.txt", "cp1255.txt"))
            good.write_bytes(HEBREW.encode("utf-8"))
            other.write_bytes(HEBREW.encode("cp1255"))
            for arguments, words in (
                (["check", missing, good], "missing.txt: No such file"),
                (["check", other, good], "cp1255.txt: not a text file in UTF-8"),
                (["repair", missing], "missing.txt: No such file"),
                (["repair", other], "cp1255.txt: not a text file in UTF-8"),
                (["repair", good, "--out", Path(folder) / "no" / "out.txt"], "out.txt: No such file"),
                (["demo", "--out", Path(folder) / "no" / "page.html"], "page.html: No such file"),
            ):
                out, err = Output(), Output()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.assertEqual(main([str(argument) for argument in arguments]), 2)
                self.assertIn(words, err.getvalue())
                self.assertEqual(err.getvalue().count("\n"), 1)
                self.assertEqual("13 = 3 - 16" in out.getvalue(), arguments[0] == "check")

    def test_a_repaired_file_keeps_its_line_ends(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "message.txt", Path(folder) / "repaired.txt"
            for ends in (b"\n", b"\r\n"):
                source.write_bytes(HEBREW.encode("utf-8").replace(b"\n", ends) * 2)
                self.assertEqual(main(["repair", str(source), "--out", str(target)]), 0)
                repaired = target.read_bytes()
                for sign in ("\u200e", "\u200f", "\u2066", "\u2069"):
                    repaired = repaired.replace(sign.encode("utf-8"), b"")
                self.assertEqual(repaired, source.read_bytes())
                self.assertNotEqual(target.read_bytes(), source.read_bytes())


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = runs.load()[:2]
        cls.records[0]["messages"]["2"] = "</script><b>\U0001f34e " + HEBREW
        with contextlib.redirect_stdout(io.StringIO()):
            cls.page = demo.build(cls.records)
        cls.data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', cls.page, re.S)[1])

    def test_a_message_cannot_leave_its_place_in_the_page(self):
        """setUpClass has put </script> into the second message. Unescaped, it would end the data too early."""
        self.assertTrue(any(message["text"].startswith("</script><b>") for message in self.data["messages"]))

    def test_every_sum_is_found_where_a_browser_counts_it(self):
        found = 0
        for message in self.data["messages"]:
            for text, sums in ((message["text"], message["sums"]), (message["repaired"], message["sums_repaired"])):
                for sum_ in sums:
                    units = text.split("\n")[sum_["line"]].encode("utf-16-le")  # JavaScript counts like this
                    piece = units[2 * sum_["at"] : 2 * (sum_["at"] + sum_["size"])].decode("utf-16-le")
                    self.assertEqual("".join(char for char in piece if char not in demo.equations.MARKS), sum_["sent"])
                    found += 1
        self.assertGreater(found, 20)

    def test_what_the_page_says_about_a_sum(self):
        first = self.data["messages"][next(k for k, m in enumerate(self.data["messages"]) if "\U0001f34e" in m["text"])]
        (sum_,) = first["sums"]
        self.assertEqual((sum_["sent"], sum_["swap"]), ("16 - 3 = 13", True))
        self.assertEqual((set(sum_["true"].values()), set(sum_["rtl"].values())), ({False}, {0}))  # its first letter is an s
        for message in self.data["messages"]:
            for kind in screen.SCREENS:
                self.assertEqual([s["true"][kind] for s in message["sums"]], [r.shown_true for r in screen.read_sums(message["text"], kind)])
        self.assertEqual(demo._visible_order(screen.paint("\u05d0 16 - 3", "chat")[0]), "3-16\u05d0")
        self.assertEqual(demo._visible_order(screen.paint("e\u0301\u200e 1", "ltr")[0]), "e1")  # nothing of its own to see

    def test_the_page_knows_each_kind_of_screen(self):
        """These orders are what the page compares with the browser."""
        orders = {kind: [message["painted"][kind] for message in self.data["messages"]] for kind in screen.SCREENS}
        self.assertNotEqual(orders["chat"], orders["ltr"])
        self.assertNotEqual(orders["line"], orders["ltr"])
        for message in self.data["messages"]:
            lines = message["text"].split("\n")
            for kind in screen.SCREENS:
                self.assertEqual(message["painted"][kind], [demo._visible_order(line) for line in screen.paint(message["text"], kind)])
                self.assertEqual([s["rtl"][kind] for s in message["sums"]], [screen.directions(lines, kind)[s["line"]] for s in message["sums"]])

    def test_the_page_opens_with_a_false_subtraction(self):
        first = self.data["messages"][self.data["first"]]
        self.assertTrue(any("-" in s["sent"] and s["true"]["chat"] is False for s in first["sums"]))
        self.assertNotEqual(self.data["first"], 0)

    def test_a_copy_without_the_records_says_so(self):
        with self.assertRaises(SystemExit) as stop:
            demo.build([])
        self.assertIn("No saved runs", str(stop.exception))

    def test_the_page_loads_nothing_from_outside(self):
        self.assertNotRegex(self.page, r"(src|href)=[\"']?(https?:)?//|@import|fetch\(")


if __name__ == "__main__":
    unittest.main()
