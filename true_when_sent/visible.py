"""From the Markdown of a chat answer to the lines that a reader sees."""

from __future__ import annotations

import html
import re

_HIDDEN = [
    r"```.*?(?:```|\Z)",  # code has its own box, painted from left to right
    r"`[^`\n]*`",
    r"\$\$.*?\$\$",  # formulas are painted by a formula program, not by the text rules
    r"\\\[.*?\\\]",
    r"\\\(.*?\\\)",
    r"(?<![\\$\d])\$(?!\s)[^$\n]*[\\^_{][^$\n]*\$",
]


def lines(markdown: str) -> list[str]:
    """Code and formulas are left out, signs such as ** and # are removed, table cells stand alone."""
    text = re.sub("|".join(_HIDDEN), "\ufffc", markdown, flags=re.S)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = html.unescape(re.sub(r"</?[a-zA-Z][^>\n]*>", "", text))
    result = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:>\s*)*(?:#{1,6}\s+|[-*+\u2022]\s+|\d{1,3}[.)]\s+)*", "", line)
        line = re.sub(r"!?\[([^\]\n]*)\]\([^)\n]*\)", r"\1", line)
        line = re.sub(r"(\*\*|__|~~)(?=\S)(.+?)(?<=\S)\1", r"\2", line)
        line = re.sub(r"(?<![\w*])([*_])(?=\S)([^*_\n]+?)(?<=\S)\1(?![\w*])", r"\2", line)
        cells = line.strip().strip("|").split("|") if line.strip().startswith("|") else [line]
        result += [cell.strip() for cell in cells if cell.strip()]
    return result
