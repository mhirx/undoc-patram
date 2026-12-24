# Locked before the test

Locked at: 24 Dec 2026, 15:00 IST. Locked again at: 24 Dec 2026, 16:08 IST. Both times, no answer from the 28 test circulars had been seen.
Built with: 9 practice circulars and the text of 459 other RBI circulars. Nothing from the 28 test circulars was used to write or adjust the checks.

Why it was locked again: our own unit test found a bug in `undoc_check.py`. A change to a paragraph number with a letter, such as 13B, was only accepted after two readings. This sent too much to review, and let nothing wrong through.

| File | SHA-256 |
|---|---|
| undoc_check.py | d80898d7a4f1edde460e77cf3570a22c3a6292743e473ff72fb100fe42a08fa0 |
| evaluate.py | c5e37dbc1a7c35c4beaffdc9846120a8341b2b2901cd0e0de6575717ce53960f |
| prompts.py | 0e46daa1bb4dfee1efb818bd6a81b00c8160c18e7ac3316dc01d2fc04399c39d |
| read_circular.py | 40a08ee47944666bb55b563dab0fd102981cd9d1e5f6f95263a2238284b632fc |
| damage.py | 214e28ba15b8bb1b51f801ad83e1bc2a8cf2e7a919afe447c0d3e6368fb098be |
| archive.csv | e75b8937baec55298159a17a03aaad4a4a37515f8b42cb0680f489738bc4318e |
| rbi-circulars-answer-key.csv | e43bb0327306100c55d4d532cca848fc7dbf0f7b44cb75df73997a4ca4304c1c |
| rbi-changes-answer-key.csv | e9ea42f88899f02fe9ac2e48cd123cb77e466c3272357bdf60e056b3268eb5a2 |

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
