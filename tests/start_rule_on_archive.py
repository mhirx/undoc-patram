"""Test the start-date rule on 459 RBI circulars that are not in our practice, test or timeline sets.

1. Patram quotes the right sentence: is it accepted?
2. Patram says "immediate" and quotes any other sentence: is a wrong date ever accepted?

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/start_rule_on_archive.py beat-the-giant/data
"""
import csv, glob, html, json, re, sys
from collections import Counter
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from evaluate import table
from undoc_check import ACCEPT, REVIEW, STARTS, STARTS_NOW, Archive, check, dates_in

DATA = Path(sys.argv[1])
def lines_of(p):
    s = re.sub(r"(?i)<br\s*/?>|</p>|</tr>|</td>", "\n", Path(p).read_text(encoding="utf-8", errors="replace")); s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return [re.sub(r"\s+", " ", l).strip() for l in s.split("\n") if l.strip()]
with open(DATA / "index.csv", encoding="utf-8") as f: index = {r["number"]: r for r in csv.DictReader(f)}
labels = {}
for name in ("labels/test.jsonl", "teacher/train.corrected.jsonl", "teacher/val.corrected.jsonl"):
    for l in (DATA / name).read_text(encoding="utf-8").splitlines():
        if l.strip(): r = json.loads(l); labels[r.get("rbi_id", r.get("id"))] = r
ours, archive, count, wrong = {r["rbi_number"] for r in table("rbi-circulars-answer-key.csv")}, Archive(ROOT / "archive.csv"), Counter(), []
for p in sorted(glob.glob(str(DATA / "html/*.html"))):
    lines = lines_of(p); m = re.search(r"RBI/(?:([A-Za-z]+)/)?(20\d\d-(?:20)?\d\d)/(\d+)", " ".join(lines[:4])); n = m.group(0) if m else None
    if n is None or n in ours: continue
    count["circulars"] += 1; k = labels[int(re.search(r"(\d+)\.html", p).group(1))]["commencement"]; issued = index[n]["issue_date"]; want = (k["date"] or "")[:10] if k["mode"] == "dated" else k["mode"]; x = date.fromisoformat(issued)
    sentences = re.split(r'(?<=[.;])\s+(?=[A-Z(\d"“])', " ".join(lines)); page = dict(rbi_number=n, reference_number="DOR.X.1/2/2025-26", issue_date=f"{x:%B %d, %Y}", subject=index[n]["subject"], applies_to="Banks")
    ask = lambda value, line: check({"fields": [dict(page, start_date=value, start_line=line)]}, archive)["start_date"]
    same = lambda v: v == want or (want == "immediate" and v == issued) or (v == "immediate" and want == issued)
    if k["mode"] != "not_stated":
        value = f"{date.fromisoformat(want):%B %d, %Y}" if k["mode"] == "dated" else "immediate"; got = [ask(value, s) for s in sentences if STARTS.search(s) or STARTS_NOW.search(s)]
        best = next((r for r in got if r[0] == ACCEPT and same(r[1])), None) or next((r for r in got if r[0] == REVIEW), None); count["1. right sentence: " + (best[0] if best else "abstain")] += 1
    for s in sentences:
        if not (STARTS.search(s) or STARTS_NOW.search(s) or dates_in(s)): continue
        r = ask("immediate", s)
        if r[0] == ACCEPT and same(r[1]): continue
        count["2. other sentence: " + ("WRONG DATE ACCEPTED" if r[0] == ACCEPT else r[0])] += 1
        if r[0] == ACCEPT: wrong.append((n, want, r[1], s[-160:]))
for k, v in sorted(count.items()): print(f"{v:6d}  {k}")
for w in wrong: print("  ", w)
