"""Count the sums in the answers of real chats: python real-chats/count.py [FOLDER]

With the FOLDER of fetch.py it reads the chats and writes sums.json (no chat text, only the sums and the hash of the
chat). Without a folder it only recalculates the numbers from sums.json. Both ways write results.json.
"""

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from true_when_sent import bidi, equations, screen, visible  # noqa: E402


def read(folder: Path) -> dict:
    """Every different answer once. A user who repeats a question can get the same chat twice in the dataset.

    The dataset names one language for a whole chat, so an answer counts only if it holds Hebrew or Persian letters.
    """
    chats, answers, sums, seen_chats, seen_answers = Counter(), Counter(), [], set(), set()
    for path in sorted(folder.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").rstrip("\n").split("\n"):  # splitlines() would cut inside chats
            chat = json.loads(line)
            if chat["conversation_hash"] in seen_chats:
                continue
            seen_chats.add(chat["conversation_hash"])
            chats[chat["language"]] += 1
            for turn, message in enumerate(chat["conversation"]):
                text = message["content"] or ""
                if message["role"] != "assistant" or text in seen_answers or not _runs_right_to_left(text):
                    continue
                seen_answers.add(text)
                answers[chat["language"]] += 1
                if "=" in text:
                    sums += _sums(chat, turn, "\n".join(visible.lines(text)))
    return {"chats": chats, "answers": answers, "sums": sums}


def _runs_right_to_left(text: str) -> bool:
    return any(bidi.bidi_class(char) in ("R", "AL") for char in text)


def _sums(chat: dict, turn: int, text: str) -> list[dict]:
    readings = [screen.read_sums(text, kind) for kind in screen.SCREENS]
    who = {"hash": chat["conversation_hash"], "turn": turn, "model": chat["model"], "language": chat["language"]}
    return [
        who | {"sent": same[0].sent, **{kind: r.shown for kind, r in zip(screen.SCREENS, same)}}
        for same in zip(*readings)
    ]


def summary(data: dict) -> dict:
    """Test sums have a minus or a division sign: only there can arithmetic see a swap."""
    test_sums = [s for s in data["sums"] if any(char in equations.MINUS + equations.DIVIDE for char in s["sent"])]
    result = {"chats": data["chats"], "answers": data["answers"], "true sums": len(data["sums"]), "test sums": len(test_sums)}
    for kind in screen.SCREENS:
        truths = [(s["hash"], s["turn"], equations.is_true(s[kind])) for s in test_sums]
        result[kind] = {
            "false": sum(true is False for *_, true in truths),
            "unreadable": sum(true is None for *_, true in truths),
            "answers with a test sum": len({(hash_, turn) for hash_, turn, _ in truths}),
            "answers with a false one": len({(hash_, turn) for hash_, turn, true in truths if true is False}),
        }
    false_answers = {(s["language"], s["hash"], s["turn"]) for s in test_sums if equations.is_true(s["chat"]) is False}
    result["answers by language"] = {
        language: {
            "with a test sum": len({(s["hash"], s["turn"]) for s in test_sums if s["language"] == language}),
            "with a false one": sum(answer[0] == language for answer in false_answers),
        }
        for language in ("Persian", "Hebrew")
    }
    per_chat = Counter(hash_ for _, hash_, _ in false_answers)
    result["chats with a false one"] = {"chats": len(per_chat), "answers from one chat at most": max(per_chat.values())}
    by_model = Counter(s["model"] for s in test_sums)
    false = Counter(s["model"] for s in test_sums if equations.is_true(s["chat"]) is False)
    result["by model"] = {model: {"test sums": n, "false": false[model]} for model, n in by_model.most_common()}
    return result


def main() -> None:
    store = HERE / "sums.json"
    if len(sys.argv) > 1:
        write(store, read(Path(sys.argv[1])))
    result = summary(json.loads(store.read_text(encoding="utf-8")))
    write(HERE / "results.json", result)
    print(json.dumps(result, indent=1))


def write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
