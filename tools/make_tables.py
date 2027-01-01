"""Build true_when_sent/unicode_tables.json from Unicode's own files (kept in tests/unicode). A test compares the two."""

import json
import lzma
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UCD = ROOT / "tests" / "unicode"
TABLES = ROOT / "true_when_sent" / "unicode_tables.json"
LONG = {
    "Left_To_Right": "L", "Right_To_Left": "R", "Arabic_Letter": "AL",
    "European_Terminator": "ET", "Boundary_Neutral": "BN",
}  # fmt: skip


def ranges(text: str, pattern: str):
    for first, last, value in re.findall(pattern, text, re.M):
        yield int(first, 16), int(last or first, 16), value


def build() -> str:
    text = lzma.decompress((UCD / "DerivedBidiClass.txt.xz").read_bytes()).decode("utf-8")
    classes = ["L"] * 0x110000
    for first, last, value in ranges(text, r"^# @missing: ([0-9A-F]+)\.\.([0-9A-F]+); (\w+)"):
        classes[first : last + 1] = [LONG[value]] * (last + 1 - first)
    for first, last, value in ranges(text, r"^([0-9A-F]+)(?:\.\.([0-9A-F]+))?\s*; (\w+)"):
        classes[first : last + 1] = [value] * (last + 1 - first)
    starts = [i for i in range(len(classes)) if i == 0 or classes[i] != classes[i - 1]]
    brackets = re.findall(r"^([0-9A-F]+); ([0-9A-F]+); o", (UCD / "BidiBrackets.txt").read_text("utf-8"), re.M)
    mirror = re.findall(r"^([0-9A-F]+); ([0-9A-F]+) #", (UCD / "BidiMirroring.txt").read_text("utf-8"), re.M)
    tables = {
        "source": "Unicode 17.0.0: DerivedBidiClass.txt, BidiBrackets.txt, BidiMirroring.txt",
        "class_starts": starts,
        "classes": [classes[i] for i in starts],
        "brackets": dict(brackets),
        "mirror": dict(mirror),
    }
    return json.dumps(tables, separators=(",", ":")) + "\n"


if __name__ == "__main__":
    TABLES.write_text(build(), encoding="ascii", newline="\n")
