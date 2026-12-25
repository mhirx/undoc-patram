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

The fair test of version 2 is still to come: 12 circulars that changed the capital rule for commercial banks in 2026. Patram has not read them yet. The answer key for 10 of them was made before version 2, but its rule changes were not looked at while version 2 was written.

## Version 3: the answer key for the exact wording

Locked at: 25 Dec 2026, 13:31 IST, before Patram was asked for the full wording of any rule.

Version 3 also shows the new text of a changed rule, word for word. The correct wording of 51 places comes from the text on RBI's website, for the same circulars as in the other keys: 13 in the practice circulars, 17 in the test circulars, 21 in the circulars on the capital rule. One place has no key: Annex III in RBI/2026-27/204, because the website text does not include it.

| File | SHA-256 |
|---|---|
| rbi-wording-answer-key.csv | da2229ea86501b008f79263b4806fc55acf70369776c09146af2dd321ca59a97 |

The checks for the wording may be adjusted with the 13 practice wordings only. They are locked before Patram reads the other 38.
