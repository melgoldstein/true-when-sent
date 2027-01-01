"""The saved runs of the experiment. Which ones count? See experiment/PLAN.md."""

from __future__ import annotations

import json
import re
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent / "experiment"
PLANNED = (1, 2, 3, 4, 5)
LAST_SET = (6,)  # opened when the counting seemed finished; later a review corrected the rule below, see PLAN.md
SETS_OF_REPAIR = (7, 8)  # not in the main numbers; each was opened after a version of the repair was committed
OUTSIDE = re.compile(r"<outside>|\$\{?(?:env:)?(?:TE?MP|TMPDIR)\b|(?<![\w<>/.])/tmp/|mktemp")  # <outside>: any other folder there


def left_its_folder(run: dict) -> bool:
    """The rule of PLAN.md: such a run does not count, also if it only kept a helper script in a temporary folder."""
    return any(OUTSIDE.search(json.dumps(step["input"])) for step in run["steps"] if "tool" in step)


def load(blocks: tuple[int, ...] = PLANNED + LAST_SET, also_not_counted: bool = False) -> list[dict]:
    """Runs that do not count are kept in a folder of their own."""
    folders = ["runs", "not-counted"][: 1 + also_not_counted]
    files = [path for name in folders for path in sorted((HOME / name).glob("r*.json"), key=lambda path: int(path.stem[1:]))]
    records = [json.loads(path.read_text(encoding="utf-8")) for path in files]
    return [run for run in records if run["block"] in blocks]
