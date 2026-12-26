"""The names of readers in my_bank.py, on the 459 other circulars of beat-the-giant: never "no" for a type that the label names,
and how many rulebooks for commercial banks have a twin for small finance banks.

The rules were written with these circulars, so this shows what they are based on. It is not a test of them, and it says nothing about Patram.
It finds 2 pairs where the label names regional rural banks, but the address line says "All Scheduled Commercial Banks (excluding Regional Rural Banks)".
In RBI/2025-26/207 that line is the only place that mentions them, so we think the label is wrong there.

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/my_bank_on_archive.py beat-the-giant/data
"""
import csv, re, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from my_bank import BANKS, from_who
from undoc_check import READER

LABEL = {"Commercial Banks": "commercial", "Small Finance Banks": "small_finance", "Payments Banks": "payments", "Regional Rural Banks": "regional_rural", "Local Area Banks": "local_area",
         "Urban Co-operative Banks": "urban_coop", "Rural Co-operative Banks": "rural_coop", "Non-Banking Financial Companies": "nbfc", "Housing Finance Companies": "housing",
         "All India Financial Institutions": "aifi", "Asset Reconstruction Companies": "arc"}
key = lambda n: re.sub(r"\D", "", n[-8:]) + n[4:11]                       # RBI/2026-2027/228 and RBI/2026-27/228 are the same number
ours = {key(r["rbi_number"]) for name in ("rbi-circulars-answer-key.csv", "newest-circulars-answer-key.csv", "more-answer-key.csv") for r in csv.DictReader(open(ROOT / name, encoding="utf-8-sig"))}
rows = [r for r in csv.DictReader(open(Path(sys.argv[1]) / "index.csv", encoding="utf-8-sig")) if key(r["number"]) not in ours]
n, wrong = Counter(), []
for r in rows:
    named = [LABEL[p.strip()] for p in r["applies_to"].split(";") if p.strip() in LABEL] + (list(BANKS) if "All Banks" in r["applies_to"] else [])
    for text in [r["applies_to"]] + ([r["meant_for"]] if r["meant_for"].strip() else []):      # the label, and the address line as printed
        for kind in named:
            n["pairs"] += 1
            if from_who(text, kind) == "no": wrong.append((r["number"], kind, text[:90]))
print(f"{len(rows)} other circulars, {n['pairs']} pairs of a label or an address line and a type that it names. Left out wrongly: {len(wrong)}")
for w in wrong: print("  ", *w)
books = defaultdict(list)
for r in rows:
    m = READER.search(r["subject"])
    if m: books[m.group(1).strip()].append(r)
topic = lambda r: re.sub(r"\s+", " ", re.sub(r"(?i)\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|amendment|revised)\b|,?\s*20\d\d|[\u2013\u2014-]", " ",
                                             r["subject"].split(READER.search(r["subject"]).group(1), 1)[1])).strip().lower()
cb = books["Commercial Banks"]; small = {topic(r) for r in books["Small Finance Banks"]}
print(f"Rulebooks for commercial banks: {len(cb)}. Labelled as meant for commercial banks only: {sum(r['applies_to'] == 'Commercial Banks' for r in cb)}. With a twin for small finance banks: {sum(topic(r) in small for r in cb)}")
