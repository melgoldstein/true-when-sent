"""Are the saved runs complete and clean, and does the README say what they say?"""

import contextlib
import io
import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

from true_when_sent import bidi, demo, runs, screen

HOME = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HOME / "experiment"), str(HOME / "real-chats")]
import count  # noqa: E402
import recalculate  # noqa: E402

README = (HOME / "README.md").read_text(encoding="utf-8")
DETAILS = (HOME / "experiment" / "README.md").read_text(encoding="utf-8")
RESULTS = json.loads((HOME / "experiment" / "results.json").read_text(encoding="utf-8"))
REAL = json.loads((HOME / "real-chats" / "results.json").read_text(encoding="utf-8"))
BROWSER = json.loads((HOME / "experiment" / "browser.json").read_text(encoding="utf-8"))
FAST = "TRUE_WHEN_SENT_FAST" in os.environ


class Records(unittest.TestCase):
    def test_every_cell_of_the_plan_has_a_run(self):
        planned = {(m, l, w, b) for m in demo.MODELS for l in ("Hebrew", "Persian") for w in ("plain", "warned") for b in range(1, 7)}
        found = [(run["model"], run["language"], run["wording"], run["block"]) for run in runs.load(also_not_counted=True)]
        self.assertEqual(set(found), planned)
        for cell in planned:
            self.assertLessEqual(found.count(cell), 3, cell)  # one run and at most two repeats

    def test_the_rule_decides_which_runs_count(self):
        """A run that left its folder does not count, also if it only kept a script in a temporary folder."""
        for run in runs.load(also_not_counted=True):
            counted = (runs.HOME / "runs" / f"{run['run']}.json").exists()
            self.assertNotEqual(runs.left_its_folder(run), counted, run["run"])
        for command in ("cat > /tmp/a.py", 'python "$TEMP/a.py"', "ls ${TMPDIR}", "echo 1 > $env:TEMP\\a.txt", "cat <outside>/a.txt", "mktemp"):
            self.assertTrue(runs.left_its_folder({"steps": [{"tool": "Bash", "input": {"command": command}}]}), command)
        for command in ("cat > <folder>/tmp/a.py", "python answers.py", "echo $TEMPERATURE"):
            self.assertFalse(runs.left_its_folder({"steps": [{"tool": "Bash", "input": {"command": command}}]}), command)

    def test_the_results_come_from_the_messages(self):
        """The main numbers once more, straight from the saved messages."""
        self.assertEqual({run["block"] for run in runs.load(runs.PLANNED)}, {1, 2, 3, 4, 5})
        self.assertEqual({run["block"] for run in runs.load(runs.LAST_SET)}, {6})
        for part, blocks in (("planned blocks 1 to 5", runs.PLANNED), ("last set, block 6", runs.LAST_SET)):
            for wording in ("plain", "warned"):
                again = recalculate.count([run for run in runs.load(blocks) if run["wording"] == wording])
                saved = RESULTS[wording][part]["all"]
                self.assertEqual(again, {name: saved[name] for name in again})

    @unittest.skipIf(FAST, "takes ten seconds")
    def test_every_saved_number_comes_from_the_messages(self):
        """The two scripts write the files that are in the repository, not one sign else."""
        for script, saved in ((recalculate, HOME / "experiment" / "results.json"), (count, HOME / "real-chats" / "results.json")):
            before = saved.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(sys, "argv", ["script"]):
                script.main()
            self.assertEqual(json.loads(saved.read_bytes()), json.loads(before))

    def test_words_for_signs(self):
        """The Hebrew words for "divided" and "the parts" contain the letters of "divided by", but do not count."""
        for text, wanted in {"8 \u05d7\u05dc\u05e7\u05d9 2": True, "\u05de\u05d7\u05dc\u05e7\u05d9\u05dd 8": False, "\u05d4\u05d7\u05dc\u05e7\u05d9\u05dd": False,
                             "\u06f8 \u0645\u0646\u0647\u0627\u06cc \u06f2": True}.items():  # fmt: skip
            self.assertEqual(bool(recalculate.SIGN_WORDS.search(text)), wanted, ascii(text))

    def test_every_run_has_its_task_and_ten_messages(self):
        tasks = json.loads((runs.HOME / "tasks.json").read_text(encoding="utf-8"))
        for run in runs.load(also_not_counted=True):
            self.assertEqual(list(run["messages"]), [str(k) for k in range(1, 11)], run["run"])
            self.assertIn(tasks[f"{run['language']} {run['wording']}"], run["task"], run["run"])

    def test_no_folder_or_address_is_left(self):
        private = re.compile(r"[A-Za-z]:[\\/]+Users|/c/Users|/home/|[\w.+-]+@[\w-]+\.\w+")
        for path in runs.HOME.rglob("*.json"):
            self.assertIsNone(private.search(path.read_text(encoding="utf-8")), path.name)


PLANNED, LAST, ALSO = "planned blocks 1 to 5", "last set, block 6", ", also runs that left their folder"
FIRST = "planned blocks 1 to 5, first tries only, also runs that left their folder"
TURNED, MOVED = "calculations in another order", "messages with moved words"


def row_of(text: str, start: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(start)).replace("*", "")


class Readme(unittest.TestCase):
    """README is the first page, DETAILS is experiment/README.md. The numbers come from the saved results."""

    def says(self, text: str, *sentences: str) -> None:
        for sentence in sentences:
            self.assertIn(sentence, text)

    def test_first_table(self):
        with_sum, false = "answers with a test sum", "answers with a false one"
        cells = [f"{REAL[kind][false]} of {REAL[kind][with_sum]}" for kind in ("chat", "ltr")]
        self.assertEqual(row_of(README, "| ChatGPT"), f"| ChatGPT, real chats from 2023 to 2025 | {cells[0]} | {cells[1]} |")
        self.says(README, f"the smaller number, {cells[1]}")
        with_sum, false = "messages with a test sum", "messages with a false one"
        for model in demo.MODELS:
            row, every = (RESULTS["plain"][part][model] for part in (PLANNED, PLANNED + ALSO))
            also = f" (all {every['runs']} runs: {every[false]} of {every[with_sum]})" * (every["runs"] > row["runs"])
            ltr = row["other screens"]["ltr"][false]
            self.assertEqual(row_of(README, f"| Claude {model}"),
                f"| Claude {model}, {row['runs']} fresh runs{also} | {row[false]} of {row[with_sum]} | {ltr} of {row[with_sum]} |")  # fmt: skip

    def test_main_number(self):
        plain, warned = (RESULTS[wording][PLANNED]["all"] for wording in ("plain", "warned"))
        for text in (README, DETAILS):
            self.says(text, f"{plain['false']} of {plain['sums']}", f"{plain['percent false']}%** (95% interval {{}} to {{}})".format(*plain["interval"]))
            self.says(text, f"{warned['false']} of {warned['sums']} = **{warned['percent false']}%** ({{}} to {{}})".format(*warned["interval"]))
        first, every = ([RESULTS[wording][part]["all"] for wording in ("plain", "warned")] for part in (FIRST, PLANNED + ALSO))
        would_be = ["**{}%** ({} to {})".format(row["percent false"], *row["interval"]) for row in first]
        self.says(README, f"would be {would_be[0]}, and with the warning {would_be[1]}")
        self.says(DETAILS, "Right are {}% and {}%".format(*(row["percent false"] for row in first)))
        cells = [f"{row['false']} of {row['sums']} = {row['percent false']}% ({{}} to {{}})".format(*row["interval"]) for row in (plain, warned, *first, *every)]
        self.assertEqual(row_of(DETAILS, "| only runs that count"), f"| only runs that count | {cells[0]} | {cells[1]} |")
        self.assertEqual(row_of(DETAILS, "| the 60 first"), f"| the {sum(row['runs'] for row in first)} first tries | {cells[2]} | {cells[3]} |")
        runs_and_repeats = sum(row["runs"] for row in every)
        self.assertEqual(row_of(DETAILS, "| all 90"), f"| all {runs_and_repeats} runs, repeats included | {cells[4]} | {cells[5]} |")
        self.says(DETAILS, f"{plain['unreadable']} of the {plain['sums']} test sums", f"{REAL['chat']['unreadable']} of the {REAL['test sums']} in the real chats")

    def test_the_first_tries_are_the_planned_runs(self):
        """A run is repeated only because it does not count. So "if all had counted" means one run for each place of the plan."""
        planned = runs.load(runs.PLANNED, also_not_counted=True)
        names = {run["run"]: (run["model"], run["language"], run["wording"], run["block"]) for run in planned}
        first = [names[run["run"]] for run in planned if "repeats" not in run]
        self.assertEqual((len(first), len(set(first))), (60, 60))
        for run in planned:
            if "repeats" in run:  # the same place again, after a run that did not count
                self.assertEqual(names[run["run"]], names[run["repeats"]])
                self.assertTrue((runs.HOME / "not-counted" / f"{run['repeats']}.json").exists(), run["run"])
        for wording in ("plain", "warned"):
            group = [run for run in planned if "repeats" not in run and run["wording"] == wording]
            saved = RESULTS[wording][FIRST]["all"]
            self.assertEqual(recalculate.count(group), {name: saved[name] for name in recalculate.count(group)})
            self.assertEqual({RESULTS[wording][FIRST][model]["runs"] for model in demo.MODELS}, {10})

    def test_runs_that_do_not_count(self):
        everything, counted = runs.load(also_not_counted=True), runs.load()
        left = [run["model"] for run in everything if runs.left_its_folder(run)]
        opus, sonnet = left.count("Opus 5.6"), left.count("Sonnet 5.6")
        self.assertEqual((len(everything), opus + sonnet), (len(counted) + len(left), len(left)))
        self.says(README, f"**Only {len(counted)} of {len(everything)} runs count", f"The other {len(left)}, all by Opus and Sonnet")
        self.says(DETAILS, f"{len(left)} of the {len(everything)} runs did: {opus} of Opus and {sonnet} of Sonnet", f"None of the {len(left)} runs")
        cells = {(run["model"], run["language"], run["wording"], run["block"]) for run in counted}
        empty = {(run["model"], run["language"], run["wording"], run["block"]) for run in everything} - cells
        opus = sum(cell[0] == "Opus 5.6" for cell in empty)
        self.says(DETAILS, f"{len(empty)} of the {len(cells | empty)} combinations", f"{opus} of Opus and {len(empty) - opus} of Sonnet")
        for wording in ("plain", "warned"):  # none of their messages shows a false sum
            for part in (PLANNED, LAST):
                self.assertEqual(RESULTS[wording][part]["all"]["false"], RESULTS[wording][part + ALSO]["all"]["false"])

    def test_table_of_models(self):
        for model, label in [(model, model) for model in demo.MODELS] + [("all", "all three")]:
            cells = []
            for part in (PLANNED, LAST):
                for wording in ("plain", "warned"):
                    row = RESULTS[wording][part][model]
                    share = f" ({100 * row['false'] / row['sums']:.0f}%)" if row["false"] else ""
                    cells.append(f"{row['false']} of {row['sums']}{share}" if row["runs"] else "no run counts")
            self.assertEqual(row_of(DETAILS.replace("*", ""), f"| {label} |"), f"| {label} | {' | '.join(cells)} |")
        haiku, sonnet = (RESULTS["plain"][PLANNED][model]["interval"] for model in ("Haiku 5.5", "Sonnet 5.6"))
        self.says(DETAILS, "for Haiku is {} to {} in the plain task".format(*haiku), "for Sonnet {:.0f} to {}".format(*sonnet))

    def test_what_the_warning_changes(self):
        for language in ("Hebrew", "Persian"):
            plain, warned = (RESULTS[wording][PLANNED][f"Haiku 5.5, {language}"] for wording in ("plain", "warned"))
            false = [row["messages with a false one"] for row in (plain, warned)]
            self.assertEqual((plain["messages"], warned["messages"], plain["runs"], warned["runs"]), (50, 50, 5, 5))
            self.says(README, f"from {false[0]} to {false[1]} of 50")
            self.assertEqual(row_of(DETAILS, f"| {language} |"), f"| {language} | {false[0]} of 50, then {false[1]} of 50 "
                f"| {plain['false']} of {plain['sums']}, then {warned['false']} of {warned['sums']} |")  # fmt: skip
        row = RESULTS["warned"][PLANNED]["Haiku 5.5"]
        self.says(README, f"turned as before ({row['false']} of {row['sums']})")

    def test_what_the_models_did_by_themselves(self):
        did = {wording: RESULTS[wording]["all runs: what the models did by themselves"] for wording in ("plain", "warned")}
        opus, sonnet, haiku = (did["plain"][model] for model in demo.MODELS)
        signs = "of these with invisible signs"
        self.assertEqual(opus[signs], opus["messages with a test sum"])
        self.says(README, f"all {opus[signs]} messages of Opus", f"{sonnet[signs]} of {sonnet['messages with a test sum']} of Sonnet")
        self.assertEqual({row["of these with a false sum"] for rows in did.values() for row in rows.values()}, {0})
        self.assertEqual(haiku[signs], 0)
        words = [did[wording]["Haiku 5.5"]["messages with a word such as minus"] for wording in ("warned", "plain")]
        alone = [did[wording]["Haiku 5.5"]["of these without a calculation with signs"] for wording in ("warned", "plain")]
        self.says(DETAILS, f"With the warning {words[0]} of the {haiku['messages']} messages of Haiku in blocks 1 to 6",
                  f"and {alone[0]} of these hold no calculation with signs any more. Without the warning it was {words[1]} and {alone[1]}.")  # fmt: skip
        rest = sonnet["messages with a test sum"] - sonnet[signs]
        bare = [run["run"] for run in runs.load(also_not_counted=True) if (run["model"], run["wording"]) == ("Sonnet 5.6", "plain")
                for m in run["messages"].values() if recalculate.test_sums(m, "chat") and not any(mark in m for mark in screen.MARKS)]  # fmt: skip
        self.assertEqual((len(bare), len(set(bare))), (rest, 1))
        self.assertEqual(rest, RESULTS["plain"][PLANNED + ALSO]["Sonnet 5.6"]["messages with a false one"])
        self.says(README, f"The other {rest} come from one single run, and all {rest} show a false sum")
        self.says(DETAILS, f"The {RESULTS['plain'][PLANNED]['Sonnet 5.6']['false']} false sums of Sonnet come from one single run")

    def test_kinds_of_screens(self):
        row = RESULTS["plain"][PLANNED]["all"]
        false = {"chat": row["false"]} | {kind: row["other screens"][kind]["false"] for kind in ("line", "ltr")}
        for kind, number in false.items():
            self.assertTrue(row_of(README, f"| `{kind}` |").endswith(f"| {number} of {row['sums']} |"), kind)
        words = RESULTS["plain"]["planned blocks: false sums after words and an equals sign"]
        self.says(DETAILS, f"{words['sums']} of the {row['false']} false sums stand behind a word and an equals sign")
        hebrew, persian = (words[f"messages without another false sum: Haiku 5.5, {language}"] for language in ("Hebrew", "Persian"))
        false = RESULTS["plain"][PLANNED]["Haiku 5.5"]["messages with a false one"]
        self.says(README, f"In {hebrew + persian} of the {false} messages of Haiku")
        self.says(DETAILS, f"In {hebrew + persian} of the {false} messages of Haiku in the first table ({persian} of them Persian)")

    def test_the_table_of_repairs_counts_every_calculation(self):
        """Not only the sums that are exactly true: 100 / 3 = 33.33 must stand as it was sent too."""
        hebrew = "\u05e9\u05dc\u05d5\u05dd"
        run = {"messages": {"1": f"{hebrew} 100 / 3 = 33.33\n{hebrew} 16 - 3 = 13"}}
        rows = recalculate.compare_repairs([run])
        self.assertEqual([rows[name]["chat"][TURNED] for name in ("no repair", "this program")], [2, 0])

    def test_invisible_signs_do_not_hide_the_words_before_a_sum(self):
        run = {"run": "x", "model": "m", "language": "l", "messages": {"1": "\u05e9\u05dc\u05d5\u05dd = \u200f16 - 3 = 13"}}
        self.assertEqual(recalculate.after_words([run])["sums"], 1)

    def test_table_of_repairs(self):
        messages = 10 * len(runs.load())
        self.says(README, f"| {messages} messages |", f"![One square for each of {messages} messages.", f"up to {len(screen.CANDIDATES)} ways")
        names = {"no repair": "no repair", "U+200E before every sum": "U+200E before each one", "this program": "this program",
                 "U+2066 and U+2069 around every sum": "U+2066 and U+2069 around each one"}  # fmt: skip
        for name, label in names.items():
            row = RESULTS["repairs"][name]
            turned, moved = (" / ".join(str(row[kind][what]) for kind in ("chat", "line", "ltr")) for what in (TURNED, MOVED))
            cells = f"| {turned} | | |" if name == "no repair" else f"| {turned} | {moved} | {row['signs added']:,} |"
            self.assertEqual(row_of(README, f"| {label} |"), f"| {label} {cells}")

    def test_last_sets(self):
        plain, warned = (RESULTS[wording][LAST]["all"] for wording in ("plain", "warned"))
        self.says(DETAILS, f"{plain['false']} of {plain['sums']} test sums read false, with the warning {warned['false']} of {warned['sums']}")
        haiku = [recalculate.count([run])["sums"] for run in runs.load(runs.LAST_SET) if (run["model"], run["wording"]) == ("Haiku 5.5", "warned")]
        self.assertEqual(sorted(haiku), [0, RESULTS["warned"][LAST]["Haiku 5.5"]["sums"]])
        self.says(DETAILS, f"All {max(haiku)} test sums of Haiku with the warning come from one run")
        for block in runs.SETS_OF_REPAIR:
            rows, group, seen = RESULTS[f"repairs, block {block}"], runs.load((block,)), BROWSER[f"block {block}"]
            self.assertEqual([(run["model"], run["block"]) for run in group], [("Haiku 5.5", block)] * 4)
            for kind in screen.SCREENS:
                self.assertEqual(rows["this program"][kind], {TURNED: 0, MOVED: 0})
            self.assertEqual((seen["lines"], seen["sums"]), (seen["same"], seen["healed"]))
            self.says(DETAILS, f"{rows['no repair']['chat'][TURNED]} calculations were in another order in a web chat")
            self.says(DETAILS, f"{seen['same']:,} of {seen['lines']:,} lines")
        usual = rows["U+2066 and U+2069 around every sum"]  # of the newest set
        self.says(README, f"In its {10 * len(group)} messages {rows['no repair']['chat'][TURNED]} calculations were in another order in a web chat",
                  f"moved words in {usual['chat'][MOVED]} messages in a web chat and in {usual['ltr'][MOVED]} in an app from left to right")  # fmt: skip
        changed = []
        for block, part in ((6, LAST), (7, "block 7"), (8, "block 8")):
            plain, warned = (RESULTS[wording][part]["Haiku 5.5"] for wording in ("plain", "warned"))
            self.assertEqual((plain["runs"], warned["runs"], plain["messages"], warned["messages"]), (2, 2, 20, 20))
            changed.append("{} to {}".format(*(row["messages with a false one"] for row in (plain, warned))))
            self.assertEqual(row_of(DETAILS, f"| block {block} |"), f"| block {block} | {changed[-1].replace(' to ', ' of 20, then ')} of 20 "
                f"| {plain['false']} of {plain['sums']}, then {warned['false']} of {warned['sums']} |")  # fmt: skip
        self.says(README, "from {} of 20 messages. In two later sets it was {} and {} of 20".format(*changed))
        last = RESULTS["warned"][LAST]["all"]
        self.says(DETAILS, f"In the last set, block 6, it was {last['false']} of {last['sums']} |", f"only {last['runs']} runs with the warning count there")

    def test_browser(self):
        self.assertEqual((BROWSER["lines"], BROWSER["sums"]), (BROWSER["same"], BROWSER["healed"]))
        self.says(README, f"**{BROWSER['same']:,} of {BROWSER['lines']:,} lines** agree", BROWSER["browser"][:12])
        self.says(DETAILS, f"{BROWSER['same']:,} of {BROWSER['lines']:,} lines agree", BROWSER["browser"][:12])

    def test_an_example_of_the_difference_between_chromium_and_the_standard(self):
        self.assertEqual([line.read() for line in screen.paint("\u05e9\u05dc\u05d5\u05dd\n16 - 3 = 13", "line")][1], "16 - 3 = 13")
        self.assertEqual(bidi.show("16 - 3 = 13", 1).read(), "13 = 3 - 16")

    def test_real_chats(self):
        self.says(DETAILS, f"{sum(REAL['chats'].values()):,} of them are different chats")
        by_language, false = REAL["answers by language"], REAL["chats with a false one"]
        persian, with_sum = by_language["Persian"]["with a test sum"], REAL["chat"]["answers with a test sum"]
        self.says(README, f"({persian} of {with_sum} answers)")
        self.says(DETAILS, f"{with_sum} answers hold a test sum, {persian} of them are Persian")
        chat, line, ltr = (REAL[kind]["answers with a false one"] for kind in ("chat", "line", "ltr"))
        self.says(DETAILS, f"{chat} show a false one in a web chat, {line} if every line takes its own direction, {ltr} if everything runs")
        for model, name in (("gpt-4.1-mini-2025-04-14", "gpt-4.1-mini"), ("o1-preview-2024-09-12", "o1-preview")):
            row = REAL["by model"][model]
            self.says(DETAILS, f"{row['false']} of {row['test sums']}{' test sums' * (name != 'o1-preview')} of {name}")
        self.says(DETAILS, f"These {chat} answers come from {false['chats']} chats, {false['answers from one chat at most']} of them from one chat")


if __name__ == "__main__":
    unittest.main()
