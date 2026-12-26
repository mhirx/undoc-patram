"""Do the rules of version 3 see where a new text begins and ends? Shown on the amendments among 459 RBI circulars that are not in our practice, test or timeline sets.

The rules were written with these circulars and the 13 practice texts, so this is how they were built. It is not a test of them. It also says nothing about
Patram, because the input is the text on RBI's website.

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/version_3_on_archive.py beat-the-giant/data          add a number to see that many random examples
"""
import glob, html, random, re, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from evaluate import table
from undoc_check import action_of
from undoc_check3 import cut, verb_in

def lines_of(p):
    s = re.sub(r"(?i)<br\s*/?>|</p>|</tr>|</td>|</li>|</div>", "\n", Path(p).read_text(encoding="utf-8", errors="replace")); s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return [re.sub(r"\s+", " ", l).strip() for l in s.split("\n") if l.strip()]
year = lambda n: re.sub(r"/20(\d\d)-(?:20)?(\d\d)/", r"/20\1-\2/", n)                                            # RBI/2026-2027/11 is RBI/2026-27/11
ours, circulars = {year(r["rbi_number"]) for r in table("rbi-circulars-answer-key.csv")}, {}
for p in sorted(glob.glob(str(Path(sys.argv[1]) / "html/*.html"))):
    lines = lines_of(p); m = re.search(r"RBI/(?:([A-Za-z]+)/)?(20\d\d-(?:20)?\d\d)/(\d+)", " ".join(lines[:4]))
    if m and year(m[0]) not in ours: circulars[m[0]] = lines

BEGIN = re.compile(r"(?i)(?:amendment )?directions.{0,60}(?:modif|amend).{0,80}(?:under|below|follow|:)"); amendments, orders = 0, []
for number, lines in circulars.items():
    if not any(re.search(r"(?i)amendment", l) for l in lines[:12]): continue
    amendments += 1; begin = next((i for i, l in enumerate(lines) if BEGIN.search(l)), 4)
    for i, line in enumerate(lines[begin:], begin):
        v = verb_in(line)
        if v and action_of(v.group(0)) in ("inserted", "replaced"): orders.append((number, line, cut([(1, l) for l in lines], i)))
reasons = Counter(got["problem"] or ("no new text follows this order" if not got["text"] else "") for _, _, got in orders); clear = reasons.pop("")
print(f"{len(circulars)} circulars, {amendments} of them amendments, with {len(orders)} orders for a new text\n\n{clear:5d}  a clear beginning and end\n{sum(reasons.values()):5d}  to a person:"); print(*(f"{n:12d}  {why}" for why, n in reasons.most_common()), sep="\n")
for number, line, got in random.sample(orders, int(sys.argv[2])) if len(sys.argv) > 2 else []:
    t = got["text"].replace("\n", " / "); print(f"\n{number}: {line[:200]}\n   new text: {t if len(t) < 240 else t[:120] + ' ... ' + t[-120:]}\n   {got['problem'] or 'ends with: ' + got['end']}")
