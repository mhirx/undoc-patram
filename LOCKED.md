# Locked before the test

## Version 1: the first result

Locked at: 24 Dec 2026, 15:00 IST. Locked again at: 24 Dec 2026, 16:08 IST. Both times, no answer from the 28 test circulars had been seen.
Built with: 9 practice circulars and the text of 459 other RBI circulars. Nothing from the 28 test circulars was used to write or adjust the checks.

Why it was locked again: our own unit test found a bug in `undoc_check.py`. A change to a paragraph number with a letter, such as 13B, was only accepted after two readings. This sent too much to review, and let nothing wrong through.

| File | SHA-256 |
|---|---|
| undoc_check_v1.py | d80898d7a4f1edde460e77cf3570a22c3a6292743e473ff72fb100fe42a08fa0 |
| evaluate.py | c5e37dbc1a7c35c4beaffdc9846120a8341b2b2901cd0e0de6575717ce53960f |
| prompts.py | 0e46daa1bb4dfee1efb818bd6a81b00c8160c18e7ac3316dc01d2fc04399c39d |
| read_circular.py | 40a08ee47944666bb55b563dab0fd102981cd9d1e5f6f95263a2238284b632fc |
| damage.py | 214e28ba15b8bb1b51f801ad83e1bc2a8cf2e7a919afe447c0d3e6368fb098be |
| archive.csv | e75b8937baec55298159a17a03aaad4a4a37515f8b42cb0680f489738bc4318e |
| rbi-circulars-answer-key.csv | e43bb0327306100c55d4d532cca848fc7dbf0f7b44cb75df73997a4ca4304c1c |
| rbi-changes-answer-key.csv | e9ea42f88899f02fe9ac2e48cd123cb77e466c3272357bdf60e056b3268eb5a2 |

`undoc_check_v1.py` was called `undoc_check.py` until version 2. Not one letter in it has changed.

Practice result with these files:

```

Clean PDF: 9 circulars, 71 answers
                       Patram alone                      With Undoc
                       right  wrong       right  wrong  to a person
rbi_number                 9      0             9      0          0
reference_number           8      0             8      0          0
issue_date                 9      0             9      0          0
subject                    9      0             9      0          0
applies_to                 9      0             9      0          0
amends                     7      2             7      0          2
replaces                   8      1             8      0          1
start_date                 4      5             9      0          0
TOTAL                     63      8            68      0          3
rule changes              12      6            14      0          3   (17 in the key)
answered without a person: 95.8%, of which right: 100.0%
```

## Version 2: the checks after the first result

Locked at: 24 Dec 2026, 17:08 IST.

Why there is a version 2: version 1 let 9 wrong answers through on the 28 test circulars. We looked for the same kinds of mistakes in the 459 other RBI circulars, found them there too, and wrote version 2 from those. The 28 told us where to look, so **they are not a fair test of version 2**. No sentence from them was used to write a rule or a test.

| File | SHA-256 |
|---|---|
| undoc_check.py | bce42d16ba26e85246238bc9c9a62c35490f89a36b3fb5448205c69b271058be |

All other files are the same as in version 1. The practice result is the same too.

What changed:

- **Rule changes:** the place now comes from the ordering sentence. "Paragraph 12(10) shall be inserted after paragraph 12(9)" is about 12(10). "Section B.2" is not paragraph 2. "Part B of Chapter IV shall be deleted" does not delete Chapter IV. If the sentence names another place, two readings that agree are no longer enough.
- **Which document it changes:** the title only counts as proof if it says "Amendment". A title that says "Repeal" means the document ends, so it is not changed.
- **Who must follow it:** the answer must fit the title.

`python tests/version_2_on_archive.py beat-the-giant/data` shows the effect on the 459 circulars.

The fair test of version 2: 12 circulars that changed the capital rule for commercial banks in 2026. Patram had not read them when version 2 was locked. It read them on 26 December. The answer key for 10 of them was made before version 2, but its rule changes were not looked at while version 2 was written.

The other two, RBI/2026-27/286 and RBI/2026-27/297, are newer than that key. Their correct answers are in 3 extra files, locked at 26 Dec 2026, 12:15 IST. Patram had already read 286 by then. It had not read 297. No check was changed after that.

| File | SHA-256 |
|---|---|
| newest-circulars-answer-key.csv | 1ba90b08eddfa1225db55d995ce2fdf4f6d97185bd210d212dc387f5aaaabf80 |
| newest-changes-answer-key.csv | 9de6c13e3657f24485c6d262bbe5036cbc04ed4fb1ff8b2b96dc3705e6f9aa98 |
| newest-wording-answer-key.csv | 334f8ba7029a4f53ce880810496860fc5ede9ca19cacd55541cb779d5120d19d |

## Version 3: the exact wording of a changed rule

Version 3 also shows the new text of a changed rule, word for word.

### The answer key

Locked at: 25 Dec 2026, 13:31 IST, before Patram was asked for the full wording of any rule.

The correct wording of 51 places comes from the text on RBI's website, for the same circulars as in the other keys: 13 in the practice circulars, 17 in the test circulars, 21 in the circulars on the capital rule. One place has no key: Annex III in RBI/2026-27/204, because the website text does not include it.

| File | SHA-256 |
|---|---|
| rbi-wording-answer-key.csv | da2229ea86501b008f79263b4806fc55acf70369776c09146af2dd321ca59a97 |

### The reading and the rules

Locked at: 26 Dec 2026, 11:59 IST, before Patram copied a page of the test circulars or of the circulars on the capital rule.

Built with: the 13 practice texts, and the text on RBI's website of 305 other amendments from the 459 circulars. The 17 texts of the test circulars and the 21 of the capital rule were not used to write or adjust the rules.

**The first way did not work.** Patram was asked for the new text itself, twice, and Undoc accepted it when both answers were the same. On practice, 6 of the 13 texts were wrong and got through without a warning. Patram copied almost every letter right, but it stopped too early or left out the number of the paragraph, both times in the same way.

**The second way is this one.** Patram copies the whole page twice, and the rules find the order in the copy and cut out the new text. On practice, 11 of the 13 texts are accepted and right, none is wrong, and 2 go to a person. When Patram is asked for the new text itself, 9 are right and 4 are wrong.

`python tests/version_3_on_archive.py beat-the-giant/data` shows how the rules cut the 305 other amendments: 834 of 915 new texts have a clear beginning and end, and 81 go to a person.

| File | SHA-256 |
|---|---|
| wording.py | eeca8556a23703365c7dc7622c59e046fcaedd4d266d0a347da7f4dfe77d2581 |
| undoc_check3.py | 66d5fab7ba8397716edab545028d16263d71719e949c3d5cd6d25b6afe5c9095 |
| wording_score.py | c3353e58ccc93175f49168f5ce04f49eb38233a076c912fd0522acbfb40a91e4 |

Known before the lock: whoever wrote the rules also made the answer key, so they had seen all 51 texts on RBI's website. They had not seen how Patram copies any of the other 38.

### Version 3.1: printed line ends

Locked at: 26 Dec 2026, 12:33 IST.

Why there is a version 3.1: on the 17 texts of the test circulars, version 3 let 3 wrong ones through (`python wording_score.py results/test.jsonl results/wording-test.jsonl`). All 3 are in RBI/DOR/2025-26/119. On page 2 Patram also copied the printed line ends, so the sentence with the order stood on two lines, and the rules took the word "the" for the new text. This is a mistake of our rules, not of Patram.

Then we broke the lines of the 305 other amendments as on a printed page, and found the same kind of mistake there. We wrote `line_ends.py` from those. It puts the lines of a paragraph together again before the locked rules look at them, and it has three more reasons to ask a person. With five different line widths, version 3 lets 227 to 249 of 915 wrong texts through, and version 3.1 none. 93 of the 915 go to a person when the lines are not broken (83 with version 3), and 105 to 109 when they are.

`python tests/line_ends_on_archive.py beat-the-giant/data` shows this. On the 13 practice texts nothing changes: 11 right, 0 wrong, 2 to a person.

The 17 told us where to look, so **they are not a fair test of version 3.1**. No sentence from them was used to write a rule or a test. The fair test is the new texts in the circulars on the capital rule. Patram was already copying them when version 3.1 was locked, but nobody had looked at those copies or at their score.

| File | SHA-256 |
|---|---|
| line_ends.py | 3e084b6149782a99d661fc0243afe7505e0b9f1e6ec73a35aaf2468a8092fa4c |

`wording.py`, `undoc_check3.py` and `wording_score.py` are the same as before.

### Version 3.2: names in quotes

Locked at: 26 Dec 2026, 14:23 IST.

Why there is a version 3.2: in its fair test, version 3.1 let 3 of 18 new texts through wrong. All 3 have the same cause. RBI puts the name of a chapter in quotes: "modify paragraph 84(6) in 'Chapter IV - Risk weighted assets (RWAs)' of the Directions as under:". Our rules took that name for the new text. This is a mistake of our rules, not of Patram.

Then we read all 145 orders in the 305 other amendments where the rules find the new text inside the order. 15 of them were wrong, and version 3 and version 3.1 accept them: 13 names in quotes, and 2 orders whose new text stands somewhere else ("the revised Annex III"). We had not seen this before, so our count for version 3.1 above, "none", was only right for the mistakes with line ends. We wrote `quoted_names.py` from those 15. With it, 11 of them are right and 4 go to a person. The other 900 stay as they were.

`python tests/quoted_names_on_archive.py beat-the-giant/data` shows all 15. On the 13 practice texts nothing changes: 11 right, 0 wrong, 2 to a person.

The 18 told us where to look, so **they are not a fair test of version 3.2**. No sentence from them was used to write a rule or a test. The fair test is the 12 new texts in the last two circulars, RBI/2026-27/204 and RBI/2026-27/297. When version 3.2 was locked, Patram had not read a page of them.

| File | SHA-256 |
|---|---|
| quoted_names.py | b29ee1684db3aed8e5228daa9dbd967dd55e6b3de59f77ebe17b6870307a2ae5 |

`wording.py`, `undoc_check3.py`, `wording_score.py` and `line_ends.py` are the same as before.

## The strict count of the new circulars

First locked at: 26 Dec 2026, 15:27 IST. Corrected at: 26 Dec 2026, 15:38 IST, after the score.

`new_circulars.py` counts the fair test of version 2. The checks and the answer keys are the same as before. Two things are different from `evaluate.py`: a rule change that is not in Undoc's list is a silent error, unless Undoc warns that changes may be missing, and the same right change listed twice is no mistake.

Why there is a new count: in RBI/2025-26/238, Undoc took two changes in paragraph 85(2) for one, so one of them is not in its list. `evaluate.py` does not count this. We wrote the new count after we had seen the first 10 circulars. Patram had already read the last 2, RBI/2026-27/204 and RBI/2026-27/297, but nobody had looked at its answers about them.

**We corrected it after the score.** The first form (SHA-256 5bcb1ecdc919b9ef7e4ed20d75c07938adb1ba4ccce3f816afd325f2e1975118) gave 18 silent errors for Patram alone and 2 with Undoc. Then we compared the lists line by line and found a third one: the change of paragraph 263(1) in RBI/2026-27/297 is not in Undoc's list, and the first form let a line about paragraph 267 stand for it. Now a line only stands for a missing change when its sentence can be about it. This gives 18 and **3**.

In all other tests, all three ways to count give the same numbers.

| File | SHA-256 |
|---|---|
| new_circulars.py | d0ba69ead742592d82d164b44d3feedf2f7434df6943ab45bce5ed31739df17b |

## Version 2.1 and the strict checks

Fixed at: 26 Dec 2026, 15:34 IST, after we had seen the first 10 new circulars, and before anyone had looked at Patram's answers about the last 2, RBI/2026-27/204 and RBI/2026-27/297. Both files came into this folder at 17:40 IST, without a change.

Why there is a version 2.1: in RBI/2025-26/238, version 2 took two changes in one paragraph for one, so the second was not in its list, and nobody was warned. We found the same mistake in the 305 other amendments, and wrote `every_change.py` with those. Every sentence that orders a change now needs its own line in the list. If it has none, it gets one for a person. This never accepts anything, and it changes nothing that version 2 decided.

`python tests/every_change_on_archive.py beat-the-giant/data` shows the 17 lines that it adds there: 15 real changes and 2 headings.

Why there are strict checks: for everyone who wants no weak answer without a person. `strict.py` sends 3 of the 8 questions and every rule change to a person, always. We chose them because wrong answers got through there in our earlier tests.

The circulars that we had seen are **not a fair test** of these two files. The fair test is the last 2: version 2 lets 1 silent error through. With version 2.1 it is 0, with 5 extra lines for a person. With the strict checks it is 0 too, and 6 of the 16 answers and all rule changes go to a person. `python versions.py` shows every test.

| File | SHA-256 |
|---|---|
| every_change.py | f3a27d53760eae5699dcf545aaf2b8a37061b3d8ca9654b9e5666effbcd76039 |
| strict.py | 3f8a22a452be00bea831a7fa49a6a8c2a40767a751e5c85cc07ee42b22dd17e7 |

All other files are the same as before.

## Version 4: five more answers

Locked at: 26 Dec 2026, 18:41 IST.

Patram answers five more questions about every circular (`more_fields.py`): the department that issued it, the Act and section behind it, a deadline, who does not have to follow it, and a number that it changes from an old value to a new one. Plain rules in `undoc_check4.py` decide accept, review or abstain. `more_score.py` compares the answers with `more-answer-key.csv`.

This is the order in which it was made:

1. We wrote the questions and the first rules, and tried the rules on the 459 other circulars.
2. Patram answered the new questions about the 9 practice circulars. With those answers we changed the rules: Patram often gives the start date as a deadline, it repeats an Act that is only mentioned, and "except" can leave a bank out of one rule without leaving it out of the whole circular.
3. At 18:34 IST Patram began to read the 41 other circulars with the same questions: the 28 test circulars, the 12 new ones and the one of 24 December. The questions have not changed since then.
4. While it read, we wrote the key for these 41 from the text of the circulars, as for every other key. Then we locked the rules, the score and the key, before anyone opened Patram's answers about them.

The link to Kaggle broke at 19:34 while Patram read the last of the 41, RBI/2026-27/204. The page asked Patram the same locked questions about it again, from 19:38 to 19:52, and we added its answers to `results/more-test.jsonl`.

Two choices in the key: in RBI/DoS/2026-27/468, two ways to write who is exempt count as right. In RBI/2026-27/07, every pair of old and new limits from its table counts.

| File | SHA-256 |
|---|---|
| more_fields.py | 6b0d37e9c41475b36d085d46d0e0cef02ec09b318758719e5c69ac441e9ece3d |
| undoc_check4.py | 05d2b53db22b73dc23685f06c1c9d0c23faa457ff2807e39217c962188b4e13e |
| more_score.py | 43bfbaa8fde7187b6914b81df9f84a3954e86004148d329492936f9154ad4eca |
| more-answer-key.csv | 0472ac357bb14f6b54acf351175fdc1bdad5f1451722fa74ee3fe648e655cd3b |

## What must my bank do?

Locked at: 26 Dec 2026, 21:37 IST, before the score was run on the 28 test circulars and the 12 new ones.

A bank picks its type, and Undoc lists the circulars that apply to it. `my_bank.py` holds the rules: from Undoc's answers to "who must follow it", "who does not have to follow it" and the title, they decide for 11 types of bank or company whether a circular applies (yes), may apply (maybe) or does not apply (no). A circular is only left out when an answer that Undoc accepted proves it. `my_bank_score.py` makes the same list from the answer key and from Patram's own answers, and counts every circular that a list leaves out although the key's list shows it. Patram reads nothing new for this.

This is the order in which it was made:

1. We wrote the names of the readers from the labels of the 459 other circulars of beat-the-giant, and tried them on the 9 practice circulars.
2. With the 459 we added one rule: a title such as "Reserve Bank of India (Commercial Banks – ...) Directions" is a rulebook for one type. 76 of the 459 are rulebooks for commercial banks, all 76 are labelled as meant for commercial banks only, and 61 of them have a twin for small finance banks. So for the other types such a circular does not apply.
3. With the practice circulars we added another: in "who does not have to follow it", a type only counts as left out when its name stands alone. Patram once answered "Government owned NBFCs", which is only some NBFCs.
4. Then we locked both files.

This is **no blind test**. When we wrote the names of the readers, we had already seen the list of readers in the answer key of the test circulars, and the scores of the other questions. The score shows something else: whether a wrong answer from Patram can drop a circular from a bank's list without a warning.

| File | SHA-256 |
|---|---|
| my_bank.py | 66a2b95e7486874b0ecf4685d94771b61cfafb6c06ff0ae7c6de405c77410c9b |
| my_bank_score.py | f4840e72449fba7b9774449166eee35fa6937b3498aeefb0262b2ecebd653595 |

## The 12 newest circulars: one fair test of every locked check

Locked at: 27 Dec 2026, 14:26 IST, before anyone opened Patram's answers about these circulars.

This is the order in which it was made:

1. At 14:12 IST we took the 14 newest notifications on RBI's website, in the order of the website, without choosing. The one of 24 December that we already had was left out.
2. We fixed one rule before anyone saw an answer: a circular of more than 20 pages is left out. Two were: "Payment Systems – Operational Governance" (33 pages) and "Secondary Market Transactions in Government Securities" (22 pages). 12 remain, with 141 pages.
3. At about 14:13 IST Patram began to read them on the page, with the locked questions. At 14:17 we took the 33-page circular out of the queue. Patram had already begun the 22-page one and finished it, but it is not scored.
4. While Patram read, we wrote the answer key for the 12 from their printed text, as for every other key: the first eight questions, every ordered change, and the five more answers.
5. We tried `fresh.py` with made-up answers built from the key, never with Patram's. Then we locked it with the key.

Every check was locked before this test: version 2, version 2.1, the strict checks, version 4 and "What must my bank do?". Version 2.1 is scored without Patram's copies of the pages, because those are made last, for version 3. Version 3 is not scored here.

Choices in the key: a time limit such as "T + 1 day" is written "1 day". "Prior intimation of at least five working days" is a deadline of 5 working days. An exemption from one chapter or one paragraph is no exemption from the whole circular.

| File | SHA-256 |
|---|---|
| fresh.py | fba4e178ed48e83a8b32582c7254ba6e4b78f809bf7bea4cb5e0a97b4bf8922a |
| fresh-circulars-answer-key.csv | 99661f806e22489e7432dff3c78f65703138d4276c97a27f28ddc02b4bb822d6 |
| fresh-changes-answer-key.csv | c2cf701f752c3ac47a5b8eed9a6e3c804caccecceaf391d0e40e0bde5b6bbd73 |
| fresh-more-answer-key.csv | a805915e2570527bb38c67077960e1f6716273061dde56c859e2bc48c1923d14 |

What came out, scored once at 16:10 IST: version 2 lets 5 silent errors through in 96 answers and 73 rule changes (Patram alone: 35). One of the 5 is a change that our key misses: RBI/DOR/2026-27/349 writes "(iv)In paragraph 155" without a space, and we overlooked that order. Two more are counting: RBI/DOR/2026-27/341 inserts "Paragraph 29A to 29D", and Undoc listed 29B and 29C as changes of their own, which the key has as one. The key stays locked, so all 5 count. The five more answers: 2 silent errors (Patram alone: 31 wrong). "What must my bank do?": no circular left out (Patram alone: none).
