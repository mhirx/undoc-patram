"""What version 2 of the checks fixes, shown on 459 RBI circulars that are not in our practice, test or timeline sets.

Both versions get the same right and wrong answers. This counts how many of them each version accepts.
Version 2 was written with these 459 circulars, so this is how it was built. It is not a test of it.

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/version_2_on_archive.py beat-the-giant/data
"""
import csv, glob, html, json, re, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
import undoc_check as v2, undoc_check_v1 as v1
from evaluate import table

DATA, VERSIONS = Path(sys.argv[1]), (v1, v2); ARCHIVES = [v.Archive(ROOT / "archive.csv") for v in VERSIONS]; score = defaultdict(lambda: [0, 0, 0])
N = r"\d+[A-Z]?(?:\.\d+)*(?:\s*\(\w+\))*"; numbers = lambda s: {re.sub(r"\s", "", n).lower() for n in re.findall(N, s)}
def count(kind, accepted): score[kind][0] += 1; score[kind][1] += accepted[0]; score[kind][2] += accepted[1]
def place(kind, where, action, sentence, readings=1):
    """A rule change with this place. If the check corrects the place ("12(9)" to "Paragraph 12(10)"), the wrong one was not accepted."""
    page = {"changes": [dict(where=where, action=action, order_line=sentence)]}; got = [v.check_changes([page], [page] * (readings - 1))[0] for v in VERSIONS]
    count(kind, [r[0] == "accept" and (kind[0] == "R" or numbers(r[1]) == numbers(where) and not re.match("(?i)after", r[1])) for r in got])
def field(kind, name, page): count(kind, [v.check({"fields": [page]}, a)[name][0] == "accept" for v, a in zip(VERSIONS, ARCHIVES)])

# ---------- the circulars ----------
def lines_of(p):
    s = re.sub(r"(?i)<br\s*/?>|</p>|</tr>|</td>", "\n", Path(p).read_text(encoding="utf-8", errors="replace")); s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return [re.sub(r"\s+", " ", l).strip() for l in s.split("\n") if l.strip()]
with open(DATA / "index.csv", encoding="utf-8") as f: index = {r["number"]: r for r in csv.DictReader(f)}
labels = {}
for name in ("labels/test.jsonl", "teacher/train.corrected.jsonl", "teacher/val.corrected.jsonl"):
    for l in (DATA / name).read_text(encoding="utf-8").splitlines():
        if l.strip(): r = json.loads(l); labels[r.get("rbi_id", r.get("id"))] = r
ours, circulars, orders = {r["rbi_number"] for r in table("rbi-circulars-answer-key.csv")}, [], set()
for p in sorted(glob.glob(str(DATA / "html/*.html"))):
    lines = lines_of(p); m = re.search(r"RBI/(?:([A-Za-z]+)/)?(20\d\d-(?:20)?\d\d)/(\d+)", " ".join(lines[:4]))
    if m and m.group(0) in index and m.group(0) not in ours: circulars.append((m.group(0), index[m.group(0)]["subject"], lines, labels[int(re.search(r"(\d+)\.html", p).group(1))]))
ORDER = re.compile(r"(?i)\b(?:shall|stands?|is being|are being)\b.{0,60}?\b(insert|add|substitut|replac|delet|omit|remov|modif|amend)")
for _, _, lines, _ in circulars: orders |= {s for l in lines for s in re.split(r'(?<=[.;:])\s+(?=[A-Z(\d"“‘])', l) if len(s) < 420 and ORDER.search(s)}

# ---------- rule changes: the place ----------
for s in sorted(orders):
    bare = re.sub(r"[\"“][^\"”]*(?:[\"”]|$)|(?:‘|(?<!\w)')[^’']*(?:[’']|$)", " Q ", s); order = ORDER.search(bare); rest = re.sub(r"^\W*\d+(?:\s*\(\w+\))*\)?|^\W*\w+\)", "", bare)
    if not order: continue
    action = v1.action_of(order.group(1))
    for new, old in re.findall(rf"(?i)paragraphs?\s+({N})\s+(?:shall|is|are|stands?|has)[^.;:]{{0,30}}?insert[^.;:]{{0,30}}?\bafter\s+(?:the\s+)?(?:existing\s+)?(?:sub-?)?paragraph\s+({N})", bare): place("W 'N shall be inserted after M', answer: M", old, "inserted", s)
    m = re.search(r"\bPart [A-Z]\b.{0,30}?\bof (?:the )?(Chapter [IVXLC]+)\b.{0,80}?\bshall be deleted", bare)
    if m: place("W 'Part B of Chapter IV shall be deleted', answer: Chapter IV", m.group(1), "deleted", s)
    m = re.search(rf"(?i)paragraphs?\s+({N})", bare)
    if m and re.search(r"(?i)\b(?:words?|phrase|proviso|explanation)\b[^.]{0,60}?\bshall (?:be|stand) (?:deleted|omitted)", bare): place("W 'In paragraph 28, the words ... shall be deleted', answer: 28", f"paragraph {m.group(1)}", "deleted", s)
    for d in re.findall(r"(?i)\bsections?\s+(?:titles?\s+)?[A-Z]\.(\d+)", bare):
        if d not in numbers(" ".join(re.findall(r"(?i)para\w*.*", bare))): place("W 'Section B.2', answer: paragraph 2", f"paragraph {d}", action, s)
    m = re.match(r"(?i)\W*(?:\w\)\s*)?(?:after|for|in)?\s*sub-?\s?para(?:graph)?s?\s*\(?(\d+)\)?[, ]", rest)
    if m and not re.search(rf"(?i)(?<!sub-)(?<!sub )para\w*\s+{N}", rest): place("W 'after sub-para (14)' of a paragraph it does not name, answer: 14", f"paragraph {m.group(1)}", action, s)
    m = re.match(r"\W*(\d+)\)?((?:\s*\(\w+\))*)\s", bare)
    if m and not re.search(r"(?i)para\w*\s*\(?\d|clause", rest): place("W '3(2) The following shall be inserted', answer twice: 3(2)", f"paragraph {m.group(1)}{m.group(2)}", action, s, readings=2)
    m = re.match(rf"(?i)\W*(?:\w+\)\s*|\d+\(\w+\)\s*)*(?:the |in |for |new |a new )?paragraph\s+({N})(?: of the [\w ]*Directions?)?,?\s+(?:[^\d]{{0,60}}?)shall (?:be|stand) (inserted|substituted|modified|replaced|deleted|omitted)", bare)
    if m and not re.search(r"(?i)\b(?:words?|phrase|proviso|explanation|sub-?\s?para\w*)\b", bare): place("R 'Paragraph 13B shall be inserted', answer: 13B", f"paragraph {m.group(1)}", v1.action_of(m.group(2)), s)

# ---------- which document it changes, and who must follow it ----------
NAMES = re.compile(r"(Master (?:Direction|Circular)s?\s*[-–—:]?\s*[^.;“”\"]{8,170}?(?:Directions?,? 20\d\d|, 20\d\d|(?=[;.,”\"’'])))|(Reserve Bank of India \([^()]{5,120}(?:\([^()]*\)[^()]{0,60})?\) Directions, 20\d\d)")
KINDS = ["Commercial Banks", "Small Finance Banks", "Payments Banks", "Local Area Banks", "Regional Rural Banks", "Urban Co-operative Banks", "Rural Co-operative Banks", "Non-Banking Financial Companies", "All India Financial Institutions", "Asset Reconstruction Companies", "Credit Information Companies"]
for number, title, lines, label in circulars:
    text, page = " ".join(lines), dict(rbi_number=number, subject=title); amended = [a for a in label["amends"] if a["relation"] == "amends"]; others = [a for a in label["amends"] if a["relation"] != "amends"]
    if amended: field("R the document that it changes", "amends", dict(page, amends="; ".join(a["instrument_title"] for a in amended)))
    if others: field("W a document that it repeals or replaces, answer: it changes it", "amends", dict(page, amends=others[0]["instrument_title"]))
    known, done = [v1.core(a["instrument_title"]) for a in label["amends"]], set()
    for a, b in NAMES.findall(text):
        name = (a or b).strip(" ,-–—"); c = v1.core(name)
        if not c or c in done or c in " ".join(known) or any(k and k in c for k in known) or re.search(r"(?i)\bfollowing|\bshall\b|\bwords\b", name) or v1.flat(name) == v1.flat(title): continue
        done.add(c); field("W a document that it only mentions, answer: it changes it", "amends", dict(page, amends=name))
    who, dealers = "; ".join(label["applies_to"] or []), re.search(r"A\.?\s?P\.?\s*\(\s*DIR Series\s*\)[^\n]{0,30}?No\.?\s*\d+", " ".join(lines[:25]))
    if dealers:
        page["reference_number"] = dealers.group(0); to = next((l for l in lines[:40] if re.match(r"(?i)\W*(?:to\b\W*)?all\b", l) and len(l) < 200), ""); below = re.search(r"(?i)attention of (?:all )?(?:the )?((?:authori[sz]ed|AD\b)[^.,;]{5,90}?)(?:\s+is invited|,|\.)", text)
        if to: field("R who must follow it", "applies_to", dict(page, applies_to=to))
        if below: field("W 'All ...' at the top, answer: the group in the text below", "applies_to", dict(page, applies_to=below.group(1)))
    elif re.search(v1.KNOWN, v1.full_names(who).lower()): field("R who must follow it", "applies_to", dict(page, applies_to=who))
    if re.search(r"(?i)reserve bank of india\s*\(", title):
        for k in KINDS:
            if v1.flat(k) not in v1.flat(title) + v1.flat(who): field("W who must follow it, answer: another kind of bank", "applies_to", dict(page, applies_to=k))

print(f"{len(circulars)} circulars, {len(orders)} order sentences\n")
for side, name in (("W", "WRONG answers"), ("R", "RIGHT answers")):
    print(f"{name:72s}{'tried':>7s}{'version 1 accepts':>20s}{'version 2 accepts':>20s}")
    for k, (n, a, b) in score.items():
        if k[0] == side: print(f"  {k[2:]:70s}{n:7d}{a:20d}{b:20d}")
    print()
