"""python -m true_when_sent demo | check FILE... | repair FILE"""

from __future__ import annotations

import argparse
import sys
import tempfile
import webbrowser
from collections.abc import Callable
from pathlib import Path

from true_when_sent import demo, equations, screen


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="true_when_sent", description="Does a true sum still read true on the screen?")
    commands = parser.add_subparsers(dest="command", required=True)
    page = commands.add_parser("demo", help="open the page with all recorded messages")
    page.add_argument("--out", type=Path, help="write the page to this file and do not open it")
    check = commands.add_parser("check", help="list the formulas of a message that the screen shows in another order")
    check.add_argument("files", nargs="+", type=Path, help="text files in UTF-8, one message each")
    check.add_argument("--screen", choices=screen.SCREENS, default="chat")
    repair = commands.add_parser("repair", help="print the message with invisible signs that keep its sums in order")
    repair.add_argument("file", type=Path)
    repair.add_argument("--out", type=Path, help="write the message to this file (Windows PowerShell damages it behind a >)")
    options = parser.parse_args(arguments)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", newline="\n")

    if options.command == "demo":
        return _or_message(_demo, options.out)
    if options.command == "repair":
        return _or_message(_repair, options.file, options.out)
    return max(_or_message(_check, path, options.screen) for path in options.files)


def _or_message(command: Callable, path: Path | None, *options: object) -> int:
    """2 and one line of explanation when there is no result: never a traceback, never the code of a false sum."""
    try:
        return command(path, *options)
    except UnicodeDecodeError:
        print(f"{path}: not a text file in UTF-8", file=sys.stderr)
    except OSError as problem:
        print(f"{problem.filename or path}: {problem.strerror}", file=sys.stderr)
    except screen.RepairFailed as problem:
        print(f"{path}: {problem}", file=sys.stderr)
    return 2


def _demo(out: Path | None) -> int:
    target = out or Path(tempfile.mkdtemp(prefix="true-when-sent-")) / "demo.html"
    target.touch()  # a wrong folder should not cost ten seconds
    target.write_text(demo.build(), encoding="utf-8", newline="\n")
    print(f"page written: {target}")
    if out is None and not webbrowser.open(target.as_uri()):
        print("no browser found, please open the file yourself")
    return 0


def _repair(path: Path, out: Path | None) -> int:
    """When a message cannot be repaired, nothing is written that somebody could send by mistake."""
    repaired = screen.repair(_read(path))
    if b"\r\n" in path.read_bytes():
        repaired = repaired.replace("\n", "\r\n")
    if out:
        out.write_bytes(repaired.encode("utf-8"))
    else:
        sys.stdout.write(repaired)
    return 0


def _check(path: Path, kind: str) -> int:
    """0: every formula stands on the screen as it was sent, 1: at least one does not."""
    total, turned = screen.turned_formulas(_read(path), kind)
    for reading in turned:
        verdict = {True: "still true", False: "false", None: "not readable"}[reading.shown_true]
        verdict = verdict if equations.is_true(reading.sent) else "another order"
        print(f"{path}:{reading.line + 1}: sent {reading.sent}   on the screen {reading.shown}   {verdict}")
    print(f"{path}: {total} formula{'s' * (total != 1)}, {len(turned)} in another order")
    return int(bool(turned))


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


if __name__ == "__main__":
    sys.exit(main())
