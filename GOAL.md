# Our goal

**Patram reads RBI circulars. Undoc makes sure no wrong answer gets through without a warning, and shows which version of a rule applies today.**

Patram Innovision Hackathon, Track 3 "Zero silent errors". Deadline: Monday 28 December 2026, 11:59 PM.

## We are done when

| # | Target | How we check it | Now |
|---|---|---|---|
| 1 | 0 silent errors on 28 new circulars | `undoc-results.zip` scored with the locked checks | **Missed: 9** (5 answers, 4 rule changes). Patram alone: 40. All 9 are listed in `README.md`. Version 2 of the checks is locked. Its fair test is the 12 new circulars of target 5 |
| 2 | At least 90% of answers need no person | Same file | **Just missed: 89.5%** (95.8% on practice) |
| 3 | 0 silent errors on bad copies | Stress test: phone photo, old fax, office stamp | **Missed:** old fax 10, office stamp 11 (Patram alone: 42 and 45). No wrong number or date got through. Phone photo: only 4 of 28 circulars read, to finish |
| 4 | A score on a public benchmark | beat-the-giant: RBI circulars, with answers written by someone else | **Done, on a part of it:** 28 of its 101 test documents, because 71 others helped to write the checks. Silent errors: Patram alone 33, with Undoc 8. The best GPT there: 3 |
| 5 | "Which version of this rule applies today?" | Timeline of the 13 circulars that changed the capital rule for commercial banks in 2026, each with its proof sentence | Page is built (`timeline.py`). Patram still has to read the 13 PDFs |
| 6 | Everything submitted | Public repo, video (3 minutes at most), write-up (2 pages at most) | To do |

## Plan

- **Thu 24 Dec:** result for the 28 circulars, then the stress test.
- **Fri 25 Dec:** rule timeline in the page, then the receipts.
- **Sat 26 Dec:** public repo and write-up.
- **Sun 27 Dec:** video. A friend from a bank tries the page for 5 minutes.
- **Mon 28 Dec:** final check. Submit by 6 PM, not at midnight.

## Rules for anyone working on this code, including AI assistants

1. Patram does the reading. Never read the text inside the PDF, and never use another AI model.
2. The checks are plain rules in `undoc_check.py`. No AI there.
3. Do not change the locked files: `undoc_check.py`, `evaluate.py`, `prompts.py`, `read_circular.py`, `damage.py`, `archive.csv` and both answer keys. Their fingerprints are in `LOCKED.md`. `undoc_check_v1.py` gave the first result and never changes. Version 2 (`undoc_check.py`) must not change before the 12 new circulars are scored.
4. Never adjust a check to fix a mistake seen in the 28 test circulars or the 12 new ones. Use the 9 practice circulars and the 459 other circulars for that.
5. When in doubt, send the answer to review. A review costs a minute. A silent error costs trust.
6. Report every number as it is, including failures.
7. This folder will be public. No code from the private Undoc project, no tokens, and no real personal or bank data.

## Where things are

- `app.py`, `page.html`: the page where you drop circulars. Start it with `start.cmd`
- `bridge.py`: links the page on this computer to Patram on Kaggle (`kaggle/undoc-model.ipynb`)
- `read_circular.py`, `prompts.py`, `patram.py`: reading with Patram (on Kaggle)
- `undoc_check.py`: the checks (version 2). `undoc_check_v1.py`: version 1
- `timeline.py`: which version of a rule applies on a given day
- `review.py`: a person confirms or corrects what Undoc sent to review. Undoc's own score stays as it is
- `benchmark.py`: our score on the public benchmark beat-the-giant
- `evaluate.py`: the scores. Try `python evaluate.py results/practice.jsonl`. The first result: `python evaluate_v1.py results/test.jsonl`
