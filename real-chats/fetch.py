"""Take the Hebrew and Persian chats out of WildChat-4.8M: python real-chats/fetch.py FOLDER [FIRST LAST]

Needs `pip install pyarrow`. The dataset has 86 files (0 to 85) of about 0.3 to 0.5 GB. Each one is downloaded, read
and deleted again; only the chats in the two languages stay in FOLDER. No account is needed.
"""

import json
import sys
import urllib.request
from pathlib import Path

import pyarrow.parquet as parquet

REVISION = "c827c6df8fcf008219ffaffa4d1dd77491099367"
URL = "https://huggingface.co/datasets/allenai/WildChat-4.8M/resolve/{}/data/train-{:05d}-of-00086.parquet"
COLUMNS = ["conversation_hash", "model", "language", "conversation.list.element.role", "conversation.list.element.content"]


def main(folder: str, first: str = "0", last: str = "85") -> None:
    home = Path(folder)
    home.mkdir(parents=True, exist_ok=True)
    for number in range(int(first), int(last) + 1):
        out = home / f"{number:05d}.jsonl"
        if out.exists():
            continue
        part = home / f"{number:05d}.parquet"
        urllib.request.urlretrieve(URL.format(REVISION, number), part)
        chats, all_chats = select(part)
        out.write_text("".join(json.dumps(chat, ensure_ascii=False) + "\n" for chat in chats), encoding="utf-8")
        part.unlink()
        print(f"file {number}: {all_chats} chats, {len(chats)} in Hebrew or Persian", flush=True)


def select(path: Path) -> tuple[list[dict], int]:
    chats = []
    with parquet.ParquetFile(path) as file:
        for group in range(file.metadata.num_row_groups):
            languages = file.read_row_group(group, columns=["language"]).column(0).to_pylist()
            wanted = [i for i, language in enumerate(languages) if language in ("Hebrew", "Persian")]
            if wanted:
                chats += file.read_row_group(group, columns=COLUMNS).take(wanted).to_pylist()
        return chats, file.metadata.num_rows


if __name__ == "__main__":
    main(*sys.argv[1:])
