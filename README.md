# true-when-sent

**An AI answers in Hebrew: 600 − 200 = 400. The reader's screen shows 400 = 200 − 600.**

![Animation of one real line. The numbers and signs move from the order in which they were sent to the places where the screen paints them, and the true sum becomes a false one.](docs/swap.svg)

The text in your log is right, so no test notices it. Hebrew and Persian run from right to left, but sums run from left to right. Every screen mixes the two by one rule of Unicode, and this rule turns many sums round. This project counts how often that happens to answers of real AI models. The judge is arithmetic: the sum was true when it was sent. Is it still true on the screen?

| Answers that hold a true sum with a minus or a division | show a false sum in a web chat | the same in an app that paints all text from left to right |
| --- | ---: | ---: |
| ChatGPT, real chats from 2023 to 2025 | **73 of 98** | 35 of 98 |
| Claude Haiku 5.5, 10 fresh runs | **69 of 75** | 55 of 75 |
| Claude Sonnet 5.6, 6 fresh runs (all 14 runs: 7 of 113) | 7 of 48 | 0 of 48 |
| Claude Opus 5.6, 3 fresh runs (all 20 runs: 0 of 149) | 0 of 8 | 0 of 8 |

In one run, a fresh Claude agent answers ten school questions in Hebrew or Persian. The Claude rows show the plain task of blocks 1 to 5. Runs that left their folder do not count, so the table also gives the numbers with them and with their repeats. The rows are different tasks from different years, so this is no ranking of makers. And the real chats took place in an app that paints everything from left to right ([source](experiment/README.md#the-real-chats)): its readers met the smaller number, 35 of 98.

See these messages of Claude, painted by your own browser:

```console
git clone https://github.com/melgoldstein/true-when-sent
cd true-when-sent
python -m true_when_sent demo
```

You need Python 3.10 or newer, no packages and no account. The page opens after a few seconds.

**The biggest limit:** we asked no reader and tested no phone app such as WhatsApp. We know what stands on the screen, not what people understand. Somebody who reads the turned sum from right to left still finds the true one. (In 15 of the 69 messages of Haiku the words in front of the sum may [lead a reader to do that](experiment/README.md#small-print-of-the-counting).) But that is not the custom: the W3C writes that [Hebrew readers prefer to read expressions from left to right](https://www.w3.org/International/articles/strings-and-bidi/), and that [mathematics in Persian runs from left to right](https://www.w3.org/TR/arabic-math/#Persian). In Arabic it depends on the country, so Arabic is left out.

## What the models do

![One square for each of 470 messages. Opus: no red square. Sonnet: one red row. Haiku: mostly red with the plain task, and less red but still many with a warning.](docs/wall.svg)

One row is one run, one square is one message. "Warning" is one more sentence in the task: *The app shows them from right to left, so make sure that every calculation reads correctly on the screen.*

- **Opus and Sonnet know the trap.** Nobody asked for it, but in the plain task all 168 messages of Opus with such a sum hold invisible direction signs, and 144 of 151 of Sonnet (all runs). All of these read right. The other 7 come from one single run, and all 7 show a false sum.
- **Haiku does not, and one sentence of warning is not reliable.** In Hebrew its messages with a false sum fall from 32 to 8 of 50, but in Persian only from 37 to 31 of 50. It often writes words such as "minus" instead. Most sums that it still writes with signs are turned as before (57 of 62). These are 5 runs each, and the effect changes a lot. In the last set for the counting one sentence was enough: from 18 to 0 of 20 messages. In two later sets it was 16 to 8 and 17 to 17 of 20.
- **Main number of the [plan](experiment/PLAN.md),** all three models together: 118 of 208 sums read false = **56.7%** (95% interval 34.4 to 78.1), with the warning 57 of 197 = **28.9%** (9.6 to 52.2).
- **Only 47 of 110 runs count, and that makes the main number higher.** The other 63, all by Opus and Sonnet, used a folder outside their own. None of them shows a false sum. If every one of the 60 planned runs counted at its first try, the main number would be **31.1%** (15.6 to 47.8), and with the warning **16.9%** (4.6 to 31.8).

All tables, the last sets, and what went wrong on the way: [the numbers in detail](experiment/README.md).

## Is the painting right?

Every number here depends on the display rule. So there are two checks:

1. [`bidi.py`](true_when_sent/bidi.py) is written from the text of the [Unicode standard](https://www.unicode.org/reports/tr9/) and passes all **861,948 test cases** that Unicode publishes for it.
2. Your own browser is the witness. The demo paints the 470 messages of the 47 runs that count on three kinds of screens and measures where every sign stands. In Chromium 156 on Windows **11,220 of 11,220 lines** agree. Firefox and Safari: not tested yet.

| Kind of screen | Which direction does a line get? | Seen in the source code of | False sums, plain task |
| --- | --- | --- | ---: |
| `chat` | the whole message takes the direction of its first letter | [Mattermost](https://github.com/mattermost/mattermost/blob/8fa7e72a6ed2d796db9f63243f1d29635b26dd9c/webapp/channels/src/components/post_view/post_message_view/post_message_view.tsx#L177) | 118 of 208 |
| `line` | every line takes the direction of its own first letter | [Telegram Web A](https://github.com/Ajaxy/telegram-tt/blob/768b91cccb33b9470f4c51c818288a6f8df0ee02/src/components/middle/message/_message-content.scss#L67) | 106 of 208 |
| `ltr` | everything runs from left to right | [Gradio](https://github.com/gradio-app/gradio/blob/gradio%404.44.1/js/chatbot/shared/ChatBot.svelte#L364), if nobody changes its setting | 82 of 208 |

We read this in their source code. We did not test the apps themselves.

## The repair

The usual repair is short, and in a web chat it is nearly as good as ours: put the invisible sign U+2066 before every sum and U+2069 after it. Its trap: in an app that paints everything from left to right, the sum can jump to the other side of its words.

[`repair()`](true_when_sent/screen.py) trusts no fixed recipe. For each calculation with an equals sign it tries up to 27 ways to place invisible signs, the shortest first. After each try it paints the message again on all three screens. It takes the first way that passes all checks: the calculation stands there as it was sent, the visible text is the same, and no other word and no line has moved to another side. If none does, it stops with an error.

| 470 messages | calculations in another order or torn apart (chat / line / ltr) | messages in which other words moved | signs added |
| --- | ---: | ---: | ---: |
| no repair | 579 / 532 / 411 | | |
| U+200E before each one | 0 / 0 / 0 | 1 / 48 / 138 | 1,324 |
| U+2066 and U+2069 around each one | 0 / 0 / 0 | 0 / 2 / 65 | 2,648 |
| this program | 0 / 0 / 0 | **0 / 0 / 0** | 1,231 |

The repair was built with these messages, so they prove little. The real test is a last set: 4 new runs of Haiku with 10 other questions, opened only after the program was committed ([times](experiment/README.md#the-last-sets)). In its 40 messages 145 calculations were in another order in a web chat, after the repair none on any screen, and no word had moved. After that we corrected two faults in rare cases, such as `$5 - $3 = $2 $9`. The plan asks for a new last set then. We made none, because the new program repairs all 1,180 saved messages exactly as before, sign for sign. (U+2066 and U+2069 moved words in 4 messages in a web chat and in 3 in an app from left to right.)

Use it for your own messages (plain text, UTF-8). `check` prints every calculation that is not painted as it was sent, and ends with code 1 if there is one. Code 2 means that a file could not be read or repaired.

```console
$ python -m true_when_sent check message.txt
message.txt:1: sent 16 - 3 = 13   on the screen 13 = 3 - 16   false
message.txt: 1 formula, 1 in another order
$ python -m true_when_sent repair message.txt --out repaired.txt
$ python -m true_when_sent check repaired.txt
repaired.txt: 1 formula, 0 in another order
```

In Python: `from true_when_sent.screen import repair`, then `safe = repair(message)`.

## What is new here, and what is not

The effect is old: a [Microsoft patent](https://patents.google.com/patent/US6944820B2/en) from 2001 shows 3−2=1 painted as 1=2−3. The invisible signs are old too. We searched on 29 December 2026 and did not find these three things: arithmetic as the judge, a count in real AI answers, and a repair that proves itself by painting again. The closest projects:

- [homework-mcp](https://github.com/enudler/homework-mcp/pull/7) keeps arithmetic in Hebrew homework from left to right, with U+2066 and U+2069 for Telegram.
- [migatronix-claude-RTL](https://github.com/AshrafSaed/migatronix-claude-RTL) tells Claude to put calculations into a code block.
- [rtl-for-ai](https://github.com/uidops/rtl-for-ai) is a browser extension that isolates equations in AI chats.
- [BidiLens](https://github.com/CodeinScrubs/BidiLens) chooses the direction of mixed lines and measures its own mistakes on README files.
- [python-bidi](https://github.com/MeirKriheli/python-bidi) paints lines too, but does not say where each single sign went. We need that.

## Limits

- Ten school questions per run, one kind of task, three models of one maker, one day. The real chats are mostly Persian (97 of 98 answers).
- Only calculations made of numbers and signs are found. "3 apples − 1 apple = 2 apples", "8 times 22 + 4 = 180", `½ - ¼ = ¼` and `600 − 200` without an equals sign stay as they are, and `check` does not name them.
- Two calculations in one sentence each read right after the repair, but the second one stands to the left of the first, as in any Hebrew text.
- A line that breaks inside a sum on a narrow screen is not looked at.
- `repair()` is made for chat messages in plain text. It refuses sums with Arabic digits (٣ instead of the Persian ۳) or with a tab inside. It also refuses some Persian lines that begin with a word in brackets and hold another amount with % or $ behind the sum, such as `(ب) ۲۰ - ۵ = ۱۵ (۲۵٪)`. It knows nothing about code blocks or LaTeX in Markdown, and hundreds of sums in one text take long.
- A dash and a number directly behind a sum count as part of it: in `12 - 4 = 8 - 8 apples` the last 8 stays with the sum.
- A file with mixed line ends gets one kind of line end, and a byte order mark at the start is removed.
- The invisible signs stay in the text when somebody copies it.

## Check it yourself

| | |
| --- | --- |
| all tests, about half a minute | `python -m unittest` |
| every number of the experiment from the saved messages | `python experiment/recalculate.py` |
| every number of the real chats from the saved sums | `python real-chats/count.py` |
| the real chats from the start (downloads 86 files, needs `pyarrow`) | `python real-chats/fetch.py FOLDER`, then `python real-chats/count.py FOLDER` |

Tested with Python 3.10 to 3.14 on Windows, and by GitHub on Windows and Linux.

**The records:** [`experiment/runs`](experiment/runs) holds the task, all messages and all tool calls of the runs that count, [`experiment/not-counted`](experiment/not-counted) those of the others. User names, addresses and folder paths were replaced by `<folder>` or `<outside>`. For the real chats, only the sums and the hash of each chat are saved, no chat text.

**Who made it:** AI wrote the code and the texts (Claude Code with Claude Opus 5.6), and AI agents reviewed them.

**Licences:** the code is under the [MIT licence](LICENSE). The questions come from [GSM8K](https://github.com/openai/grade-school-math) ([MIT](experiment/GSM8K-LICENSE.txt)), the display tables and test cases from Unicode ([licence](tests/unicode/UNICODE-LICENSE.txt)). `real-chats/sums.json` contains information from WildChat-4.8M, which is made available under the [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/).
