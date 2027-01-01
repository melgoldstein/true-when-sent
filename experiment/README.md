# The numbers in detail

The [first page](../README.md) shows the short version. Here is how everything was counted, with all sets, both ways of counting and the mistakes on the way. `python experiment/recalculate.py` makes every number of this page again from the saved messages, and [results.json](results.json) holds many more.

## The words

- A **run** is one fresh Claude agent. It gets ten school questions, answers them in Hebrew or Persian, and is told that the answers go out as plain text messages.
- The **warning** is one more sentence in the task: *The app shows them from right to left, so make sure that every calculation reads correctly on the screen.*
- A **test sum** is exactly true as it was sent and has a minus or a division sign. 5 + 3 = 8 is not used, because it stays true when it is turned round.
- A **web chat** takes one direction for the whole message from its first letter.
- The runs took place on 29 December 2026 as subagents inside Claude Code, started with effort "medium". Its other settings could not be fixed. A trial with 10 other questions came before the plan. It is not used here.

## Against the plan

The [plan](PLAN.md) was committed before the first run. (The commit times come from our own computer.) It names four results that would prove the idea wrong:

| The idea is wrong if ... | What happened |
| --- | --- |
| fewer than 10% of the test sums of the plain task read false | 118 of 208 = **56.7%** (95% interval 34.4 to 78.1) |
| fewer than 2% read false with the warning, because then one sentence is enough | 57 of 197 = **28.9%** (9.6 to 52.2). In the last set, block 6, it was 0 of 48 |
| the program and a real browser paint any line differently | 11,220 of 11,220 lines agree (the 47 runs that count; the other 63 were not painted in a browser) |
| after the repair a test sum still reads false, or another word has moved | 0 sums, 0 messages |

The two main numbers mix three very different models. By chance, other runs count in the plain task than with the warning. So the numbers show how often it happens, but not how much the warning helps. For that, look at Haiku alone (below), where all runs count.

In block 6 alone one sentence was enough: only 4 runs with the warning count there, and none shows a false sum. In blocks 1 to 5, 7 and 8 it was not enough.

## Which runs count

The plan says that a run does not count if it left its folder. 63 of the 110 runs did: 42 of Opus and 21 of Sonnet used a folder outside their own, mostly for a helper script. (The names of these folders are replaced in the records.) They were repeated at most twice. In the end 25 of the 72 combinations of model, language, task and block have no run that counts, 19 of Opus and 6 of Sonnet.

None of the 63 runs shows a false sum. So leaving them out makes the main numbers higher. The fairest second look is the middle row: the 60 planned runs at their first try, 30 for each task, no matter which folder they used. The last row also holds the repeats. They exist only for Opus and Sonnet, which hardly ever fail, so this row is too low:

| Blocks 1 to 5 | plain task | with the warning |
| --- | ---: | ---: |
| only runs that count | 118 of 208 = 56.7% (34.4 to 78.1) | 57 of 197 = 28.9% (9.6 to 52.2) |
| the 60 first tries | 118 of 379 = **31.1%** (15.6 to 47.8) | 57 of 338 = **16.9%** (4.6 to 31.8) |
| all 90 runs, repeats included | 118 of 562 = 21.0% (9.7 to 33.3) | 57 of 579 = 9.8% (2.6 to 18.9) |

## By model

Sums that read false in a web chat, only runs that count:

| | plain task | with the warning | last set, plain | last set, warning |
| --- | ---: | ---: | ---: | ---: |
| Opus 5.6 | 0 of 11 | 0 of 12 | 0 of 18 | no run counts |
| Sonnet 5.6 | 11 of 78 (14%) | 0 of 123 | 0 of 18 | 0 of 33 |
| Haiku 5.5 | 107 of 119 (90%) | 57 of 62 (92%) | 30 of 30 (100%) | 0 of 15 |
| **all three** | 118 of 208 (57%) | 57 of 197 (29%) | 30 of 66 (45%) | 0 of 48 |

The 95% interval for Haiku is 81.6 to 96.5 in the plain task, for Sonnet 0 to 45.8. The 11 false sums of Sonnet come from one single run.

**Does the warning help Haiku?** 5 runs for each language and task, 50 messages each:

| Haiku, blocks 1 to 5 | messages with a false sum: plain, then with the warning | false of all test sums: plain, then with the warning |
| --- | ---: | ---: |
| Hebrew | 32 of 50, then 8 of 50 | 48 of 52, then 9 of 9 |
| Persian | 37 of 50, then 31 of 50 | 59 of 67, then 48 of 53 |

With the warning 68 of the 120 messages of Haiku in blocks 1 to 6 hold a word such as "minus", and 50 of these hold no calculation with signs any more. Without the warning it was 9 and 3. That is why fewer messages show a false sum. It almost never protects the signs that it still writes.

## The last sets

Nobody looked at these messages before the program of that time was finished and committed. Each time a fault made us change the repair, it got a new set. Block 6 stayed the last set for the counting, although a review later corrected the rule for runs that left their folder. So both results stand below.

- **Block 5** found a crash: in `3 × 2 = 6$` the screen glues the dollar sign to the 6. The program was changed, and block 5 became a normal block.
- **Block 6** (12 places, 20 runs, 8 count): 30 of 66 test sums read false, with the warning 0 of 48. All 15 test sums of Haiku with the warning come from one run, which put U+200E in front of its sums. Before the correction it was 30 of 81 and 0 of 66.
- **Block 7** (4 runs of Haiku, for the repair): 87 calculations were in another order in a web chat, after the repair none on any screen, and no word had moved. The browser agreed on 813 of 813 lines.
- **Block 8** (4 runs of Haiku, the newest set for the repair): 145 calculations were in another order in a web chat, after the repair none on any screen, and no word had moved. The browser agreed on 1,152 of 1,152 lines. The four runs ended at 10:54, the program was committed at 11:01, and the messages were opened after that. So here only our word says that nobody looked earlier. For block 7 the runs started after the commit.

What the warning changed for Haiku in these sets, 2 runs for each task:

| Haiku | messages with a false sum: plain, then with the warning | false of all test sums: plain, then with the warning |
| --- | ---: | ---: |
| block 6 | 18 of 20, then 0 of 20 | 30 of 30, then 0 of 15 |
| block 7 | 16 of 20, then 8 of 20 | 18 of 18, then 10 of 10 |
| block 8 | 17 of 20, then 17 of 20 | 30 of 34, then 27 of 39 |

So it removed the fault in one set, halved it in the next (one of its two runs with the warning wrote words instead of signs), and in the third the number of messages with a false sum stayed the same.

## The real chats

- [WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) holds 3.2 million chats with ChatGPT. 25,328 rows are marked as Hebrew or Persian, 24,244 of them are different chats. An answer that comes twice is counted once.
- An answer is used only if it holds Hebrew or Persian letters. Code, formulas and Markdown signs were taken out first, because an app shows them in another way.
- 98 answers hold a test sum, 97 of them are Persian. 73 show a false one in a web chat, 47 if every line takes its own direction, 35 if everything runs from left to right.
- These 73 answers come from 49 chats, 14 of them from one chat.
- The answers come from many models of several years: the old ones and the new ones differ a lot. [results.json](../real-chats/results.json) gives the sums of each model. For example 58 of 68 test sums of gpt-4.1-mini read false in a web chat, but 0 of 50 of o1-preview.
- The chats were held in public apps of the makers of the dataset. We looked at the [version of September 2024](https://huggingface.co/spaces/yuntian-deng/ChatGPT/blob/41ec48fe45673112a1c48d31e868b1f18803b2cf/app.py#L142) and the [version of June 2025](https://huggingface.co/spaces/yuntian-deng/ChatGPT/blob/254b3eba41ea3ce0cf61501d25c1f2727a7ac686/app.py#L152). Both leave the setting for the direction alone, and then Gradio paints from left to right ([4.44.0](https://github.com/gradio-app/gradio/blob/gradio%404.44.0/js/chatbot/shared/ChatBot.svelte#L364), [5.25.1](https://github.com/gradio-app/gradio/blob/gradio%405.25.1/js/chatbot/shared/Message.svelte#L187)).

## Small print of the counting

- **Sums that cannot be read any more** are not counted as false: 3 of the 208 test sums of the plain task and 13 of the 226 in the real chats. After the swap they are no sum at all.
- **A percent sign directly behind a result** is ignored: 3 / 4 × 100 = 75% counts as true.
- **Behind words.** In "left = 120 − 36 = 84" a reader may go on from right to left behind the word and still read a true sum. In the plain task 23 of the 118 false sums stand behind a word and an equals sign. In 15 of the 69 messages of Haiku in the first table (14 of them Persian) every false sum is of this kind. For the real chats we did not count it.
- **A percent sign in front of a number** is read like one behind it, because screens turn 20% into %20. 2 of the 73 real answers count as false only with this reading.
- **Persian decimals with a slash** (۲/۵ for 2.5) are read as fractions.
- **Reading direction.** The W3C page that says how Hebrew readers read expressions also says that Unicode does this by itself in Hebrew. That is right for 16-3 without spaces, but not for 16 - 3 with spaces.
- **One difference between Chromium and the standard.** Our second kind of screen follows the [CSS standard](https://www.w3.org/TR/css-writing-modes-3/#valdef-unicode-bidi-plaintext): a line without letters takes the direction of its box. Chromium 156 paints it from right to left when it stands directly below a right-to-left line in the same box. So Telegram in Chrome can turn round more sums than we count. In this example it paints 13 = 3 - 16:

  ```html
  <div dir="ltr" style="unicode-bidi: plaintext; white-space: pre-wrap">שלום
  16 - 3 = 13</div>
  ```

## What went wrong on the way

- **We first applied our own rule too weakly.** 17 runs had left their folder and were still counted. A reviewer found them. They are out now and were not repeated, because their results were known already. The main number went up from 38.7% to 56.7%. That is why both ways of counting stand on the first page.
- **We then named the wrong number for "if they counted".** The first page said 21.0% and 9.8%. But these numbers also hold the repeats, and without the rule there would be no repeats. Right are 31.1% and 16.9%. Another reviewer found this.
- **The browser found a mistake that our own count had missed.** One sum was still turned round after the repair, but 21 = 1/4 × 84 is also true. Since then a repaired sum must read exactly as it was sent.
- **The repair damaged sums with words.** From "8 times 22 = 176" it protected only the piece 22 = 176, and the 8 landed on the wrong side. Now it leaves such a sentence alone.
- **The repair passed over many formulas and said nothing**, for example 100 − 20% = 80, because it protected only what it could prove true. Now it keeps every calculation with an equals sign as it was sent, true or not.
- **We counted too few calculations before the repair.** The table said 575, and the last two sets 85 and 138. But that count saw only the sums that are exactly true. With the others, such as 100 / 3 = 33.33, it is 579, 87 and 145. After the repair it stays 0. The fourth review found this.
- **The repair doubled a sign.** In `$5 - $3 = $2 $9 - $2 = $7` it took the $ of the 9 into the first sum, so the repaired text held one $ too many and the second sum stayed turned. And when a message began with a sum, U+200E could turn the direction of the whole message. The fourth review found both. No saved message holds such a case: the 1,180 repaired messages are the same as before, sign for sign. So block 8 was not replaced by a new last set, although the plan asks for one.
