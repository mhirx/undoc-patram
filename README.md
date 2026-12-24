# Undoc + Patram

**Which answers about an RBI circular can you trust?**

Patram 1.5 reads the circular. Undoc then checks every answer with plain rules (no AI) and marks it:

- **Accept:** safe to use.
- **Review:** a person should look at it.
- **Abstain:** the circular does not say.

Made for Track 3, "Zero silent errors", of the Patram Innovision Hackathon.

## What Patram is asked

RBI number, reference number, issue date, title, who must follow it, which document it changes, which document it replaces, when it starts, and every rule change (where, what kind, and the sentence that orders it).

## What Undoc checks

1. **Does it fit the other circulars?** RBI numbers its circulars in order, so the number and the date must fit between 459 other circulars.
2. **Do two readings agree?** The number, the reference and the date are read twice, from two different pictures of the page.
3. **Is there a sentence that proves it?** A start date, a replaced document or a rule change is only accepted when the quoted sentence really says so.
4. **Is the changed document named?** It must appear in the title or in a rule change that has proof.

## Which version of a rule applies today?

RBI often changes one Direction many times in a year, and some changes start months later. Drop in all the circulars, choose a day, and Undoc shows which changes are in force, which start later and which were replaced, each with the sentence that proves it.

RBI numbers its amendments ("Third Amendment", "Fourth Amendment"), so Undoc also notices when one is missing. Then the timeline is marked **Review** instead of **Accept**.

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

**On Kaggle (free):** import `kaggle/undoc-page.ipynb`, choose GPU T4 x2, turn Internet on, add your Hugging Face token as the secret `HF_TOKEN`, and click Run All. A link to the page appears. Drop in your PDFs.

**On your own GPU:** install `requirements-patram.txt`, set `HF_TOKEN`, and run `python app.py --patram`.

## Results

**Practice: 9 circulars, 71 answers.** The checks were built with these, so this is not the real test.

| | Patram alone | Patram + Undoc |
|---|---|---|
| Right | 63 | 68 |
| Wrong, no warning | 8 | 0 |
| Sent to review | 0 | 3 |

**Test: 28 other circulars.** The checks were locked before the test (see `LOCKED.md`). Results will be added here.

## Tests

```
python tests/test_checks.py                                  # the checks, the scores and the timeline
python tests/standin.py                                      # try the page without a GPU
python tests/start_rule_on_archive.py beat-the-giant/data    # the start-date rule on 459 other circulars
```

The last test uses the circulars in [beat-the-giant](https://github.com/BiplawSingh/beat-the-giant). With the right sentence, 396 of 415 start dates are accepted. With 4,693 sentences that do not prove the start date, a wrong date is never accepted.

## Files

| File | What it does |
|---|---|
| `prompts.py` | The questions for Patram |
| `patram.py` | Loads Patram and asks one question about one page |
| `read_circular.py` | Reads one circular, and asks again only when it is needed |
| `undoc_check.py` | The checks |
| `evaluate.py` | Judges and scores saved answers |
| `timeline.py` | Which version of a rule applies on a given day |
| `damage.py` | Stress test: phone photo, old fax, office stamp |
| `app.py`, `page.html`, `link.py` | The page |
| `tests/` | Tests that need no GPU |
| `results/` | Every raw answer from Patram, so the scores can be repeated |

## Data and credits

- RBI circulars are public documents from [rbi.org.in](https://www.rbi.org.in). They are not included here. The links are in `rbi-circulars-answer-key.csv`.
- `archive.csv` (numbers and dates of 459 circulars) comes from the `biplaw/rbi-amendment-extraction` dataset. Its labels are CC BY 4.0. The answer keys were made for this project from the text of the same circulars.
- Patram 1.5 7B is by BharatGen (Apache 2.0).
