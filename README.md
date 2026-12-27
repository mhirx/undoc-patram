# Undoc + Patram

**Patram 1.5 reads an RBI circular, Undoc checks every answer with plain rules, and a person decides only the doubtful ones.**

On 28 RBI circulars kept aside for the test, Patram alone gave **40** wrong answers without any warning. With Undoc, **9** got through. The goal was 0. [All 9 are listed below](#the-9-that-got-through), and the checks were locked before the test.

We learned from these 9, locked version 2 of the checks, and tested it on 12 new circulars. Patram alone gave **18** wrong answers without any warning. With Undoc, **3** got through.

After that we made Undoc more careful. It now also warns about rule changes that are missing in its list, and the page has strict checks, which send every weak question to a person. [This is what they bring, and what they cost](#after-the-fair-test-version-21-and-the-strict-checks).

Last, we added five more answers to every circular: the department, the Act and section behind it, a deadline, who does not have to follow it, and a number that changes. On the 40 test and new circulars, Patram alone gave **52** of 200 answers wrong. With Undoc, **2** got through: one is a mistake of our answer key, the other is a deadline that Patram overlooked in a circular of 86 pages. [Version 4](#version-4-five-more-answers).

Then we built **What must my bank do?** A bank picks its type, and Undoc lists the circulars that apply to it, each with its date, the sentence that proves it, and a calendar file. Patram reads nothing new for it, and a circular is only left out when an answer that Undoc accepted proves it. On the 40 test and new circulars, with 11 types of bank or company, Patram alone would wrongly leave a circular out of a list **5** times, Undoc **4** times. All 4 come from one wrong answer, which the checks of version 2 accepted. [What must my bank do?](#what-must-my-bank-do)

![The page: the circular on the left, Patram's answers in the middle, Undoc's decisions on the right](docs/page.png)

*RBI/DOR/2026-27/208: Patram's first answer was "immediate". Undoc accepts a start date only with a sentence that proves it, and the sentence on page 2 says 1 April 2027.*

**Repeat the scores.** You only need Python. No GPU, nothing to install:

```
python evaluate_v1.py results/test.jsonl
```

Made for Track 3, "Zero silent errors", of the Patram Innovision Hackathon.

Team: [@mhirx](https://github.com/mhirx) and [@purooshottamdineshwar](https://github.com/purooshottamdineshwar)

## How Patram reads

Patram 1.5 7B does all the reading, from pictures of the pages. No other AI model is used, and the text inside the PDF is never read.

1. **The top of page 1, enlarged:** RBI number, reference number and issue date.
2. **Every page:** the same three again, the title, who must follow it, which document it changes, which document it replaces and when it starts, with the sentences that say so.
3. **Only when it is needed:** Patram looks for the start date again if no sentence proves it yet. If the circular changes another document, it lists every rule change: where, what kind, and the sentence that orders it. Both questions are also asked about page breaks, with the bottom of one page and the top of the next in one picture.
4. **The new text of a changed rule (version 3):** Patram copies the whole page with the order, letter by letter, and it does this twice: from the page as it is, and from the page without its white edges, so the letters are larger. If the new text goes on, it copies the next page too.
5. **Five more answers (version 4):** one more question about every page: the department, the Act and section behind the circular, a deadline, who does not have to follow it, and a number that it changes from an old value to a new one, each with the sentence that says so. Patram is asked again about the Act when no page gave a sentence for it, and about a changed number from a second picture of the page.

The 28 test circulars have 83 pages. Steps 1 to 3 took 274 questions and 38 minutes on Kaggle's free GPUs.

## What Undoc decides

- **Accept:** the answer passed every check.
- **Review:** a person should look at it.
- **Abstain:** the circular does not say.

These are plain rules, no AI:

1. **Does it fit the other circulars?** RBI numbers its circulars in order, so the number and the date must fit between 459 other circulars.
2. **Do two readings agree?** The number, the reference and the date are read twice, from two different pictures of the page.
3. **Is there a sentence that proves it?** A start date, a replaced document or a rule change is only accepted when the quoted sentence really says so. For a rule change, the sentence also decides the place: "A new paragraph 12(10) shall be inserted after paragraph 12(9)" is about 12(10), even if Patram says 12(9).
4. **Is the changed document really changed?** It must be named in a title that says "Amendment", or in a rule change that has proof. A document that is only mentioned goes to review.
5. **Does it fit the title?** "Who must follow it" may not name another kind of bank than the title does.
6. **Is the new text exact and complete?** The rules find the order in Patram's copy ("Paragraph 49 shall be substituted by the following:") and cut out the new text, up to the next order, the start date or the signature. It is only accepted when both copies are the same, letter by letter and number by number, and when nothing seems to be missing.
7. **Is every change in the list?** Every sentence that orders a change needs its own line in Undoc's list. If one has none, Undoc adds a line for a person (version 2.1).

**The five more answers (version 4)** have their own rules: the department must fit the letters in the reference number, the Act must come from a sentence such as "in exercise of the powers conferred by" and be in a list of Acts, a deadline needs a sentence that says the reader must act by then, an exemption must be about the whole circular, and a changed number must be read the same way twice. [What they bring](#version-4-five-more-answers).

**Normal or strict checks.** A switch on the page makes Undoc more careful. With the strict checks, a person always looks at who must follow a circular, which documents it changes or replaces, and every rule change, also when the rules above accept them.

## Which version of a rule applies today?

RBI often changes one Direction many times in a year, and some changes start months later. Drop in all the circulars, choose a day, and Undoc shows which changes are in force, which start later and which were replaced, each with the sentence that proves it.

For every changed paragraph the page shows the new text, word for word, and marks what is different from the text before it.

RBI numbers its amendments ("Third Amendment", "Fourth Amendment"), so Undoc also notices when one is missing. Then the timeline is marked **Review** instead of **Accept**.

## What must my bank do?

A bank does not need every circular. Pick your type of bank or company, and Undoc lists the circulars on the page that apply to it: first what is coming up, with its date, then the time limits to keep, then the rest. Each line has the sentence that proves it, and one click puts the dates into Google Calendar or Outlook.

Patram reads nothing new for this. Plain rules ([`my_bank.py`](my_bank.py)) use the answers that Undoc already has: who must follow the circular, who does not have to, the title, the start date and the deadline.

- A circular is only left out when an answer that Undoc accepted proves it. For small finance banks, RBI/DOR/2025-26/380 is left out with RBI's own sentence: "'Commercial Banks' mean banking companies (other than Small Finance Banks, Payment Banks, and Local Area Banks)".
- When Undoc is not sure, the circular stands under **Maybe**, with the reason. It is never dropped.
- A title such as "Reserve Bank of India (Commercial Banks – ...) Directions" shows a rulebook for one type. Of the 459 other circulars, 76 are rulebooks for commercial banks. All 76 are labelled as meant for commercial banks only, and 61 of them have a twin for small finance banks.

[How well it works](#results-what-must-my-bank-do).

## What the page shows

Patram is always on the left, on blue. Undoc is always on the right, on white.

- **Results:** every answer is one small box. On the left is what Patram said, in red if it is wrong. On the right is what Undoc did with it. Point at a box to see both answers, or click it to open the circular. Below that: what happened to Patram's wrong answers, the stress test, and all numbers in a table. The big number is the score with the checks of today. The results of our fair tests, with the checks of that time, stand next to it. This is also where you switch to the strict checks.
- **Circulars:** one circular at a time. You see the page as Patram saw it, every answer from Patram, and what Undoc decided, with the reason and the sentence that proves it.
- **Rule timeline:** which version of a rule applies on a given day. Drag the line to another day.
- **My bank:** pick a type of bank or company, see the circulars that apply to it, and add their dates to your calendar.

"Right" and "Wrong" come from our answer key. A circular that is not in the key only gets Accept, Review and Abstain.

## A person settles the reviews

Every answer in **Review** has buttons:

- **Confirm:** the answer is right.
- **Correct:** give the right answer. For a rule change, give the place and the kind of change, or say that it is not a change.
- **Take Patram's answer:** when page 1 says nothing, but Patram found an answer on a later page.
- **Undo:** take the decision back.

Click an answer, and the picture next to it turns to the page where Patram read it.

Undoc's own score never changes. The person's answers are counted separately, and their boxes have a lighter colour. A wrong answer that Undoc accepted gets no buttons, because nobody is warned about it. That is why it counts as a silent error.

The decisions are saved in `reviews.jsonl` in `undoc-results.zip`, and `answers.csv` and `changes.csv` show them next to Undoc's answers. Drop the ZIP in again to go on later. The timeline uses the person's answers, so a timeline that waited for a person can become **Accept**.

## See it without a GPU

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py results/practice.jsonl
```

On Mac or Linux, write `.venv/bin/python` instead. Then open http://127.0.0.1:7860. To see the scores in the terminal:

```
.venv\Scripts\python evaluate.py results/practice.jsonl
```

## Read new circulars with Patram

**The page on your computer, Patram on Kaggle (free):**

1. Start the page: double-click `start.cmd` on Windows, or run `python app.py --open`.
2. On Kaggle, import `kaggle/undoc-model.ipynb`, choose GPU T4 x2, turn Internet on, add your Hugging Face token as the secret `HF_TOKEN`, and click Run All.
3. The notebook shows a link. Paste it into the page and drop in your PDFs. Patram needs about 8 minutes to load.

After each circular, Patram also answers the five more questions of version 4, about 20 seconds per page, and copies the pages with new texts (version 3). Every finished circular is saved on your computer, in `undoc-session/`. If Kaggle stops, run the notebook again and paste its new link: the page goes on where it was. The link holds a secret key, so do not share it.

**Everything on Kaggle:** import `kaggle/undoc-page.ipynb` in the same way. It shows a link to the page itself.

**On your own GPU:** install `requirements-patram.txt`, set `HF_TOKEN`, and run `python app.py --patram`.

**Stress test:** after reading, open **Results** and go down to the stress test. There is one button for each bad copy: phone photo, old fax and office stamp. Patram then reads every circular again as that bad copy. In a new session, drop your old `undoc-results.zip` first and then the same PDFs: they are not read again, and the buttons appear at once.

## Results

A silent error is a wrong answer or a wrong rule change that nobody is warned about. Every set of checks was locked before Patram's answers were seen.

| Test | How much | Silent errors, Patram alone | Silent errors, Patram + Undoc | Checks |
|---|---|---|---|---|
| **The first test** | 28 circulars | 40 | **9** | version 1 |
| The same as a phone photo | 28 circulars | 46 | 12 | version 1 |
| The same as an old fax | 28 circulars | 42 | 10 | version 1 |
| The same with an office stamp | 28 circulars | 45 | 11 | version 1 |
| Public benchmark beat-the-giant | 28 circulars | 33 | 8 | version 1 |
| **New circulars on the capital rule** | 12 circulars | 18 | **3** | version 2 |
| New texts, word for word: test circulars | 17 texts | 6 | 3 | version 3 |
| New texts, word for word: first 10 new circulars | 18 texts | 7 | 3 | version 3.1 |
| New texts, word for word: last 2 new circulars | 12 texts | 7 | 0 | version 3.2 |

### The first test

**Test: 28 other circulars, 219 answers.** The checks were locked before the test (see `LOCKED.md`). This is the first result, with version 1 of the checks. It stays here as it was. "Patram alone" means [Patram's first answer](#what-patram-alone-means).

| | Patram alone | Patram + Undoc |
|---|---|---|
| Right | 186 | 191 |
| Wrong, no warning | 33 | 5 |
| Sent to review | 0 | 23 |

**Rule changes in the same 28 circulars: 21.**

| | Patram alone | Patram + Undoc |
|---|---|---|
| Right | 16 | 17 |
| Wrong, no warning | 7 | 4 |
| Sent to review | 0 | 4 |

Undoc cut the wrong answers without a warning from 40 to 9. The goal was 0, so we missed it: **Accept is a strong sign, not a guarantee.** 89.5% of the 219 answers needed no person, and 97.4% of those were right.

To repeat it: `python evaluate_v1.py results/test.jsonl`

### The 9 that got through

| Circular | Undoc accepted | Correct answer | Why it got through |
|---|---|---|---|
| RBI/2025-26/99 | It changes the KYC Direction, 2016 | It changes four other Master Directions | The title is about KYC, and Undoc trusts a document that the title names |
| RBI/2026-27/02 | It changes the Master Direction on reporting under FEMA, 1999 | It changes nothing. It only mentions that document | Same reason |
| RBI/DOR/2025-26/121 | It changes the Branch Authorisation Directions, 2025 | It changes nothing. It repeals that document | Same reason. Undoc saw the conflict, but sent only the "replaces" answer to review |
| RBI/2026-27/07 | It is for Authorised Dealer Category-I banks | It is for all Authorised Persons | Undoc only checks that the answer is a kind of bank or company |
| RBI/2026-27/77 | It replaces the 2018 Directions on relief measures (RRBs), with their reference number | The same document | The answer is right. The scorer does not allow the extra reference number |
| RBI/2026-2027/231 | Paragraph 15 is replaced | Paragraph 170 is replaced | Undoc's own mistake. It read "sub-section A.15" as paragraph 15 |
| RBI/DOR/2025-26/119 | 19(4) is inserted | 19(5) is inserted (Undoc listed this too) | The sentence says "inserted after paragraph 19 (4)", and Undoc accepted the wrong one of the two numbers |
| RBI/DOR/2025-26/119 | 21(9) is inserted | 21(10) is inserted | Same reason |
| RBI/DOR/2026-27/207 | 10(2)(ii) is deleted | 10(2)(ii) and 10(2)(iii) are deleted | Right, but only half of the change. The other half went to review |

The scorer is strict with both sides. 2 of these 9 (RBI/2026-27/77 and RBI/DOR/2026-27/207) and 7 of Patram's 40 are right answers that are written differently from the answer key. The scorer was locked too, so they stay in the count.

### What "Patram alone" means

Patram reads page by page, so it can give several answers to one question. "Patram alone" is the first page that gives an answer. We also tried the most common answer and the last page, on the same saved answers. Both are worse for Patram:

| Wrong answers of Patram alone, without the rule changes | First page | Most common | Last page |
|---|---|---|---|
| Clean PDF, 28 circulars | 33 | 41 | 65 |
| Phone photo, 28 circulars | 38 | 46 | 69 |
| Old fax, 28 circulars | 37 | 45 | 67 |
| Office stamp, 28 circulars | 37 | 45 | 66 |

To repeat it: `python baselines.py results/test.jsonl results/stress.jsonl`

### Version 2 of the checks

After this result we looked for the same kinds of mistakes in 459 other RBI circulars. We found them there too, and wrote version 2 from those. We gave both versions the same answers, most of them wrong on purpose:

| On the 459 other circulars | Tried | Version 1 accepts | Version 2 accepts |
|---|---|---|---|
| Wrong: another place in the rule (6 kinds of mistakes) | 133 | 133 | 0 |
| Wrong: "it changes this document", but it only mentions, repeals or replaces it | 530 | 30 | 0 |
| Wrong: another kind of bank must follow it | 3,907 | 3,907 | 228 |
| Right answers | 942 | 895 | 889 |

This shows which mistakes are caught now, not how often Patram makes them.

On the 28 test circulars, version 2 lets 3 through instead of 9, and 88.1% of the answers need no person. All 3 are right answers that are written differently from the answer key. **But this is not a fair test:** the 28 told us where to look. The fair test comes next.

To repeat it: `python evaluate.py results/test.jsonl`

### The fair test of version 2: 12 new circulars

RBI changed the capital rule for commercial banks 13 times in 2026. One of these circulars is among the 28 above. Patram read the others only after version 2 was locked.

The locked answer key does not have RBI/2026-27/286 (the Twelfth Amendment, 7 October) and RBI/2026-27/297 (the Eleventh, 23 October), because they are newer. We wrote their correct answers on 26 December: for 286 after Patram had read it, for 297 before (`newest-*.csv`).

| 12 circulars: 96 answers, 37 rule changes | Patram alone | Patram + Undoc |
|---|---|---|
| Right answers | 85 | 88 |
| Right rule changes | 30 | 32 |
| Sent to a person | 0 | 8 answers, 5 rule changes |
| Wrong answers, no warning | 11 | 0 |
| Wrong rule changes, no warning | 7 | 1 |
| Rule changes that are not in the list, no warning | 0 | 2 |
| **Silent errors** | **18** | **3** |

92% of the answers needed no person, and all of those were right.

**The 3 that got through** are all rule changes. No wrong answer got through.

- RBI/2026-27/286 says "Paragraph 213 (2) (iv) (c), (d), and (e) shall be deleted". Patram copied this sentence correctly. Undoc took only the first of the three places from it, showed "213(2)(iv)(c) deleted", and accepted it. The page shows the full sentence next to it, but nothing warns the reader.
- RBI/2025-26/238 replaces Table 16 and note (b), both in paragraph 85(2). Patram listed both. Undoc took them for one change, so note (b) is not in its list.
- RBI/2026-27/297 replaces sub-paragraph (1) of paragraph 263. Patram listed this sentence, but gave the number of the order, 4(2), as the place. Undoc took it for the same change as "Paragraph 4 of Annex III", so it is not in its list either.

These are the numbers of version 2, as it was locked. What we added after it comes [below](#after-the-fair-test-version-21-and-the-strict-checks).

**How we count here.** The first test did not look for rule changes that are not in the list. Here they are silent errors, unless Undoc warns that changes may be missing. And when Patram lists the same right change twice, that is no mistake. With the count of the first test it would be 20 and 1. We wrote the new count before we looked at the last 2 circulars. After the score we found that it had missed paragraph 263(1), and made it stricter: 3 instead of 2 ([`LOCKED.md`](LOCKED.md)). In all other tests every count gives the same numbers.

One limit: these circulars all change the same rule, so they are more alike than the 28.

To repeat it: `python new_circulars.py results/timeline.jsonl`

### After the fair test: version 2.1 and the strict checks

All 3 mistakes are in the list of rule changes. So we made Undoc more careful in two ways.

**Version 2.1 looks for lost changes.** It goes again through every sentence that orders a change: those that Patram listed, and those in its copies of the pages (version 3). If a sentence has no line of its own in the list, Undoc adds one for a person. Version 2.1 never accepts anything, and it changes nothing that version 2 decided.

**The strict checks** are a switch on the page. Who must follow a circular, which documents it changes or replaces, and every rule change then always go to a person. These are the questions where wrong answers got through in our earlier tests.

| Silent errors | Patram alone | Version 2 | Version 2.1 | Strict checks |
|---|---|---|---|---|
| Practice: 9 circulars | 14 | 0 | 0 | 0 |
| 28 test circulars | 40 | 3 | 3 | 0 |
| The same as a phone photo | 46 | 6 | 6 | 0 |
| The same as an old fax | 42 | 6 | 6 | 0 |
| The same with an office stamp | 45 | 4 | 4 | 0 |
| New circulars, the first 10 | 11 | 2 | 1 | 0 |
| **New circulars, the last 2** | **7** | **1** | **0** | **0** |

**Only the last line is a fair test, and it is a small one:** 16 answers and 16 rule changes. We wrote version 2.1 and the strict checks after we had seen the first 10 new circulars, and before we looked at Patram's answers about the last 2 ([`LOCKED.md`](LOCKED.md)). All the others had shown us where to look.

**What they cost:**

- Version 2.1 adds 6 lines for a person in the 12 new circulars, and none in the other tests. 3 of them are changes that belong in the list. The other 3 are doubles, and a person has to take them out.
- With the strict checks, 38% to 40% of the answers and every rule change go to a person. With version 2.1 it is 4% to 13% of the answers.
- On the public benchmark the strict checks also let nothing through, but there 88 of the 112 answers go to a person. Three of its four questions are strict ones.

**The strict 0 is no promise.** We chose these questions because we had seen the mistakes there. All other answers, such as the start date, are still accepted without a person.

**The 1 that is left in version 2.1** is "(c), (d), and (e)" in RBI/2026-27/286. We found no second example like it in the 305 other amendments, so we had nothing to build a repair with, and it stays.

Those 305 amendments have 1,140 orders. Version 2 puts some of them together, and version 2.1 adds 17 lines there: 15 real changes and 2 headings. To see them: `python tests/every_change_on_archive.py beat-the-giant/data`

To repeat the table: `python versions.py`

### One more circular, two days old

On 26 December, when all checks were fixed, we dropped the newest circular we had on the page: RBI/DPSS/2026-27/485 of 24 December 2026, 15 pages, about payment systems. Patram read it in 5 minutes. We compared the 8 answers with the pages ourselves:

| | Patram alone | Undoc today | Strict checks |
|---|---|---|---|
| Right | 6 | 5 | 5 |
| Sent to a person | 0 | 2 | 3 |
| **Silent errors** | **2** | **1** | **0** |

**The mistake that got through is a new kind.** Page 13 says "the following circulars and guidelines issued by Reserve Bank stand repealed", and a table names 10 of them. Patram read this page and found nothing. Undoc believed that and showed "The circular does not say". Our rules check what Patram says. They do not notice what it overlooks. In the 49 circulars before, Patram never overlooked a replaced document that our key names.

The strict checks send this answer to a person. For the normal checks we have not repaired it. The way to do it is known: ask Patram again when it finds nothing, as we already do for the start date, and test that on other circulars.

One circular is an example, not a score. Patram's answers are in `results/december.jsonl`. Drop that file on the page to see it.

### The timeline with Patram's own answers

For each of the 448 days from 9 January 2026 to 1 April 2027 we compare the timeline of the capital rule with the one made from the answer key. A day is right when every circular stands where it belongs: in force, starting later, or replaced.

| 448 days | Right | Wrong, no warning | A person must look first |
|---|---|---|---|
| Patram alone | 35 | 413 | 0 |
| Patram + Undoc | 35 | 0 | 413 |
| After a person has settled 11 answers | 448 | 0 | 0 |

So Undoc never shows a wrong day as right, but on most days it first needs a person. When a person has settled 11 answers in 7 circulars, every day is right. In this table the person's answers come from the answer key. It has the 11 circulars in the locked key, without the two newest.

To repeat it: `python timeline_score.py results/timeline.jsonl results/test.jsonl`

### Version 3: the new text, word for word

Version 2 tells a bank *which* paragraph changed. Version 3 also shows the new text itself. This is harder: one wrong digit in a text of 500 words makes the whole text wrong. A text only counts as right when every letter and number is the same as on RBI's website.

"Patram alone" is what Patram answers when it is asked for the new text itself.

| New texts | | Right | Wrong, no warning | Sent to a person |
|---|---|---|---|---|
| Practice: 13 texts | Patram alone | 9 | 4 | 0 |
| | **Patram + Undoc, version 3** | **11** | **0** | **2** |
| Test 1: 17 texts in the test circulars | Patram alone | 11 | 6 | 0 |
| | **Patram + Undoc, version 3** | **13** | **3** | **1** |
| Test 2: 18 texts in the first 10 new circulars | Patram alone | 11 | 7 | 0 |
| | **Patram + Undoc, version 3.1** | **15** | **3** | **0** |
| Test 3: 12 texts in the last 2 new circulars | Patram alone | 4 | 7 | 0 |
| | **Patram + Undoc, version 3.2** | **5** | **0** | **6** |

All three tests are fair: each version was locked before anyone had looked at Patram's copies of those circulars. After test 1 and test 2 we repaired the mistake with the text of 305 other amendments, never with the circulars of the test, and went on with circulars that the new version had not seen.

**The 3 that got through in test 1** are all on one page of RBI/DOR/2025-26/119. There Patram also copied the printed line ends, so the order stood on two lines: "... shall be substituted by the" and "following, namely:". Our rules read only the first line and took the word "the" for the new text. Version 3.1 first puts the lines of a paragraph together again.

**The 3 that got through in test 2** are in RBI/2025-26/213, RBI/2025-26/256 and RBI/2026-27/111. RBI puts the name of the chapter in quotes there: "modify paragraph 84(6) in 'Chapter IV - Risk weighted assets (RWAs)' of the Directions as under:". Our rules took that name for the new text. In the 305 other amendments the same mistake was there 13 times, and we had not seen it. Version 3.2 knows that a name is not a new text.

**In test 3 nothing got through.** Undoc accepted 5 of the 12 texts, and all 5 are right. 6 went to a person. Most of them are long, up to 4,169 words with many tables, and the rules did not find a safe beginning or end. The last one is paragraph 263(1): its change is not in Undoc's list (see above), so there is no text either.

The 6 wrong texts of test 1 and test 2 are mistakes of our rules. Patram's copies of them are right. With version 3.2, all 48 texts of practice, test 1 and test 2 together give 46 right, 0 wrong and 2 for a person. **That is not a fair test**, because these texts showed us where to look.

**Our first way failed too.** On the practice circulars we first asked Patram for the new text itself, twice, and accepted it when both answers were the same. 6 of the 13 texts were wrong and got through. Patram copies almost every letter right, but it often stops too early or leaves out the number of the paragraph, and it does so both times. So now Patram only copies, and the rules decide where a text begins and ends.

To repeat it, with every version on every set: `python new_texts.py`

### Version 4: five more answers

We added these last, on 26 December. Patram answers one more question about every page, and plain rules decide ([`undoc_check4.py`](undoc_check4.py)):

| Question | Undoc accepts the answer only when |
|---|---|
| Department | it fits the letters in the reference number, such as DOR, DoS or DPSS. If Patram finds no department on the page, the letters decide |
| Act and section | the quoted sentence says that RBI issues the circular under this Act ("in exercise of the powers conferred by"), and the Act is in a list of 22 Acts, with its year. Undoc takes the Act and the sections from that sentence, not from Patram's short answer |
| Deadline | the quoted sentence gives the date or the time limit, and says that the reader must do something by then. A start date is no deadline, and an example does not count |
| Who does not have to follow it | the sentence leaves them out of the whole circular, not out of one rule, and they are a kind of bank or company |
| Old and new number | the sentence gives both numbers and changes a rule, and a second reading from another picture of the page gives the same numbers |

| Five more answers | Answers | Patram alone: wrong | With Undoc: silent errors | Sent to a person |
|---|---|---|---|---|
| Practice: 9 circulars, used to write the rules | 45 | 19 | 0 | 9 |
| **28 test circulars** | 140 | 34 | **1** | 15 |
| **12 new circulars** | 60 | 18 | **1** | 9 |
| The circular of 24 December | 5 | 2 | 0 | 2 |

**This is a fair test.** The questions, the rules and the answer key were locked at 18:41 IST, before anyone opened Patram's answers about these 41 circulars ([`LOCKED.md`](LOCKED.md)). We wrote the key ourselves from the text of the circulars, as for every other key.

**Of the 2 silent errors, one is a mistake of our key.** In RBI/DOR/2025-26/119 Undoc accepted two deadlines, "within four (4) calendar days" and "within three (3) calendar days". Both are in the circular, but our key has only the first, because we overlooked the second. The key stays locked, so it stays in the count.

**The other one is real.** RBI/2026-27/204 has 86 pages and two deadlines: "within a maximum of seven working days" and "within four months of the financial year-end". Patram found neither of them on any page, so Undoc said that the circular does not say. Undoc checks what Patram says, but it cannot see what Patram overlooks. The circular of 24 December showed the same weakness.

**What Undoc caught:**

- In 8 circulars Patram gave the start date as the deadline. Undoc saw that the sentence is about the start, and said that the circular sets no deadline. It was right every time.
- In 3 circulars Patram said that a risk weight went from 100 per cent to 125 per cent. The page gives only the new value, so all 3 went to a person.
- As the department, Patram gave something else 7 times: a reference number, "Chief General Manager", the slogan at the top of the page or a part of the title. All 7 went to a person.
- In the two circulars about UAPA, Patram gave an Act that is only mentioned. Both went to a person.

**What it costs:** 24 of the 200 answers go to a person, and 5 of them were right. Twice Patram copied only half a sentence or wrote a time limit that the rule cannot read. Twice the reference number of the Financial Markets Regulation Department looks like one of the Foreign Exchange Department. And once Patram wrote the right department in a short form ("Financial Inclusion & Development Dept") that Undoc does not know. The other 19 were wrong answers of Patram.

**The limits of this test:** most of these circulars have no deadline, no exemption and no changed number, so "none" is the right answer for most of them. Of the 40, only 6 have a deadline, 2 an exemption and 1 a table of changed limits. "Patram alone" is the first page that gives an answer. For the Act it is often wrong because Patram's own short answer leaves out the sections.

To repeat it: `python more_score.py results/more-test.jsonl results/test.jsonl results/timeline.jsonl results/december.jsonl`, and for practice `python more_score.py results/more-practice.jsonl results/practice.jsonl`

### Results: What must my bank do?

| What must my bank do? | Pairs of circular and type | Wrongly left out: Patram alone | Wrongly left out: with Undoc | Shown, but not for them: with Undoc |
|---|---|---|---|---|
| Practice: 9 circulars, used to write the rules | 99 | 0 | 0 | 0 |
| **28 test circulars** | 308 | 4 | **4** | 14 |
| **12 new circulars** | 132 | 1 | **0** | 10 |

For each circular and each of the 11 types, [`my_bank_score.py`](my_bank_score.py) makes three lists with the same rules: one from our answer key, one from Undoc's answers and one from Patram's own answers. A circular that the key's list shows and another list leaves out is a silent error, because nobody would look at it again.

**All 4 of Undoc's come from one answer.** RBI/2025-26/100 withdraws old circulars and names no reader. Patram said that "the Reserve Bank of India" must follow it, and the checks of version 2 accepted that, because the answer contains the word "bank". So the circular is listed for every type of bank, but left out for NBFCs, housing finance companies, All India financial institutions and asset reconstruction companies. Patram alone does the same.

**What Undoc caught:** in RBI/2026-27/204 Patram said that commercial banks do not have to follow it. Undoc did not accept that, so the circular stays in the list for commercial banks.

**What it costs:** 24 times a circular is shown although it is not for that type. All 24 are marked "maybe", never "yes". 21 of them come from two circulars: in RBI/DOR/2025-26/119 Patram wrote "CICs", which the rules do not know, and in RBI/2026-27/286 its answer went to a person. In the test circulars, the key itself leaves 88 of 308 pairs open, because names such as "Authorised Dealer Category-I banks" or "lead banks" may or may not include a type.

**This is no blind test.** The rules and the score were locked at 21:37 IST, before they were run on these 40 circulars ([`LOCKED.md`](LOCKED.md)). But we wrote the names of the readers after we had seen the readers in the answer key and the scores of the other questions. No bank has checked yet which name includes which type.

To repeat it: `python my_bank_score.py results/test.jsonl results/timeline.jsonl results/more-test.jsonl`, and for practice `python my_bank_score.py results/practice.jsonl results/more-practice.jsonl`

### About the lock

- Version 1 was locked at 15:00 and, after a bug fix, again at 16:08. Both times it lets the same 9 through. The second lock accepts one more correct rule change.
- Patram read these 28 circulars with a copy of the code from before the lock. Its questions were the same, but it had an older rule for when to ask for the start date again. For one circular it asked again where the locked version would not. Without those 3 extra answers, the score is the same.

### Stress test: bad copies of the same 28 circulars

Patram read the 28 circulars again as a phone photo, as an old fax and with an office stamp. The checks are version 1, locked before the test.

| Copy | Silent errors, Patram alone | Silent errors, Patram + Undoc | Sent to a person |
|---|---|---|---|
| Clean PDF | 40 | 9 | 27 |
| Phone photo | 46 | 12 | 30 |
| Old fax | 42 | 10 | 25 |
| Office stamp | 45 | 11 | 29 |

A silent error is a wrong answer or a wrong rule change that nobody is warned about. The bad copies made Patram a little worse. No wrong number, date or start date got through on any copy.

Most of the mistakes that got through are the same as on the clean PDF: 8 on the phone photo, 7 on the old fax and 9 with the office stamp. These are the others:

| Circular | Copy | Undoc accepted | Correct answer |
|---|---|---|---|
| RBI/2026-2027/231 | Photo, fax | It is for "all NBFCs, excluding Mortgage Guarantee Companies" and others | It is for Housing Finance Companies |
| RBI/DOR/2025-26/139 | Photo, stamp | It is for "Banks" | It is for Non-Operative Financial Holding Companies |
| RBI/DOR/2026-27/208 | Photo, stamp | Paragraph 4(2) is replaced | Paragraph 37(7) is replaced. 4(2) is the number of the order itself |
| RBI/2026-27/07 | Fax | It replaces Circular No. 23 of 2022 | It replaces Circular No. 01 of 2025 |
| RBI/2026-27/10 | Fax | The right document, with a few extra words | The scorer does not allow the extra words |
| RBI/2025-26/264 | Photo | Lead Banks, with "Chairman / Managing Director" in front | The scorer does not allow the extra words |

The fax, the stamp and the first 4 phone photos were read on 24 December, with the same copy of the code as the clean PDFs. The other 24 phone photos were read on 25 December, with the locked code. The questions were the same.

With version 2 (not a fair test on these 28): phone photo 6, old fax 6, office stamp 4.

To repeat it: `python evaluate_v1.py results/test.jsonl results/stress.jsonl`

### Public benchmark: beat-the-giant

[beat-the-giant](https://github.com/BiplawSingh/beat-the-giant) by Biplaw Singh asks the same kind of questions about RBI circulars. Its answers were written by someone else, and we use its own rules to decide what is right.

**We can only use a part of it.** It has 101 test documents. 71 of them helped us to write the checks (9 practice circulars, and 62 of the 459 others), so scoring those would not be fair. 2 are in our timeline set, which Patram had not read at that time. That leaves 28, the same 28 test circulars as above. The checks are version 1, locked before any answer about them was seen. For each circular we compare 4 answers: who must follow it, what it changes, what it replaces, and when it starts.

| 28 circulars, 112 answers | Right | Wrong, no warning | Sent to a person |
|---|---|---|---|
| Patram alone | 79 | 33 | 0 |
| **Patram + Undoc** | **83** | **8** | **21** |
| GPT-5.4 mini, with a guide | 109 | 3 | 0 |
| GPT-5.4 mini | 104 | 8 | 0 |
| GPT-4o mini | 104 | 8 | 0 |
| Llama 3.1 8B, trained on RBI circulars | 103 | 9 | 0 |
| gpt-oss-120b | 99 | 13 | 0 |

Undoc cuts Patram's silent errors from 33 to 8. Of the 21 answers it sent to a person, 15 were really wrong. The best GPT is still ahead of us: it has fewer silent errors and more right answers. The other models had an easier input, the text of RBI's website (the first 4,800 and the last 1,600 characters), while Patram reads pictures of the pages. They also had no way to say that they were not sure.

The 8 that got through:

- **4 real mistakes**, all in the list above: RBI/2025-26/99, RBI/2026-27/02, RBI/2026-27/07 and RBI/DOR/2025-26/121.
- **3 answers where the benchmark says that there is none:** RBI/2025-26/100 ("the Reserve Bank of India" must follow it, and it replaces "9445 circulars listed in the Annex") and RBI/DOR/2025-26/380 (it replaces "the existing Directions, instructions, and guidelines on the subject").
- **1 difference in wording:** RBI/2025-26/264 is for "Lead Banks", and Patram wrote "Lead Banks Concerned".

With version 2 (not a fair test on these 28): 84 right, 4 wrong, 24 sent to a person. With the strict checks (not a fair test either): 24 right, 0 wrong, 88 sent to a person.

To repeat it:

```
git clone https://github.com/BiplawSingh/beat-the-giant
git -C beat-the-giant checkout 47b395c
python benchmark.py beat-the-giant
```

### Practice

**9 circulars, 71 answers.** The checks were built with these, so this is not the real test.

| | Patram alone | Patram + Undoc |
|---|---|---|
| Right | 63 | 68 |
| Wrong, no warning | 8 | 0 |
| Sent to review | 0 | 3 |

## Next steps

1. **What Patram overlooks.** Ask again when it finds no replaced document, as we already do for the start date.
2. **RBI is never the reader.** In RBI/2025-26/100 Patram named the Reserve Bank of India as the reader, and the checks accepted it. A rule that ignores RBI's own name would keep that circular in every list.
3. **Several places in one order.** "(c), (d), and (e) shall be deleted" must become three lines.
4. **More rulebooks,** and a warning when a new circular changes a rule that a bank follows.

## Tests

```
python tests/test_checks.py                                  # the checks, the scores, the timeline and a person's review. Nothing to install
python tests/test_bridge.py                                  # the link between the page and Kaggle
python tests/test_page.py                                    # the first result and the page pictures that the page shows
python tests/standin.py                                      # try the page without a GPU
python tests/start_rule_on_archive.py beat-the-giant/data    # the start-date rule on 459 other circulars
python tests/version_2_on_archive.py beat-the-giant/data     # version 1 and version 2 on the same circulars
python tests/every_change_on_archive.py beat-the-giant/data  # which rule changes version 2.1 adds to the list
python tests/version_3_on_archive.py beat-the-giant/data     # where a new text begins and ends, on 305 of them
python tests/line_ends_on_archive.py beat-the-giant/data     # the same with printed line ends, version 3 and version 3.1
python tests/quoted_names_on_archive.py beat-the-giant/data  # what version 3.2 decides differently
python tests/my_bank_on_archive.py beat-the-giant/data       # the names of readers in "What must my bank do?"
```

The last seven use the circulars in [beat-the-giant](https://github.com/BiplawSingh/beat-the-giant). With the right sentence, 396 of 415 start dates are accepted. With 4,693 sentences that do not prove the start date, a wrong date is never accepted.

## Files

| File | What it does |
|---|---|
| `prompts.py` | The questions for Patram |
| `patram.py` | Loads Patram and asks one question about one page |
| `read_circular.py` | Reads one circular, and asks again only when it is needed |
| `undoc_check.py` | The checks, version 2 |
| `undoc_check_v1.py`, `evaluate_v1.py` | Version 1 of the checks, to repeat the first result. The page shows that result too |
| `every_change.py` | Version 2.1: an extra line for every rule change that is not in the list |
| `strict.py` | The strict checks: which answers always go to a person |
| `more_fields.py` | Version 4: the five more questions for Patram |
| `undoc_check4.py` | Version 4: the rules for the five more answers |
| `more_score.py`, `more-answer-key.csv` | Version 4: are the five more answers right? |
| `my_bank.py` | What must my bank do? The rules: does a circular apply to a type of bank or company? |
| `my_bank_list.py` | The list for one type, in order of its dates, and the calendar file |
| `my_bank_score.py` | Is a circular ever left out of a list wrongly? |
| `wording.py` | Version 3: Patram copies the pages with new texts, twice |
| `undoc_check3.py` | Version 3: finds the new text in the copies and decides if it can be trusted |
| `line_ends.py` | Version 3.1: puts the lines of a paragraph together again when Patram kept the printed line ends |
| `quoted_names.py` | Version 3.2: the name of a chapter in quotes is not the new text |
| `evaluate.py` | Judges and scores saved answers |
| `wording_score.py`, `new_texts.py` | Is the new text the same as on RBI's website, letter by letter? `new_texts.py` shows every version on every set |
| `new_circulars.py` | The fair test of version 2: all new circulars on the capital rule, counted strictly |
| `versions.py` | Version 2, version 2.1 and the strict checks on every saved test |
| `newest.py`, `newest-*.csv` | The two newest circulars on the capital rule, with their own answer key |
| `benchmark.py` | Our score on the public benchmark beat-the-giant |
| `baselines.py` | Is "Patram alone" fair? Three ways to pick one answer from several pages |
| `timeline.py` | Which version of a rule applies on a given day |
| `timeline_score.py` | Is that timeline right, on every day from January 2026 to April 2027? |
| `review.py` | A person confirms or corrects what Undoc sent to review |
| `damage.py` | Stress test: phone photo, old fax, office stamp |
| `app.py`, `page.html`, `start.cmd` | The page, and a starter for Windows |
| `bridge.py`, `link.py` | The link between the page on your computer and Patram on Kaggle |
| `kaggle/` | The two notebooks. After changing a file, `python kaggle/pack.py` puts it into them |
| `tests/` | Tests that need no GPU |
| `results/` | Every raw answer from Patram, so the scores can be repeated |
| `docs/` | The write-up (2 pages), and the picture at the top of this file |

## Data and credits

- RBI circulars are public documents from [rbi.org.in](https://www.rbi.org.in). They are not included here. The links are in `rbi-circulars-answer-key.csv` and `newest-circulars-answer-key.csv`.
- `archive.csv` (numbers and dates of 459 circulars) comes from the `biplaw/rbi-amendment-extraction` dataset. Its labels are CC BY 4.0. The answer keys were made for this project from the text of the same circulars.
- `benchmark.py` uses the labels (CC BY 4.0) and the scorer (MIT) of [beat-the-giant](https://github.com/BiplawSingh/beat-the-giant). They are not copied here.
- Patram 1.5 7B is by BharatGen (Apache 2.0).
- Our own code has the MIT licence, see `LICENSE`.
