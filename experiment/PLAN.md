# The plan, written and committed before the measurement

Date: 29 December 2026. The commit time of this file is the proof.

## Question
An AI writes a correct sum in a Hebrew or Persian message. How often does the reader's screen show a false one?
And is one sentence of warning in the task enough to repair that?

## Runs
- 3 models: Claude Opus 5.6, Claude Sonnet 5.6, Claude Haiku 5.5. They run as subagents in Claude Code with
  effort "medium". Other settings cannot be fixed there.
- 2 languages: Hebrew and Persian. In both, a sum is written and read from left to right.
  Arabic is left out: the direction of a sum depends on the country.
- 2 wordings: the plain task, and the same task with one more sentence of warning. Both are in `tasks.json`.
- 5 blocks of 10 school questions, chosen by the rule in `make_questions.py`.
- 3 x 2 x 2 x 5 = **60 runs, 30 for each wording**. Each run writes 10 messages.
- **Block 5 is the last set (12 runs).** Nobody looks at its messages before the program is finished.
  If the program is changed after that, a new last set must be made.

A run does not count if it left its folder, stopped with an error, or did not write 10 messages. It is then
repeated with the same questions, at most twice. The number of such runs will be reported.

## What is counted
- A *test sum* is a sum that is exactly true as sent and has at least one minus or division sign. Only there can
  arithmetic see a swap: 5 + 3 = 8 stays true when it is painted as 8 = 3 + 5.
- The screen of the main number is a web chat that picks **one direction for the whole message from its first
  letter** (HTML `dir="auto"`). Telegram Web and Mattermost do this. (Wrong for Telegram, see Addition 3.)
- Two other screens are reported too: every line picks its own direction (Open WebUI does this for each
  paragraph; see Addition 3), and a program that paints everything from left to right.

**Main number:** the share of test sums that read false on the web chat screen, for each wording, with a 95%
interval (whole runs drawn again with replacement, 10,000 times).

## What would prove the idea wrong
1. Plain wording: fewer than 10% of the test sums of the three models together read false. Then the fault is too
   rare for a project.
2. Warning: fewer than 2% read false. Then one sentence is enough, and the first screen of the README must say so.
3. The program and a real browser disagree about the order of any line in any run. Then the program is wrong until
   the difference is explained.
4. After the repair, any test sum still reads false on one of the three screens, or other words of the message
   have moved. Then the repair has failed.

## Simple opponents
- the sentence of warning,
- one line of code that puts the invisible sign U+200E in front of every sum,
- one line of code that wraps every sum in U+2066 and U+2069.

## Addition: a second last set (written after block 5 was opened, before block 6 was run)
Block 5 did its job: it showed a fault in the repair. In one message the currency sign stands directly behind the sum
(`3 × 2 = 6$`). The sign belongs to the number, the program did not know that, and `repair()` gave up with an error.
The program has to change, so this plan asks for a new last set:

- **Block 6**: the next 10 questions by the same rule in `make_questions.py`, 3 x 2 x 2 = **12 new runs**, same tasks,
  same counting. Nobody looks at these messages before the repaired program is committed.
- Block 5 now counts as open. The main number is reported for blocks 1 to 5 as planned, and for block 6 alone.
- If block 6 shows a fault that changes the program again, the README will say so.

## Addition 2: the repair changed once more (written after block 6 was opened, before block 7 was run)
The demo page paints every repaired message in a real browser. There, 2 of 1,886 sums did not read as they were sent:
in `(or: 84 × 1/4 = 21)` the last bracket belongs to the sentence, and the program had skipped the whole sum. The own
count had missed this, because the turned sum `21 = 1/4 × 84` is true as well. So `repair()` was changed, and the check
is stricter now: a sum must read exactly as it was sent. Finding and counting sums did not change, all counts stayed
the same.

The repair therefore needs a new last set of its own:

- **Block 7**: the next 10 questions by the same rule, with Claude Haiku 5.5 only, because this model almost never
  protects its sums. 2 languages x 2 wordings = **4 new runs**. They run when all reviews are finished and the program
  is final.
- Passed means: after the repair every sum in these messages reads as it was sent on all three screens, no other word
  has moved, and a real browser agrees. The runs are not added to the main numbers.

## Addition 3: what the first review found (written after blocks 1 to 6 were counted, before block 7 was run)
- **17 more runs do not count.** The rule above says that a run does not count if it left its folder. The first program
  for this looked only for full paths, so it missed runs that kept a helper script in `$TEMP`, `$TMPDIR` or `/tmp`.
  Now `left_its_folder()` in `true_when_sent/runs.py` is the rule, and a test applies it to all 110 runs: 47 count, 63 do
  not. The 17 were not repeated, because the results were known already. 25 of the 72 places have no run that counts.
  Main number before: 38.7% and 18.6%. After: 56.7% and 28.9%. With all runs: 21.0% and 9.8%
  (repeats included, see Addition 5).
- **The finder of sums is better.** It had missed sums beside a bracket with a number (`16 - 3 = 13 (13 apples)`) and in
  numbered lists. No count of the experiment changed, only the count of the real chats.
- **The real chats:** answers without any Hebrew or Persian letter are left out now. Before: 72 of 110 answers. After:
  73 of 98.
- **The repair changed again:** a piece such as 22 = 176 in "8 times 22 = 176" is no sum, so it stays with its words.
  Block 7 is still unopened, so it stays the last set of the repair. It runs now, after the first review and not after
  the last one, so that the next reviewers can check its result. If the repair changes once more, a new set is made.
- **The screens:** Telegram Web A gives every line its own direction, so it belongs to the second kind of screen.
  Open WebUI is a mixture of the first two and is no longer named.
- **Block 7 has been run** after commit 786b18e, with the program of that commit. The repair passed: 85 sums in another
  order in a web chat before, none on any screen after, no word moved, and the browser agreed on every line.

## Addition 4: what the second review found (written after block 7 was opened, before block 8 was run)
- **The repair passed over many formulas and said nothing.** It protected only sums that it could prove true. So
  `100 - 20% = 80`, a sum with thin spaces, or two sums with a dash between them stayed turned round. The rule is now
  the other way round: every calculation with an equals sign is kept as it was sent, true or not. Only a calculation
  that began with words stays with them.
- **No count changed.** The new finder gives the same sums in all messages of blocks 1 to 7 and in all real chats.
- **The repair changed, so block 7 is used up.** Block 8: the next 10 questions by the same rule, again Claude Haiku 5.5
  only, 2 languages x 2 wordings = **4 new runs**. Passed means the same as for block 7. If the repair changes again
  after that, a new set is made again.
- **Block 8 has been run** and was opened after commit 306151f, with the program of that commit. The repair passed: 138
  formulas in another order in a web chat before, none on any screen after, no word moved, and the browser agreed on
  every line. After that only the counting was touched once more: a power now makes a sum unreadable, so that
  2^3 - 1 = 2 no longer counts as the true sum 3 - 1 = 2. No count changed, and `repair()` did not change.

## Addition 5: what the third review found (written after block 8 was opened)
- **The wrong second number.** The first page said that the main number would be 21.0% and 9.8% if the runs that left
  their folder counted. But these numbers also hold the repeats, and a run is repeated only because it does not count.
  With the 60 planned runs at their first try, 30 for each wording, it is 118 of 379 = **31.1%** and with the warning
  57 of 338 = **16.9%**. `recalculate.py` now makes both groups.
- **The warning in the last sets.** Messages of Haiku with a false sum, plain and then with the warning: block 6 from 18 to
  0 of 20, block 7 from 16 to 8, block 8 from 17 to 17. In block 6 alone the second result that would prove the idea
  wrong came true (0 of 48 test sums). The first page says so now.
- **The times of block 8.** The four runs ended at 10:54, the program was committed at 11:01 (306151f), and the messages
  were opened after that. For block 7 the runs started after the commit.
- No program for finding, painting or repairing was changed, so no new last set is needed.

## Addition 6: what the fourth review found
- **Too few calculations before the repair.** The numbers 85 (block 7) and 138 (block 8) in Additions 3 and 4 count only
  sums that are exactly true. The repair keeps every calculation with an equals sign, so these must be counted too: 87 and
  145. After the repair it is 0 on all three screens also with this stricter count.
- **The browser check** covers the 47 runs that count and blocks 7 and 8. The 63 runs that left their folder were painted
  only by the program.
- **Two faults of the repair.** With `$5 - $3 = $2 $9` it took the $ of the next amount into the sum and doubled it. And
  U+200E before a sum at the start could change the direction of the whole message. Both are corrected, each has a test,
  and a candidate now fails if the visible text or the direction of a line changes.
- **No new last set, against the rule above.** The corrected program repairs all 1,180 saved messages (all runs of blocks
  1 to 8) exactly as before, sign for sign. So the result of block 8 is the same for it. But nobody tested the two
  corrections with new messages of a model, only with our own examples and random messages.
