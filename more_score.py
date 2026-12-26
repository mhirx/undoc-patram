"""Version 4: are the five more answers right? They are compared with more-answer-key.csv.

python more_score.py results/more-practice.jsonl results/practice.jsonl
python more_score.py results/more-test.jsonl results/test.jsonl results/more-timeline.jsonl results/timeline.jsonl

Files whose name starts with "more" hold Patram's answers to the five more questions. The others hold its answers to the first eight questions,
which give the RBI number and the reference number. An answer is right when it is the same as in the key. For a deadline and for changed numbers,
a circular can have several: the answer is right when everything in it is in the key, and it names at least one when the key has one.
"""
import re, sys
from collections import defaultdict
from pathlib import Path
from evaluate import HERE, Judge, read_raw, stem, table
from more_fields import FIELDS4
from undoc_check import ABSTAIN, ACCEPT, REVIEW, blank, kinds, text
from undoc_check4 import amounts, check_more, deadline_set, department_code, same_act

KEY = "more-answer-key.csv"
LABELS4 = dict(department="Department", act="Act and section", deadline="Deadline", exempt="Who does not have to follow it", limits="Old and new number")
def pairs(s):
    """'100% -> 125%; ₹5 lakh -> ₹10 lakh' -> {('100%', '125%'), ('5', '10')}: the numbers as printed, without ₹, lakh or crore, which are often left out."""
    out = set()
    for p in str(s).split(";"):
        a, _, b = (re.sub(r"(?i)₹|\brs\.?|\binr\b|\bcrores?\b|\blakhs?\b", " ", x) for x in p.partition("->")); a, b = amounts(a), amounts(b)
        if len(a) == 1 and len(b) == 1: out.add((a[0], b[0]))
    return out
STOP = {"those", "such", "by", "under", "the", "of", "said", "act", "which", "are", "is", "from", "section", "sections", "in", "terms", "as", "per", "an", "to", "that", "who"}
def who(s): return kinds(re.sub(r"(?i)reserve bank of india|\brbi\b", " ", text(s))) - STOP              # the kinds of banks or companies, without the filler words
def right(field, key, value):
    """Is this value the same as the key? None when the circular is not in the key."""
    if key is None: return None
    want = key[field]
    if blank(want) or blank(value): return blank(want) and blank(value)
    if field == "department": return department_code(value) == department_code(want)
    if field == "act": return same_act(value, want)
    if field == "deadline": got = deadline_set(value); return bool(got) and got <= deadline_set(want)
    if field == "exempt": return any(who(value) == who(w) for w in want.split("|"))
    got = pairs(value); return bool(got) and got <= pairs(want)

def keys(): return {r["rbi_number"]: r for r in table(KEY)} if (HERE / KEY).exists() else {}
def judged(more_raw, result, key):
    """The five more answers of one circular, each with ok (Undoc's answer is right) and alone_ok (Patram's own answer is right)."""
    out = []
    for f, x in check_more(more_raw, result).items():
        value = "" if x["status"] == ABSTAIN else x["value"]
        out.append(dict(x, ok=right(f, key, value), alone_ok=right(f, key, x["alone"])))
    return out

def score(paths):
    """{set: {field: counts}} for every circular in the key, and the judged answers of each circular."""
    more, main = defaultdict(list), []
    for p in paths:
        lines = Path(p).read_text(encoding="utf-8").splitlines()
        if Path(p).name.startswith("more"): [more[stem(f)].append(a) for (f, v), raw in read_raw(lines).items() if v == "clean" for a in raw]
        else: main += lines
    judge, key, docs, total = Judge(), keys(), [], defaultdict(lambda: {f: dict(alone_right=0, alone_wrong=0, right=0, wrong=0, review=0) for f in FIELDS4})
    for (name, variant), raw in read_raw(main).items():
        if variant != "clean" or stem(name) not in more: continue
        r = judge(name, raw); k = judge.key_for(name, r["number"]); row = key.get(k["rbi_number"] if k else r["number"])
        answers = judged(more[stem(name)], r, row); docs.append(dict(file=name, number=r["number"], set=row["set"] if row else "", answers=answers))
        if not row: continue
        for x in answers:
            c = total[row["set"]][x["field"]]; c["alone_right" if x["alone_ok"] else "alone_wrong"] += 1
            c["review" if x["status"] == REVIEW else "right" if x["ok"] else "wrong"] += 1
    return total, docs

if __name__ == "__main__":
    total, docs = score([a for a in sys.argv[1:] if a != "show"])
    if "show" in sys.argv[1:]:
        for d in docs:
            for x in d["answers"]:
                if x["ok"] is False or x["alone_ok"] is False or x["status"] == REVIEW: print(f"  {d['number']:22s}{x['field']:11s}{x['status']:8s}{'right' if x['ok'] else 'WRONG' if x['ok'] is False else '':6s} {x['value'][:70]!r} | Patram: {x['alone'][:50]!r} | {x['reason']}")
    for s, fields in total.items():
        n = sum(c["alone_right"] + c["alone_wrong"] for c in fields.values())
        print(f"\n{s}: {n // len(FIELDS4)} circulars, {n} answers\n{'':32s}{'Patram alone':>14s}{'With Undoc':>32s}\n{'':32s}{'right  wrong':>14s}{'right  wrong  to a person':>32s}")
        for f, c in fields.items(): print(f"{LABELS4[f]:32s}{c['alone_right']:7d}{c['alone_wrong']:7d}{c['right']:12d}{c['wrong']:7d}{c['review']:11d}")
        t = {k: sum(c[k] for c in fields.values()) for k in ("alone_right", "alone_wrong", "right", "wrong", "review")}
        print(f"{'TOTAL':32s}{t['alone_right']:7d}{t['alone_wrong']:7d}{t['right']:12d}{t['wrong']:7d}{t['review']:11d}")
