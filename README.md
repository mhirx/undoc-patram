<div align="center">

# Undoc + Patram

### No wrong answer about an RBI circular without a warning

Patram 1.5 reads the circular. Undoc checks every answer with plain rules. A person decides only the doubtful ones.

[![Track 3: Zero silent errors](https://img.shields.io/badge/Track_3-Zero_silent_errors-257de0?style=flat-square)](#-results-at-a-glance) [![Reads with Patram 1.5 7B](https://img.shields.io/badge/reads_with-Patram_1.5_7B-1f2328?style=flat-square)](#what-patram-reads) [![Checks: plain rules, no second AI](https://img.shields.io/badge/checks-plain_rules,_no_second_AI-1f9d57?style=flat-square)](#what-undoc-checks) [![Scores repeat without a GPU](https://img.shields.io/badge/scores-repeat_without_a_GPU-8250df?style=flat-square)](#-results-in-detail) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-6e7681?style=flat-square)](LICENSE)

Patram Innovision Hackathon · Track 3 "Zero silent errors" · Team [@mhirx](https://github.com/mhirx) and [@purooshottamdineshwar](https://github.com/purooshottamdineshwar)

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/results-dark.svg">
  <img alt="Silent errors per test, Patram alone and Patram + Undoc. First test 40 and 9, phone photo 46 and 12, old fax 42 and 10, office stamp 45 and 11, public RBI dataset 33 and 8, new circulars 18 and 3, 12 newest circulars 35 and 5, new texts 20 and 6, five more answers 52 and 2, bank lists 5 and 4." src="docs/results-light.svg" width="880">
</picture>

</div>

## ⚡ In one minute

| 🔎 The problem | ✅ What Undoc does |
|---|---|
| Patram 1.5 copies printed numbers, dates and titles very well. But when a page does not say something, it often guesses, and nothing warns the reader. We call this a **silent error**. | Every answer gets 🟢 **Accept**, 🟡 **Review** (a person looks at it) or ⚪ **Abstain** (the circular does not say), from plain rules and the sentence that proves it. There is no second AI. |
| **🏦 What a bank gets** | **📊 The result** |
| Which version of a rule applies on any day, the new text of a changed rule word for word, and the circulars for its own type of bank, with their dates in a calendar file. | On the 12 newest circulars, a fair test of everything, Undoc accepted 85% of the answers, all of them right, and sent 4% to a person. In every test it cut the silent errors by 70% to 96%. We did not reach zero, and every mistake is listed below. |

## 📊 Results at a glance

🔴 A **silent error** is a wrong answer, or a wrong rule change, that nobody is warned about. 🟡 A review costs a person a minute. Every set of checks was locked before Patram's answers about the test circulars were seen ([`LOCKED.md`](LOCKED.md)).

| Test | Size | Patram alone | 🔴 Patram + Undoc | Fewer | 🟡 Sent to a person |
|:---|:---|---:|---:|---:|---:|
| **First test** | 28 circulars | 40 | **9** | −78% | 27 |
| Bad copy: phone photo | same 28 | 46 | **12** | −74% | 30 |
| Bad copy: old fax | same 28 | 42 | **10** | −76% | 25 |
| Bad copy: office stamp | same 28 | 45 | **11** | −76% | 29 |
| Public RBI dataset, answers by someone else | same 28 | 33 | **8** | −76% | 21 |
| **New circulars on the capital rule** | 12 circulars | 18 | **3** | −83% | 13 |
| **12 newest circulars, taken in order** | 12 circulars | 35 | **5** | −86% | 11 |
| New texts, word for word | 47 texts | 20 | **6** | −70% | 7 |
| Five more answers per circular | 200 answers | 52 | **2** | −96% | 24 |
| What must my bank do? Circulars left out of a list | 440 pairs | 5 | **4** | −20% | 24 extra "maybe" |

### The trade-off: accepted answers against reviews

This is what Track 3 asks for: how many answers Undoc accepts, how many of those are right, and how many it sends to a person. For the answers to the first eight questions:

| Test | Patram alone:<br>right | Undoc: accepted ·<br>right among accepted ·<br>sent to a person | Strict checks: accepted ·<br>right among accepted ·<br>sent to a person |
|:---|---:|---:|---:|
| 28 test circulars (version 1, locked before) | 84.9% | 78% · 97.1% · 10.5% | 58% · 100% · 38.8% |
| Bad copy: phone photo | 82.6% | 78% · 95.9% · 11.4% | 58% · 100% · 38.8% |
| Bad copy: old fax | 83.1% | 78% · 95.3% · 10.5% | 58% · 100% · 38.8% |
| Bad copy: office stamp | 83.1% | 78% · 96.5% · 11.9% | 58% · 100% · 39.3% |
| 12 new circulars (version 2, locked before) | 88.5% | 82% · 100% · 8.3% | 60% · 100% · 39.6% |
| **12 newest circulars (every check locked before)** | 94.8% | **85% · 100% · 4.2%** | 62% · 100% · 37.5% |

The rest are answers where Undoc says that the circular does not say (abstain). Among those, 1 of 10 was wrong on the 12 newest, and none on the 28. The strict checks were chosen after we had seen the mistakes of the first rows, so for them only the last row is a fair test. To repeat it: `python tradeoff.py`

> [!IMPORTANT]
> **We did not reach zero.** Accept is a strong sign, not a guarantee. Every mistake that got through is listed in [Results in detail](#-results-in-detail).

> [!TIP]
> **Repeat every score with one command, without a GPU.** Every raw answer from Patram is saved in `results/`. You only need Python, nothing to install. It runs all 12 evaluations in about 10 seconds:
> ```
> git clone https://github.com/mhirx/undoc-patram && cd undoc-patram
> python run_evaluation.py
> ```

**Contents** · [How it works](#-how-it-works) · [What the page does](#-what-the-page-does) · [Try it](#-try-it) · [Results in detail](#-results-in-detail) · [How we kept the tests fair](#-how-we-kept-the-tests-fair) · [What we did not solve](#-what-we-did-not-solve) · [Tests and files](#-tests-and-files) · [Credits](#-data-credits-and-licence)

---

## 🔧 How it works

```mermaid
flowchart LR
    pdf["RBI circular, PDF"] --> patram["Patram 1.5 reads<br>every page as a picture"]
    patram --> undoc{"Undoc checks<br>every answer<br>with plain rules"}
    undoc -->|"a sentence proves it"| accept["Accept"]
    undoc -->|"in doubt"| review["Review:<br>a person decides"]
    undoc -->|"the circular does not say"| abstain["Abstain"]
    accept --> out["The page, the rule timeline,<br>My bank and its calendar file"]
    review --> out
    abstain --> out
    classDef doc fill:#ffffff,stroke:#525a80,color:#12163a
    classDef patram fill:#d9e0ff,stroke:#2132ad,color:#12163a
    classDef undoc fill:#12163a,stroke:#12163a,color:#ffffff
    classDef accept fill:#d9f2e3,stroke:#1f9d57,color:#0d6636
    classDef review fill:#ffecc2,stroke:#f5a81c,color:#7a4800
    classDef abstain fill:#eef1ff,stroke:#8f97b5,color:#525a80
    class pdf,out doc
    class patram patram
    class undoc undoc
    class accept accept
    class review review
    class abstain abstain
```

### What Patram reads

Patram 1.5 7B does all the reading, from pictures of the pages. No other AI model is used, and the text inside the PDF is never read.

1. **The top of page 1, enlarged:** RBI number, reference number and issue date.
2. **Every page:** the same three again, the title, who must follow it, which document it changes, which document it replaces and when it starts, with the sentences that say so.
3. **Only when it is needed:** the start date again, if no sentence proves it yet. If the circular changes another document, every rule change: where, what kind, and the sentence that orders it. Both questions are also asked about page breaks, with the bottom of one page and the top of the next in one picture.
4. **The new text of a changed rule (version 3):** Patram copies the whole page with the order, letter by letter, twice: from the page as it is, and from the page without its white edges, so the letters are larger. If the new text goes on, it copies the next page too.
5. **Five more answers (version 4):** the department, the Act and section behind the circular, a deadline, who does not have to follow it, and a number that it changes, each with the sentence that says so.

The 28 test circulars have 83 pages. Steps 1 to 3 took 274 questions and 38 minutes on Kaggle's free GPUs.

### What Undoc checks

Plain rules, no AI. An answer is accepted only when it passes every check that applies to it.

| Check | What it means |
|---|---|
| **It fits the other circulars** | RBI numbers its circulars in order, so the number and the date must fit between 459 other circulars |
| **Two readings agree** | The number, the reference and the date are read twice, from two different pictures of the page |
| **A sentence proves it** | A start date, a replaced document or a rule change needs a quoted sentence that really says so. The sentence also decides the place: "A new paragraph 12(10) shall be inserted after paragraph 12(9)" is about 12(10), even if Patram says 12(9) |
| **The changed document is really changed** | It must be named in a title that says "Amendment", or in a rule change with proof. A document that is only mentioned goes to review |
| **It fits the title** | "Who must follow it" may not name another kind of bank than the title does |
| **The new text is exact** | The rules find the order in Patram's copy ("Paragraph 49 shall be substituted by the following:") and cut out the new text. It is accepted only when both copies are the same, letter by letter, and nothing seems to be missing |
| **Every change is in the list** | Every sentence that orders a change needs its own line. If one has none, Undoc adds a line for a person (version 2.1) |
| **Five more answers** | The department must fit the letters of the reference number. The Act must come from "in exercise of the powers conferred by" and be in a list of 22 Acts. A deadline needs a sentence that says the reader must act by then. An exemption must be about the whole circular. A changed number must be read the same way twice |

**Normal or strict checks.** A switch on the page makes Undoc more careful. With the strict checks, a person always looks at who must follow a circular, which documents it changes or replaces, and every rule change, also when the rules accept them.

## 💻 What the page does

![The page: the circular on the left, Patram's answers in the middle, Undoc's decisions on the right](docs/page.png)

<sub>RBI/DOR/2026-27/208: Patram's first answer was "immediate". Undoc accepts a start date only with a sentence that proves it, and the sentence on page 2 says 1 April 2027.</sub>

Patram is always on the left, on blue. Undoc is always on the right, on white.

| View | What you see |
|---|---|
| **Results** | Every answer as one small box: what Patram said (red if wrong) and what Undoc did with it. Point at a box to see both answers, click it to open the circular. Below: what happened to Patram's wrong answers, the stress test, all numbers in a table, and the switch to the strict checks |
| **Circulars** | One circular at a time: the page as Patram saw it, every answer from Patram, and what Undoc decided, with the reason and the sentence that proves it |
| **Rule timeline** | Which version of a rule applies on a given day. Drag the line to another day |
| **My bank** | Pick a type of bank or company and see the circulars that apply to it, with their dates. One click puts the dates into Google Calendar or Outlook |

"Right" and "Wrong" come from our answer key. A circular that is not in the key only gets Accept, Review and Abstain.

### Which version of a rule applies today?

RBI often changes one Direction many times in a year, and some changes start months later. Drop in all the circulars, choose a day, and Undoc shows which changes are in force, which start later and which were replaced, each with the sentence that proves it. For every changed paragraph it shows the new text word for word, and marks what is different from the text before it.

RBI numbers its amendments ("Third Amendment", "Fourth Amendment"), so Undoc notices when one is missing. Then the timeline is marked **Review** instead of **Accept**.

### What must my bank do?

Pick your type of bank or company, and Undoc lists the circulars on the page that apply to it: first what is coming up, with its date, then the time limits to keep, then the rest. Each line has the sentence that proves it. Patram reads nothing new for this. Plain rules ([`my_bank.py`](my_bank.py)) use the answers Undoc already has.

- A circular is only left out when an answer that Undoc accepted proves it. For small finance banks, RBI/DOR/2025-26/380 is left out with RBI's own sentence: "'Commercial Banks' mean banking companies (other than Small Finance Banks, Payment Banks, and Local Area Banks)".
- When Undoc is not sure, the circular stands under **Maybe**, with the reason. It is never dropped.
- A rulebook for one type, such as "Reserve Bank of India (Commercial Banks – ...) Directions", is left out for the other types. In the 459 other circulars, all 76 rulebooks for commercial banks are meant for commercial banks only.

### A person settles the reviews

<details>
<summary>Confirm, Correct, Take Patram's answer, Undo</summary>

Every answer in **Review** has buttons:

- **Confirm:** the answer is right.
- **Correct:** give the right answer. For a rule change, give the place and the kind of change, or say that it is not a change.
- **Take Patram's answer:** when page 1 says nothing, but Patram found an answer on a later page.
- **Undo:** take the decision back.

Click an answer, and the picture next to it turns to the page where Patram read it.

Undoc's own score never changes. The person's answers are counted separately, and their boxes have a lighter colour. A wrong answer that Undoc accepted gets no buttons, because nobody is warned about it. That is why it counts as a silent error.

The decisions are saved in `reviews.jsonl` in `undoc-results.zip`, and `answers.csv` and `changes.csv` show them next to Undoc's answers. Drop the ZIP in again to go on later. The timeline uses the person's answers, so a timeline that waited for a person can become **Accept**.

</details>

## 🚀 Try it

### See it without a GPU

Run these in the folder with `app.py` in it. A ZIP from GitHub unpacks into `undoc-patram-main\undoc-patram-main`, so go into the inner one first.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py --all --open
```

On Mac or Linux, write `.venv/bin/python` instead. The page opens at http://127.0.0.1:7860 with **every saved answer of Patram**: all 62 circulars of our tests, their bad copies, the five more answers and the new texts. Next time, `start.cmd` (or `python app.py --open`) opens it again as you left it.

The PDFs of all 62 circulars are in [`circulars/`](circulars/), from RBI's website and unchanged, so the page also shows every page as Patram saw it.

### Read new circulars with Patram

The [web demo](https://mhirx.github.io/undoc-patram/) works without a GPU for all 62 saved circulars. To read a new PDF, use the same model notebook with either the demo or the local app.

1. Open the web demo or start the local app with `python app.py --open` or `start.cmd` on Windows.
2. [Download the model notebook](https://github.com/mhirx/undoc-patram/raw/refs/heads/main/kaggle/undoc-model.ipynb) and import it into a fresh Kaggle session. Choose GPU T4 x2, enable Internet and add your Hugging Face token as the secret `HF_TOKEN`. The account must have [Patram access](https://huggingface.co/bharatgenai/Patram1.5-7B).
3. In the Kaggle editor, click **Run All**. Copy the full private link from step 2 into Undoc and click **Connect**. Keep Kaggle open while Patram loads, which can take about 8 minutes.
4. Drop public RBI PDFs onto the page. Patram reads them on Kaggle. Undoc checks the returned answers in your browser or local app.

In the web demo, **Cancel PDF** skips the current circular and continues with the next one. The updated notebook finishes any model call already in progress and skips the remaining questions for that file. **Stop after this one** clears the rest of the queue.

The web demo keeps your uploads and reviews in the current tab. **Download results** before reloading. The local app saves completed circulars in `undoc-session/`. If Kaggle stops, run the notebook again and paste the new link. Keep the link private, clear cell outputs before sharing, and stop the Kaggle GPU session when finished.

<details>
<summary>Everything on Kaggle, your own GPU, and the stress test</summary>

- **Everything on Kaggle:** import `kaggle/undoc-page.ipynb` in the same way. It shows a link to the page itself.
- **On your own GPU:** install `requirements-patram.txt`, set `HF_TOKEN`, and run `python app.py --patram`. Patram needs about 20 GB of GPU memory.
- **Stress test:** after reading, open **Results** and go down to the stress test. There is one button for each bad copy: phone photo, old fax and office stamp. Patram then reads every circular you added on the page again, as that bad copy. In a new session, drop your old `undoc-results.zip` first and then the same PDFs: they are not read again, and the buttons appear at once.

</details>

## 🔬 Results in detail

Every test below was scored once, with checks that were locked before the test. "Patram alone" is Patram's first answer, without any check. Why the first is explained under the first test.

### The first test: 28 circulars

**219 answers and 21 rule changes, version 1 of the checks.** This is the first result. It stays here as it was.

| 219 answers | Patram alone | Patram + Undoc |
|---|---:|---:|
| ✅ Right | 186 | 191 |
| 🔴 Wrong, no warning | 33 | **5** |
| 🟡 Sent to a person | 0 | 23 |

| 21 rule changes | Patram alone | Patram + Undoc |
|---|---:|---:|
| ✅ Right | 16 | 17 |
| 🔴 Wrong, no warning | 7 | **4** |
| 🟡 Sent to a person | 0 | 4 |

Undoc cut the silent errors from 40 to 9. 89.5% of the 219 answers needed no person, and 97.4% of those were right. To repeat it: `python evaluate_v1.py results/test.jsonl`

<details>
<summary><b>The 9 that got through</b></summary>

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

</details>

<details>
<summary><b>What "Patram alone" means</b></summary>

Patram reads page by page, so it can give several answers to one question. "Patram alone" is the first page that gives an answer. We also tried the most common answer and the last page, on the same saved answers. Both are worse for Patram:

| Wrong answers of Patram alone, without the rule changes | First page | Most common | Last page |
|---|---:|---:|---:|
| Clean PDF, 28 circulars | 33 | 41 | 65 |
| Phone photo, 28 circulars | 38 | 46 | 69 |
| Old fax, 28 circulars | 37 | 45 | 67 |
| Office stamp, 28 circulars | 37 | 45 | 66 |

To repeat it: `python baselines.py results/test.jsonl results/stress.jsonl`

</details>

<details>
<summary><b>Version 2: what we learned from the 9</b></summary>

After this result we looked for the same kinds of mistakes in 459 other RBI circulars. We found them there too, and wrote version 2 from those. We gave both versions the same answers, most of them wrong on purpose:

| On the 459 other circulars | Tried | Version 1 accepts | Version 2 accepts |
|---|---:|---:|---:|
| Wrong: another place in the rule (6 kinds of mistakes) | 133 | 133 | 0 |
| Wrong: "it changes this document", but it only mentions, repeals or replaces it | 530 | 30 | 0 |
| Wrong: another kind of bank must follow it | 3,907 | 3,907 | 228 |
| Right answers | 942 | 895 | 889 |

This shows which mistakes are caught now, not how often Patram makes them. On the 28 test circulars, version 2 lets 3 through instead of 9, and 88.1% of the answers need no person. All 3 are right answers that are written differently from the answer key. **But this is not a fair test:** the 28 told us where to look. To repeat it: `python evaluate.py results/test.jsonl`

</details>

<details>
<summary><b>About the lock</b></summary>

- Version 1 was locked at 15:00 and, after a bug fix, again at 16:08 on 24 December. Both times it lets the same 9 through. The second lock accepts one more correct rule change.
- Patram read these 28 circulars with a copy of the code from before the lock. Its questions were the same, but it had an older rule for when to ask for the start date again. For one circular it asked again where the locked version would not. Without those 3 extra answers, the score is the same.

</details>

### The fair test of version 2: 12 new circulars

RBI changed the capital rule for commercial banks 13 times in 2026. One of these circulars is among the 28 above. Patram read the other 12 only after version 2 was locked.

| 12 circulars: 96 answers, 37 rule changes | Patram alone | Patram + Undoc |
|---|---:|---:|
| ✅ Right answers | 85 | 88 |
| ✅ Right rule changes | 30 | 32 |
| 🟡 Sent to a person | 0 | 8 answers, 5 rule changes |
| 🔴 Wrong answers, no warning | 11 | 0 |
| 🔴 Wrong rule changes, no warning | 7 | 1 |
| 🔴 Rule changes that are not in the list, no warning | 0 | 2 |
| **🔴 Silent errors** | **18** | **3** |

92% of the answers needed no person, and all of those were right. **The 3 that got through are all rule changes. No wrong answer got through.**

- RBI/2026-27/286 says "Paragraph 213 (2) (iv) (c), (d), and (e) shall be deleted". Patram copied this sentence correctly. Undoc took only the first of the three places from it, showed "213(2)(iv)(c) deleted", and accepted it.
- RBI/2025-26/238 replaces Table 16 and note (b), both in paragraph 85(2). Patram listed both. Undoc took them for one change, so note (b) is not in its list.
- RBI/2026-27/297 replaces sub-paragraph (1) of paragraph 263. Patram gave the number of the order, 4(2), as the place. Undoc took it for the same change as "Paragraph 4 of Annex III", so it is not in its list either.

To repeat it: `python new_circulars.py results/timeline.jsonl`

<details>
<summary>The answer key of the two newest, and how we count here</summary>

The locked answer key does not have RBI/2026-27/286 (the Twelfth Amendment, 7 October) and RBI/2026-27/297 (the Eleventh, 23 October), because they are newer. We wrote their correct answers on 26 December: for 286 after Patram had read it, for 297 before (`newest-*.csv`).

The first test did not look for rule changes that are not in the list. Here they are silent errors, unless Undoc warns that changes may be missing. And when Patram lists the same right change twice, that is no mistake. With the count of the first test it would be 20 and 1. We wrote the new count before we looked at the last 2 circulars. After the score we found that it had missed paragraph 263(1), and made it stricter: 3 instead of 2 ([`LOCKED.md`](LOCKED.md)). In all other tests every count gives the same numbers.

One limit: these circulars all change the same rule, so they are more alike than the 28.

</details>

### After the fair test: version 2.1 and the strict checks

All 3 mistakes are in the list of rule changes, so we made Undoc more careful in two ways.

- **Version 2.1 looks for lost changes.** It goes again through every sentence that orders a change. If one has no line of its own in the list, Undoc adds a line for a person. It never accepts anything, and it changes nothing that version 2 decided.
- **The strict checks** are a switch on the page. Who must follow a circular, which documents it changes or replaces, and every rule change then always go to a person.

| Silent errors | Patram alone | Version 2 | Version 2.1 | Strict checks |
|---|---:|---:|---:|---:|
| Practice: 9 circulars | 14 | 0 | 0 | 0 |
| 28 test circulars | 40 | 3 | 3 | 0 |
| The same as a phone photo | 46 | 6 | 6 | 0 |
| The same as an old fax | 42 | 6 | 6 | 0 |
| The same with an office stamp | 45 | 4 | 4 | 0 |
| New circulars, the first 10 | 11 | 2 | 1 | 0 |
| **New circulars, the last 2** | **7** | **1** | **0** | **0** |

> [!WARNING]
> **Only the last line is a fair test, and it is a small one:** 16 answers and 16 rule changes. We wrote version 2.1 and the strict checks after we had seen the first 10 new circulars, and before we looked at Patram's answers about the last 2. All the others had shown us where to look.

<details>
<summary>What they cost, and what is left</summary>

**What they cost:** version 2.1 adds 6 lines for a person in the 12 new circulars, and none in the other tests. 3 of them belong in the list, the other 3 are doubles. With the strict checks, 38% to 40% of the answers and every rule change go to a person, against 4% to 13% of the answers with version 2.1. On the public dataset the strict checks also let nothing through, but there 88 of the 112 answers go to a person.

**The strict 0 is no promise.** We chose these questions because we had seen the mistakes there. **The 1 that is left in version 2.1** is "(c), (d), and (e)" in RBI/2026-27/286. We found no second example like it in the 305 other amendments, so we had nothing to build a repair with. Those 305 amendments have 1,140 orders, and version 2.1 adds 17 lines there: 15 real changes and 2 headings.

</details>

To repeat the table: `python versions.py`

### The 12 newest circulars: one fair test of everything

On 27 December Patram read the 14 newest notifications on RBI's website, in their order, without choosing. A rule fixed before anyone saw an answer left out the two of more than 20 pages, so 12 remain, with 141 pages. **Every check was locked before Patram read them**, and we wrote their answer key while it read and locked it before anyone opened its answers ([`LOCKED.md`](LOCKED.md)).

| 12 newest circulars | Patram alone | Patram + Undoc | 🟡 Sent to a person |
|---|---:|---:|---:|
| 🔴 Answers and rule changes: 96 answers, 73 rule changes | 35 | **5** | 4 answers, 7 rule changes |
| 🔴 Five more answers: 60 answers | 31 | **2** | 21 |
| 🔴 Circulars left out of a bank's list: 132 pairs | 0 | **0** | none extra |

92 of the 96 answers needed no person, and 91 of those were right. With the strict checks 1 silent error is left, and 36 answers and 80 rule changes go to a person.

**Of the 5, 3 are mistakes of our key or of counting:**

- RBI/DOR/2026-27/349 also changes paragraph 155: "(iv)In paragraph 155 of the said Directions, after the word “thereto”, the words ... shall be inserted". Our key does not have it, because we overlooked it. Undoc listed it rightly.
- RBI/DOR/2026-27/341 orders "After paragraph 29 of the said Directions, Paragraph 29A to 29D shall be inserted". Undoc listed 29B and 29C as changes of their own. Both are true, but our key has one line for the whole insertion, and the locked scorer counts extra lines as wrong.

**The other 2 are real:**

- RBI/DPSS/2026-27/484 repeals 4 circulars, named in a table on page 8. Patram found none of them, so Undoc said that the circular replaces nothing. This is the same weakness as in RBI/DPSS/2026-27/485 of 24 December, where Patram missed a list of 10.
- RBI/DOR/2026-27/339 inserts an Explanation after paragraph 72(iii), at the same place where it also inserts another sub-paragraph. Undoc's list has only the other one, and version 2.1 took the two orders for one.

**In the five more answers,** both silent errors are deadlines that Patram did not find: the time limits "T + 1 day" and "T + 5 days" in a table of RBI/DPSS/2026-27/484, and "prior intimation of at least five working days" in RBI/DOR/2026-27/343. Of the 21 answers for a person, 5 were right: "five working days" is written in words that the deadline rule cannot read.

**The new texts, word for word,** are not scored here, because a word-for-word key needs RBI's own web text. Patram copied 63 of them twice (`results/wording-fresh.jsonl`). Undoc accepted the 34 where both copies agree letter by letter, and sent 29 to a person.

One limit: 9 of the 12 are the same amendment for nine types of bank, so they are alike. To repeat it: `python fresh.py results/fresh.jsonl results/more-fresh.jsonl`

### New texts, word for word (version 3)

Version 2 tells a bank *which* paragraph changed. Version 3 also shows the new text itself. A text only counts as right when every letter and number is the same as on RBI's website. "Patram alone" is what Patram answers when it is asked for the new text itself.

| New texts | Patram alone: right · wrong | Patram + Undoc: right · wrong · to a person |
|---|---:|---:|
| Practice: 13 texts | 9 · 4 | version 3: 11 · 0 · 2 |
| Test 1: 17 texts in the test circulars | 11 · 6 | version 3: 13 · **3** · 1 |
| Test 2: 18 texts in the first 10 new circulars | 11 · 7 | version 3.1: 15 · **3** · 0 |
| Test 3: 12 texts in the last 2 new circulars | 4 · 7 | version 3.2: 5 · **0** · 6 |

All three tests are fair: each version was locked before anyone had looked at Patram's copies of those circulars. After test 1 and test 2 we repaired the mistake with the text of 305 other amendments, never with the circulars of the test.

<details>
<summary><b>What got through, and what we tried first</b></summary>

- **Test 1:** all 3 are on one page of RBI/DOR/2025-26/119. Patram copied the printed line ends too, so the order stood on two lines: "... shall be substituted by the" and "following, namely:". Our rules read only the first line and took the word "the" for the new text. Version 3.1 first puts the lines of a paragraph together again.
- **Test 2:** RBI/2025-26/213, RBI/2025-26/256 and RBI/2026-27/111 put the name of the chapter in quotes: "modify paragraph 84(6) in 'Chapter IV - Risk weighted assets (RWAs)' of the Directions as under:". Our rules took that name for the new text. In the 305 other amendments the same mistake was there 13 times. Version 3.2 knows that a name is not a new text.
- **Test 3:** nothing got through. Undoc accepted 5 of the 12 texts, and all 5 are right. 6 went to a person: most of them are long, up to 4,169 words with many tables, and the rules found no safe beginning or end. The last one is paragraph 263(1), whose change is not in Undoc's list.

The 6 wrong texts of test 1 and test 2 are mistakes of our rules. Patram's copies are right. With version 3.2, all 48 texts of practice, test 1 and test 2 together give 46 right, 0 wrong and 2 for a person. **That is not a fair test**, because these texts showed us where to look.

**Our first way failed too.** On the practice circulars we first asked Patram for the new text itself, twice, and accepted it when both answers were the same. 6 of the 13 texts were wrong and got through. Patram copies almost every letter right, but it often stops too early or leaves out the number of the paragraph, and it does so both times. So now Patram only copies, and the rules decide where a text begins and ends.

</details>

To repeat it, with every version on every set: `python new_texts.py`

### Five more answers (version 4)

Patram answers one more question about every page: department, Act and section, deadline, who does not have to follow it, and a number that changes. Plain rules decide ([`undoc_check4.py`](undoc_check4.py)).

| Five more answers | Answers | Patram alone: wrong | 🔴 With Undoc: silent errors | 🟡 Sent to a person |
|---|---:|---:|---:|---:|
| Practice: 9 circulars, used to write the rules | 45 | 19 | 0 | 9 |
| **28 test circulars** | 140 | 34 | **1** | 15 |
| **12 new circulars** | 60 | 18 | **1** | 9 |
| The circular of 24 December | 5 | 2 | 0 | 2 |

**A fair test.** The questions, the rules and the answer key were locked at 18:41 IST on 26 December, before anyone opened Patram's answers about these 41 circulars.

- **One silent error is a mistake of our key.** In RBI/DOR/2025-26/119 Undoc accepted two deadlines, "within four (4) calendar days" and "within three (3) calendar days". Both are in the circular, but our key has only the first. The key stays locked, so it stays in the count.
- **The other one is real.** RBI/2026-27/204 has 86 pages and two deadlines: "within a maximum of seven working days" and "within four months of the financial year-end". Patram found neither, so Undoc said that the circular does not say.

<details>
<summary><b>What Undoc caught, what it costs, and the limits</b></summary>

**What Undoc caught:**

- In 8 circulars Patram gave the start date as the deadline. Undoc saw that the sentence is about the start, and said that the circular sets no deadline. It was right every time.
- In 3 circulars Patram said that a risk weight went from 100 per cent to 125 per cent. The page gives only the new value, so all 3 went to a person.
- As the department, Patram gave something else 7 times: a reference number, "Chief General Manager", the slogan at the top of the page or a part of the title. All 7 went to a person.
- In the two circulars about UAPA, Patram gave an Act that is only mentioned. Both went to a person.

**What it costs:** 24 of the 200 answers go to a person, and 5 of them were right. Twice Patram copied only half a sentence or wrote a time limit that the rule cannot read. Twice the reference number of the Financial Markets Regulation Department looks like one of the Foreign Exchange Department. And once Patram wrote the right department in a short form ("Financial Inclusion & Development Dept") that Undoc does not know.

**The limits:** most of these circulars have no deadline, no exemption and no changed number, so "none" is the right answer for most of them. Of the 40, only 6 have a deadline, 2 an exemption and 1 a table of changed limits. For the Act, "Patram alone" is often wrong because Patram's own short answer leaves out the sections.

</details>

To repeat it: `python more_score.py results/more-test.jsonl results/test.jsonl results/timeline.jsonl results/december.jsonl`

### What must my bank do?

For each circular and each of the 11 types of bank or company, [`my_bank_score.py`](my_bank_score.py) makes three lists with the same rules: one from our answer key, one from Undoc's answers and one from Patram's own answers. A circular that the key's list shows and another list leaves out is a silent error, because nobody would look at it again.

| Pairs of circular and type | Pairs | Left out wrongly: Patram alone | 🔴 Left out wrongly: with Undoc | 🟡 Shown, but not for them: with Undoc |
|---|---:|---:|---:|---:|
| Practice: 9 circulars, used to write the rules | 99 | 0 | 0 | 0 |
| **28 test circulars** | 308 | 4 | **4** | 14 |
| **12 new circulars** | 132 | 1 | **0** | 10 |

- **All 4 of Undoc's come from one answer.** RBI/2025-26/100 withdraws old circulars and names no reader. Patram said that "the Reserve Bank of India" must follow it, and the checks of version 2 accepted that, because the answer contains the word "bank". So the circular is left out for NBFCs, housing finance companies, All India financial institutions and asset reconstruction companies. Patram alone does the same.
- **What Undoc caught:** in RBI/2026-27/204 Patram said that commercial banks do not have to follow it. Undoc did not accept that, so the circular stays in the list for commercial banks.
- **What it costs:** all 24 extra circulars are marked "maybe", never "yes". 21 of them come from two circulars.
- **No blind test.** The rules were locked at 21:37 IST on 26 December, before they were run on these 40 circulars, but written after we had seen the readers in the answer key. No bank has checked yet which name includes which type.

To repeat it: `python my_bank_score.py results/test.jsonl results/timeline.jsonl results/more-test.jsonl`

### Which version applies today? 448 days

For each of the 448 days from 9 January 2026 to 1 April 2027 we compare the timeline of the capital rule with the one made from the answer key. A day is right when every circular stands where it belongs: in force, starting later, or replaced.

| 448 days | ✅ Right | 🔴 Wrong, no warning | 🟡 A person must look first |
|---|---:|---:|---:|
| Patram alone | 35 | 413 | 0 |
| Patram + Undoc | 35 | **0** | 413 |
| After a person has settled 11 answers | **448** | 0 | 0 |

Undoc never shows a wrong day as right, but on most days it first needs a person. When a person has settled 11 answers in 7 circulars, every day is right. In this table the person's answers come from the answer key. To repeat it: `python timeline_score.py results/timeline.jsonl results/test.jsonl`

### Stress test: bad copies of the same 28 circulars

Patram read the 28 circulars again as a phone photo, as an old fax and with an office stamp. The checks are version 1, locked before the test.

| Copy | Silent errors: Patram alone | 🔴 Silent errors: Patram + Undoc | 🟡 Sent to a person |
|---|---:|---:|---:|
| Clean PDF | 40 | 9 | 27 |
| Phone photo | 46 | 12 | 30 |
| Old fax | 42 | 10 | 25 |
| Office stamp | 45 | 11 | 29 |

The bad copies made Patram a little worse. **No wrong number, date or start date got through on any copy.** Most of the mistakes that got through are the same as on the clean PDF: 8 on the phone photo, 7 on the old fax and 9 with the office stamp. With version 2 (not a fair test on these 28): phone photo 6, old fax 6, office stamp 4.

<details>
<summary>The other mistakes on the bad copies</summary>

| Circular | Copy | Undoc accepted | Correct answer |
|---|---|---|---|
| RBI/2026-2027/231 | Photo, fax | It is for "all NBFCs, excluding Mortgage Guarantee Companies" and others | It is for Housing Finance Companies |
| RBI/DOR/2025-26/139 | Photo, stamp | It is for "Banks" | It is for Non-Operative Financial Holding Companies |
| RBI/DOR/2026-27/208 | Photo, stamp | Paragraph 4(2) is replaced | Paragraph 37(7) is replaced. 4(2) is the number of the order itself |
| RBI/2026-27/07 | Fax | It replaces Circular No. 23 of 2022 | It replaces Circular No. 01 of 2025 |
| RBI/2026-27/10 | Fax | The right document, with a few extra words | The scorer does not allow the extra words |
| RBI/2025-26/264 | Photo | Lead Banks, with "Chairman / Managing Director" in front | The scorer does not allow the extra words |

The fax, the stamp and the first 4 phone photos were read on 24 December, with the same copy of the code as the clean PDFs. The other 24 phone photos were read on 25 December, with the locked code. The questions were the same.

</details>

To repeat it: `python evaluate_v1.py results/test.jsonl results/stress.jsonl`

### A public RBI dataset with answers written by someone else

No established benchmark exists for RBI circulars that we know of. Well-known document benchmarks such as DocVQA, FUNSD or CORD use letters, forms and receipts, and ask other questions, so Undoc's checks for circulars have nothing to check there. The one public dataset with RBI circulars and answers written by someone else is a small one on GitHub, [beat-the-giant](https://github.com/BiplawSingh/beat-the-giant) by Biplaw Singh. We score with its own answers and its own scorer.

It has 101 test documents. 71 of them helped us to write the checks (9 practice circulars, and 62 of the 459 others), so scoring those would not be fair. 2 are in our timeline set, which Patram had not read at that time. That leaves 28, the same 28 test circulars as above, with version 1 of the checks. For each circular it compares 4 answers: who must follow it, what it changes, what it replaces, and when it starts.

| 28 circulars, 112 answers | ✅ Right | 🔴 Wrong, no warning | 🟡 Sent to a person |
|---|---:|---:|---:|
| Patram alone | 79 | 33 | 0 |
| **Patram + Undoc** | **83** | **8** | **21** |
| GPT-5.4 mini, with a guide | 109 | 3 | 0 |
| GPT-5.4 mini | 104 | 8 | 0 |
| GPT-4o mini | 104 | 8 | 0 |
| Llama 3.1 8B, trained on RBI circulars | 103 | 9 | 0 |
| gpt-oss-120b | 99 | 13 | 0 |

Undoc cuts Patram's silent errors from 33 to 8. Of the 21 answers it sent to a person, 15 were really wrong. **The best GPT is still ahead of us:** it has fewer silent errors and more right answers. The other models read the text of RBI's website (the first 4,800 and the last 1,600 characters), while Patram reads pictures of the pages. They also had no way to say that they were not sure.

<details>
<summary>The 8 that got through, and the other versions</summary>

- **4 real mistakes**, all in the list of the first test: RBI/2025-26/99, RBI/2026-27/02, RBI/2026-27/07 and RBI/DOR/2025-26/121.
- **3 answers where the dataset says that there is none:** RBI/2025-26/100 ("the Reserve Bank of India" must follow it, and it replaces "9445 circulars listed in the Annex") and RBI/DOR/2025-26/380 (it replaces "the existing Directions, instructions, and guidelines on the subject").
- **1 difference in wording:** RBI/2025-26/264 is for "Lead Banks", and Patram wrote "Lead Banks Concerned".

With version 2 (not a fair test on these 28): 84 right, 4 wrong, 24 sent to a person. With the strict checks (not a fair test either): 24 right, 0 wrong, 88 sent to a person.

</details>

To repeat it:

```
git clone https://github.com/BiplawSingh/beat-the-giant benchmark
git -C benchmark checkout 47b395c
python benchmark.py benchmark
```

## 🔒 How we kept the tests fair

> [!NOTE]
> A test only counts when the checks were locked before anyone saw Patram's answers about it. Everything else is marked "not a fair test".

- **Locked before the test.** Every set of checks, every score and every answer key has its fingerprint in [`LOCKED.md`](LOCKED.md), with the time it was locked and what was seen before. `tests/test_checks.py` fails if a locked file changes.
- **Never repaired with a test circular.** When a test showed a mistake, we repaired it with the 9 practice circulars and the 459 other circulars, and tested the new version on circulars it had not seen. The practice circulars are no test: there Undoc got 68 of 71 answers right, none wrong, and sent 3 to a person.
- **Every raw answer is saved.** All of Patram's answers are in `results/`, so every score here can be repeated without a GPU.
- **Our answer keys are public.** The keys of all our test circulars are in this repository (`rbi-*.csv`, `newest-*.csv`, `more-answer-key.csv`, `fresh-*.csv`). Anyone can download the same PDFs from RBI and test another model against them.

## 🚧 What we did not solve

- **What Patram overlooks.** Undoc checks what Patram says. When Patram finds nothing, Undoc cannot tell, as with the 10 repealed circulars of RBI/DPSS/2026-27/485 (24 December), the 4 of RBI/DPSS/2026-27/484, and the deadlines of RBI/2026-27/204. Next: ask again when Patram finds nothing, as we already do for the start date.
- **Several places in one order.** "(c), (d), and (e) shall be deleted" must become three lines.
- **Two orders at one place.** When a circular inserts two things after the same paragraph, version 2.1 can take them for one change, as in RBI/DOR/2026-27/339.
- **RBI is never the reader.** In RBI/2025-26/100 Patram named the Reserve Bank of India as the reader, and the checks accepted it. A rule that ignores RBI's own name would keep that circular in every bank's list.
- **Small tests.** Our tests are small, so they show that silent errors are rare, not that they are zero.
- **Not tested: handwritten pages and instructions hidden in a document.** Our stress test covers blurred, skewed and photocopied pages and stamps, but no handwriting, and no page that tries to give Patram orders. Undoc checks that a sentence proves an answer, not who wrote that sentence, so a hidden sentence that looks like a real order could get through.
- **More rulebooks,** and a warning when a new circular changes a rule that a bank follows.

## 🧪 Tests and files

<details>
<summary><b>Tests</b></summary>

```
python run_evaluation.py                                 # every evaluation in this README, and its results. Nothing to install
python tests/test_checks.py                              # the checks, the scores, the timeline and a person's review. Nothing to install
python tests/test_bridge.py                              # the link between the page and Kaggle
python tests/test_page.py                                # what the page shows
python tests/standin.py                                  # try the page without a GPU
python tests/start_rule_on_archive.py benchmark/data     # the start-date rule on 459 other circulars
python tests/version_2_on_archive.py benchmark/data      # version 1 and version 2 on the same circulars
python tests/every_change_on_archive.py benchmark/data   # which rule changes version 2.1 adds to the list
python tests/version_3_on_archive.py benchmark/data      # where a new text begins and ends, on 305 of them
python tests/line_ends_on_archive.py benchmark/data      # the same with printed line ends, version 3 and version 3.1
python tests/quoted_names_on_archive.py benchmark/data   # what version 3.2 decides differently
python tests/my_bank_on_archive.py benchmark/data        # the names of readers in "What must my bank do?"
```

The last seven need the public dataset, cloned into `benchmark` as shown above. With the right sentence, 396 of 415 start dates are accepted. With 4,693 sentences that do not prove the start date, a wrong date is never accepted.

</details>

<details>
<summary><b>Files</b></summary>

| File | What it does |
|---|---|
| `prompts.py` | The questions for Patram |
| `patram.py` | Loads Patram and asks one question about one page |
| `read_circular.py` | Reads one circular, and asks again only when it is needed |
| `undoc_check.py` | The checks, version 2 |
| `undoc_check_v1.py`, `evaluate_v1.py` | Version 1 of the checks, to repeat the first result. The page shows that result too |
| `every_change.py` | Version 2.1: an extra line for every rule change that is not in the list |
| `strict.py` | The strict checks: which answers always go to a person |
| `wording.py` | Version 3: Patram copies the pages with new texts, twice |
| `undoc_check3.py` | Version 3: finds the new text in the copies and decides if it can be trusted |
| `line_ends.py` | Version 3.1: puts the lines of a paragraph together again when Patram kept the printed line ends |
| `quoted_names.py` | Version 3.2: the name of a chapter in quotes is not the new text |
| `more_fields.py` | Version 4: the five more questions for Patram |
| `undoc_check4.py` | Version 4: the rules for the five more answers |
| `more_score.py`, `more-answer-key.csv` | Version 4: are the five more answers right? |
| `my_bank.py` | What must my bank do? The rules: does a circular apply to a type of bank or company? |
| `my_bank_list.py` | The list for one type, in order of its dates, and the calendar file |
| `my_bank_score.py` | Is a circular ever left out of a list wrongly? |
| `fresh.py`, `fresh-*.csv` | The 12 newest circulars: one fair test of every locked check, with its own answer key |
| `tradeoff.py` | Accuracy among accepted answers against the share sent to a person, on every test |
| `run_evaluation.py` | **Runs every evaluation and prints the results**, in about 10 seconds, without a GPU |
| `evaluate.py` | Judges and scores saved answers |
| `wording_score.py`, `new_texts.py` | Is the new text the same as on RBI's website, letter by letter? `new_texts.py` shows every version on every set |
| `new_circulars.py` | The fair test of version 2: all new circulars on the capital rule, counted strictly |
| `versions.py` | Version 2, version 2.1 and the strict checks on every saved test |
| `newest.py`, `newest-*.csv` | The two newest circulars on the capital rule, with their own answer key |
| `benchmark.py` | Our score on the public RBI dataset |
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
| `circulars/` | The 62 RBI circulars of our tests, unchanged, so the page can show their pages |
| `docs/` | The write-up (2 pages), and the picture at the top of this file |

</details>

## 📜 Data, credits and licence

- The 62 RBI circulars in [`circulars/`](circulars/) are from [rbi.org.in](https://www.rbi.org.in), reproduced accurately and without modification, with acknowledgement of the RBI as the source, as RBI's copyright policy allows. They are not covered by our MIT licence. Their links are in the answer keys.
- `archive.csv` (numbers and dates of 459 circulars) comes from the `biplaw/rbi-amendment-extraction` dataset. Its labels are CC BY 4.0. The answer keys were made for this project from the text of the circulars.
- `benchmark.py` uses the labels (CC BY 4.0) and the scorer (MIT) of [beat-the-giant](https://github.com/BiplawSingh/beat-the-giant) by Biplaw Singh. They are not copied here.
- Patram 1.5 7B is by BharatGen (Apache 2.0).
- Our own code has the MIT licence, see `LICENSE`.
