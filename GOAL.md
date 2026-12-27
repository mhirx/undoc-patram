# Our goal

**Patram reads RBI circulars. Undoc makes sure no wrong answer gets through without a warning, and shows which version of a rule applies today.**

Patram Innovision Hackathon, Track 3 "Zero silent errors". Deadline: Monday 28 December 2026, 11:59 PM. **We submit before the deadline, as soon as the video is ready.**

## We are done when

| # | Target | How we check it | Now |
|---|---|---|---|
| 1 | 0 silent errors on 28 new circulars | `undoc-results.zip` scored with the locked checks | **Missed: 9** (5 answers, 4 rule changes). Patram alone: 40. All 9 are listed in `README.md`. Version 2 of the checks, on 12 new circulars: **3** (Patram alone: 18). Version 2.1 leaves 1 of these 3, and the strict checks leave none, but only the last 2 circulars are a fair test of those two. One more circular, of 24 December: **1** (Patram alone: 2), and none with the strict checks |
| 2 | At least 90% of answers need no person | Same file | **Just missed: 89.5%** (95.8% on practice, 92% on the 12 new circulars). With the strict checks only about 60% |
| 3 | 0 silent errors on bad copies | Stress test: phone photo, old fax, office stamp | **Missed:** phone photo 12, old fax 10, office stamp 11 (Patram alone: 46, 42 and 45). No wrong number or date got through |
| 4 | A score on a public benchmark | beat-the-giant: RBI circulars, with answers written by someone else | **Done, on a part of it:** 28 of its 101 test documents, because 71 others helped to write the checks. Silent errors: Patram alone 33, with Undoc 8. The best GPT there: 3 |
| 5 | The new text of a changed rule, word for word (version 3) | 47 new texts scored with the locked rules: 17 in the test circulars, 30 in the 12 new circulars | **Missed twice:** 3 of 17 in the test circulars (Patram alone: 6), and with version 3.1 again 3 of 18 in the first 10 new circulars (Patram alone: 7). Both times one mistake of our rules, repaired with other circulars. **Version 3.2 passed:** 0 of the 12 texts in the last 2 new circulars (Patram alone: 7). 6 went to a person |
| 6 | "Which version of this rule applies today?" | Timeline of the 13 circulars that changed the capital rule for commercial banks in 2026, each with its proof sentence | **Done:** Undoc never shows a wrong day as right, and when a person has settled 11 answers, all 448 days are right |
| 7 | Five more answers per circular (version 4): department, Act, deadline, who is exempt, changed numbers | 200 answers in the 40 test and new circulars, scored with the locked key | **Missed: 2** (Patram alone: 52). One is a mistake of our key, the other a deadline that Patram overlooked in a circular of 86 pages. 12% go to a person |
| 8 | "What must my bank do?": the circulars for one type of bank, with their dates and a calendar file | 40 test and new circulars × 11 types, each list compared with a list made from the locked key | **Missed: 4** times a circular was wrongly left out of a list (Patram alone: 5). All 4 come from one wrong answer about who must follow a circular, which the checks of version 2 accepted. 0 in the 12 new circulars (Patram alone: 1). No blind test: written after we had seen the readers in the key |
| 9 | The 12 newest RBI circulars, taken in order: one fair test of every locked check | `fresh.py`, with a key locked before anyone opened Patram's answers | **Missed: 5** silent errors in 96 answers and 73 rule changes (Patram alone: 35). 3 of them are a mistake of our key or of counting, 2 are real. Five more answers: **2** (Patram alone: 31). Bank lists: **0** (Patram alone: 0) |
| 10 | Everything submitted | Public repo, one script for every evaluation, video (3 minutes at most), write-up (2 pages at most) | The repo is public (github.com/mhirx/undoc-patram), `python run_evaluation.py` prints every result, and the write-up is final. The video is to do |

## Plan for today

1. Record the video.
2. Put its link at the top of the README.
3. Submit on HackerEarth.

## Rules for anyone working on this code, including AI assistants

1. Patram does the reading. Never read the text inside the PDF, and never use another AI model.
2. The checks are plain rules in `undoc_check.py`, `every_change.py`, `strict.py`, `undoc_check3.py`, `line_ends.py`, `quoted_names.py`, `undoc_check4.py` and `my_bank.py`. No AI there.
3. Do not change the locked files: `undoc_check.py`, `evaluate.py`, `prompts.py`, `read_circular.py`, `damage.py`, `archive.csv`, `wording.py`, `undoc_check3.py`, `wording_score.py`, `line_ends.py`, `quoted_names.py`, `new_circulars.py`, `every_change.py`, `strict.py`, `more_fields.py`, `undoc_check4.py`, `more_score.py`, `my_bank.py`, `my_bank_score.py`, `fresh.py` and all answer keys (`rbi-*.csv`, `newest-*.csv`, `more-answer-key.csv` and `fresh-*.csv`). Their fingerprints are in `LOCKED.md`. `undoc_check_v1.py` gave the first result and never changes.
4. Never adjust a check to fix a mistake seen in the 28 test circulars or the 12 new ones. Use the 9 practice circulars and the 459 other circulars for that.
5. When in doubt, send the answer to review. A review costs a minute. A silent error costs trust.
6. Report every number as it is, including failures.
7. This folder will be public. No code from the private Undoc project, no tokens, and no real personal or bank data.

## Where things are

- `app.py`, `page.html`: the page where you drop circulars. Start it with `start.cmd`
- `bridge.py`: links the page on this computer to Patram on Kaggle (`kaggle/undoc-model.ipynb`)
- `read_circular.py`, `prompts.py`, `patram.py`: reading with Patram (on Kaggle)
- `undoc_check.py`: the checks (version 2). `undoc_check_v1.py`: version 1
- `every_change.py`: version 2.1, a line for every rule change that is not in the list. `strict.py`: the strict checks. All scores: `python versions.py`
- `wording.py`, `undoc_check3.py`, `wording_score.py`: the exact new text of a changed rule (version 3). `line_ends.py`: version 3.1. `quoted_names.py`: version 3.2. All scores: `python new_texts.py`
- `more_fields.py`, `undoc_check4.py`, `more_score.py`: five more answers (version 4): department, Act, deadline, who is exempt, changed numbers. Score: `python more_score.py results/more-test.jsonl results/test.jsonl results/timeline.jsonl results/december.jsonl`
- `my_bank.py`, `my_bank_list.py`, `my_bank_score.py`: "What must my bank do?", the circulars for one type of bank or company, with dates and a calendar file. Score: `python my_bank_score.py results/test.jsonl results/timeline.jsonl results/more-test.jsonl`
- `fresh.py`, `fresh-*.csv`: the 12 newest circulars, one fair test of every locked check. Score: `python fresh.py results/fresh.jsonl results/more-fresh.jsonl`
- `timeline.py`: which version of a rule applies on a given day. `timeline_score.py`: is it right on every day?
- `new_circulars.py`: the fair test of version 2, all new circulars counted strictly
- `newest.py`: the two circulars on the capital rule that are newer than the locked answer key
- `review.py`: a person confirms or corrects what Undoc sent to review. Undoc's own score stays as it is
- `benchmark.py`: our score on the public benchmark beat-the-giant
- `evaluate.py`: the scores. Try `python evaluate.py results/practice.jsonl`. The first result: `python evaluate_v1.py results/test.jsonl`
