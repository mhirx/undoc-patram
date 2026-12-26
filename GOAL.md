# Our goal

**Patram reads RBI circulars. Undoc makes sure no wrong answer gets through without a warning, and shows which version of a rule applies today.**

Patram Innovision Hackathon, Track 3 "Zero silent errors". Deadline: Monday 28 December 2026, 11:59 PM. **We submit on Saturday 26 December.**

## We are done when

| # | Target | How we check it | Now |
|---|---|---|---|
| 1 | 0 silent errors on 28 new circulars | `undoc-results.zip` scored with the locked checks | **Missed: 9** (5 answers, 4 rule changes). Patram alone: 40. All 9 are listed in `README.md`. Version 2 of the checks is locked. Its fair test is the 12 new circulars of target 6 |
| 2 | At least 90% of answers need no person | Same file | **Just missed: 89.5%** (95.8% on practice) |
| 3 | 0 silent errors on bad copies | Stress test: phone photo, old fax, office stamp | **Missed:** phone photo 12, old fax 10, office stamp 11 (Patram alone: 46, 42 and 45). No wrong number or date got through |
| 4 | A score on a public benchmark | beat-the-giant: RBI circulars, with answers written by someone else | **Done, on a part of it:** 28 of its 101 test documents, because 71 others helped to write the checks. Silent errors: Patram alone 33, with Undoc 8. The best GPT there: 3 |
| 5 | The new text of a changed rule, word for word (version 3) | 38 new texts scored with the locked rules: 17 in the test circulars, 21 in the circulars on the capital rule | Locked on 26 December, 11:59. On practice: Patram alone 4 of 13 wrong, with Undoc 0. The test is running |
| 6 | "Which version of this rule applies today?" | Timeline of the 13 circulars that changed the capital rule for commercial banks in 2026, each with its proof sentence | Page is built (`timeline.py`), and so is its score (`timeline_score.py`). Patram is reading the other 12 PDFs |
| 7 | Everything submitted | Public repo, video (3 minutes at most), write-up (2 pages at most) | Write-up and repo are ready, except for the results of targets 5 and 6. The video is to do |

## Plan for today

1. Patram reads the 12 other circulars on the capital rule and copies the 38 new texts. Score them once with versions 2 and 3.
2. Put that result into `README.md`, the write-up and the video text.
3. Publish the repo.
4. Record the video.
5. Submit.

## Rules for anyone working on this code, including AI assistants

1. Patram does the reading. Never read the text inside the PDF, and never use another AI model.
2. The checks are plain rules in `undoc_check.py` and `undoc_check3.py`. No AI there.
3. Do not change the locked files: `undoc_check.py`, `evaluate.py`, `prompts.py`, `read_circular.py`, `damage.py`, `archive.csv`, `wording.py`, `undoc_check3.py`, `wording_score.py` and the three answer keys. Their fingerprints are in `LOCKED.md`. `undoc_check_v1.py` gave the first result and never changes. Version 2 (`undoc_check.py`) must not change before the 12 new circulars are scored.
4. Never adjust a check to fix a mistake seen in the 28 test circulars or the 12 new ones. Use the 9 practice circulars and the 459 other circulars for that.
5. When in doubt, send the answer to review. A review costs a minute. A silent error costs trust.
6. Report every number as it is, including failures.
7. This folder will be public. No code from the private Undoc project, no tokens, and no real personal or bank data.

## Where things are

- `app.py`, `page.html`: the page where you drop circulars. Start it with `start.cmd`
- `bridge.py`: links the page on this computer to Patram on Kaggle (`kaggle/undoc-model.ipynb`)
- `read_circular.py`, `prompts.py`, `patram.py`: reading with Patram (on Kaggle)
- `undoc_check.py`: the checks (version 2). `undoc_check_v1.py`: version 1
- `wording.py`, `undoc_check3.py`, `wording_score.py`: the exact new text of a changed rule (version 3)
- `timeline.py`: which version of a rule applies on a given day
- `review.py`: a person confirms or corrects what Undoc sent to review. Undoc's own score stays as it is
- `benchmark.py`: our score on the public benchmark beat-the-giant
- `evaluate.py`: the scores. Try `python evaluate.py results/practice.jsonl`. The first result: `python evaluate_v1.py results/test.jsonl`
