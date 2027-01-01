"""From a chat in Markdown to the counted sums."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from true_when_sent import visible

HOME = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("count", HOME / "real-chats" / "count.py")
count = importlib.util.module_from_spec(spec)
spec.loader.exec_module(count)

PERSIAN = "\u0646\u062a\u06cc\u062c\u0647"  # "the result"
HIDDEN = "\ufffc"  # stands for code and for formulas that a formula program paints


class Visible(unittest.TestCase):
    def test_what_a_reader_sees_of_markdown(self):
        for markdown, wanted in {
            "**16 - 3 = 13**": ["16 - 3 = 13"],
            "## Step 2\n\n- 5 * 3 = 15\n2. *so* it is": ["Step 2", "5 * 3 = 15", "so it is"],
            "| 6 / 2 = 3 | yes |\n> quote": ["6 / 2 = 3", "yes", "quote"],
            "```\n5 - 3 = 2\n```\nend": [HIDDEN, "end"],
            "```\n5 - 3 = 2": [HIDDEN],  # a code block that is never closed
            "`5 - 3 = 2` or \\(5 - 3 = 2\\) or $$5 - 3$$ or \\[5\\] or $x_1 = 5 - 3$": [" or ".join([HIDDEN] * 5)],
            "it costs $5 and $3": ["it costs $5 and $3"],
            "[site](https://example.com) a<br>b <b>c</b> 1 &lt; 2": ["site a", "b c 1 < 2"],
        }.items():
            self.assertEqual(visible.lines(markdown), wanted, markdown)


class Count(unittest.TestCase):
    def test_every_answer_counts_once(self):
        answer = {"role": "assistant", "content": f"{PERSIAN} 16 - 3 = 13"}
        others = [{"role": "user", "content": f"{PERSIAN} 9 - 3 = 6"}, {"role": "assistant", "content": "In English: 16 - 3 = 13"},
                  {"role": "assistant", "content": None}, {"role": "assistant", "content": f"{PERSIAN} 3 + 5 = 8"}]  # fmt: skip
        chats = [("a", [answer]), ("a", [answer]), ("b", [answer, *others])]
        rows = [{"conversation_hash": name, "language": "Persian", "model": "m", "conversation": turns} for name, turns in chats]
        with tempfile.TemporaryDirectory() as folder:
            text = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n"
            (Path(folder) / "part.jsonl").write_text(text, encoding="utf-8", newline="\n")
            data = count.read(Path(folder))
        self.assertEqual((data["chats"], data["answers"]), ({"Persian": 2}, {"Persian": 2}))
        self.assertEqual([(sum_["hash"], sum_["sent"], sum_["chat"]) for sum_ in data["sums"]],
                         [("a", "16 - 3 = 13", "13 = 3 - 16"), ("b", "3 + 5 = 8", "8 = 5 + 3")])  # fmt: skip
        result = count.summary(data)
        self.assertEqual((result["true sums"], result["test sums"], result["chat"]["false"]), (2, 1, 1))
        self.assertEqual(result["chat"]["answers with a false one"], 1)


if __name__ == "__main__":
    unittest.main()
