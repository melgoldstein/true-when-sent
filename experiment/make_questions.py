"""Choose the school questions by a fixed rule and write questions.json.

Rule: take the test part of GSM8K (1,319 questions), sort by the SHA-256 of the question text, throw away the
first 10 (used up in a first try), and cut the next 80 into 8 blocks of 10. Blocks 6 to 8 were added later as new
last sets, see PLAN.md.
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl"


def main() -> None:
    raw = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urllib.request.urlopen(URL).read()
    questions = [json.loads(line)["question"] for line in raw.decode("utf-8").splitlines()]
    questions.sort(key=lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest())
    blocks = {str(k): questions[10 * k : 10 * k + 10] for k in range(1, 9)}
    text = json.dumps(blocks, ensure_ascii=False, indent=1) + "\n"
    Path(__file__).with_name("questions.json").write_text(text, encoding="utf-8", newline="\n")
    print(len(questions), "questions,", len(blocks), "blocks of 10")


if __name__ == "__main__":
    main()
