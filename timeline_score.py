"""Is the rule timeline right? For every day, it is compared with the timeline made from the answer key.

python timeline_score.py results/timeline.jsonl results/test.jsonl

This measure was written before Patram had read the new circulars on the capital rule. The days run from the first change of that rule
to the day when the last change in the answer key starts. A day is right when every circular in the key stands where it belongs:
in force, starting later, or replaced. A circular that is not in the key is left out, because nobody can say if its place is right.

The last line, "after a person", was added on 26 December, after the first result. It shows the timeline when a person has settled everything that Undoc sent
to review. The person's answers come from the answer key, so it supposes that the person makes no mistake.
"""
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from evaluate import Judge, read_raw, table
from review import merge, name_of, offers, settled, shown, tidy
from timeline import NOT_ISSUED, timelines
from undoc_check import ABSTAIN, ACCEPT, REVIEW, blank, core, one_date

RULE = "Reserve Bank of India (Commercial Banks – Prudential Norms on Capital Adequacy) Directions, 2025"
FIRST, LAST = date(2026, 1, 9), date(2027, 4, 1)
DAYS = [str(FIRST + timedelta(n)) for n in range((LAST - FIRST).days + 1)]

def perfect(r):
    """A circular of the answer key, judged as if Patram and Undoc made no mistake."""
    changes = [c for c in table("rbi-changes-answer-key.csv") if c["rbi_number"] == r["rbi_number"]]
    f = lambda n, v, q="": dict(field=n, value="" if v == "none" else v, status=ACCEPT if v not in ("", "none") else ABSTAIN, reason="", quote=q)
    start = {"dated": r["start_date"], "immediate": "immediate", "not_stated": ""}[r["start_type"]]
    return dict(number=r["rbi_number"], title=r["subject"], date=r["issue_date"], fields=[f("rbi_number", r["rbi_number"]), f("issue_date", r["issue_date"]), f("subject", r["subject"]), f("amends", r["amends"]), f("replaces", r["replaces"]), f("start_date", start, r["proof_line"])],
                changes=[dict(where=c["where"], action=c["action"], status=ACCEPT) for c in changes])

def alone(d):
    """The same circular with Patram's first answers and no checks."""
    v = {x["field"]: "" if blank(x["alone"]) else x["alone"] for x in d["fields"]}; v["start_date"] = one_date(v["start_date"]) or ("immediate" if "immediate" in v["start_date"].lower() else "")
    return dict(d, number=v["rbi_number"], title=v["subject"], date=one_date(v["issue_date"]) or "", fields=[dict(x, value=v[x["field"]], status=ACCEPT if v[x["field"]] else ABSTAIN) for x in d["fields"]])

def after_a_person(d, truth):
    """The same circular when a person has settled every review with the right answer, and how many answers that took."""
    right = {x["field"]: x["value"] for x in truth["fields"]}; asked = [x for x in d["fields"] + d["changes"] if x["status"] == REVIEW and x.get("field") != "applies_to"]          # who must follow it does not matter for the timeline
    said = [dict(item=name_of(x), shown=shown(x), answer=tidy(x["field"], right[x["field"]]) if "field" in x else (offers(x) or [None])[0] if x["ok"] else None) for x in asked]
    return settled(merge(d, said)), len(said)

def on(circulars, day):
    """{number: status} on that day, and whether the timeline says Accept."""
    t = next((t for t in timelines(circulars, day) if core(t["document"]) == core(RULE)), None)
    return ({e["number"]: e["status"] for e in t["circulars"] if e["status"] != NOT_ISSUED}, t["trusted"]) if t else ({}, False)

def score(circulars, truth, warns=True):
    """Counter of days: right, wrong (nobody is warned) and person. And {(circular, what it says, what is right): days} for all that is not right."""
    days, off = Counter(), defaultdict(list)
    for day in DAYS:
        want, (said, trusted) = on(truth, day)[0], on(circulars, day); bad = [(n, said.get(n, "missing"), s) for n, s in want.items() if said.get(n) != s]
        days["person" if warns and not trusted else "wrong" if bad else "right"] += 1
        for b in bad: off[b].append(day)
    return days, off

if __name__ == "__main__":
    if not sys.argv[1:]: sys.exit(__doc__)
    judge = Judge(); groups = read_raw([l for p in sys.argv[1:] for l in open(p, encoding="utf-8")]); keys = {r["rbi_number"]: r for r in table("rbi-circulars-answer-key.csv") if core(r["amends"]) == core(RULE)}
    read = {}
    for (name, variant), raw in groups.items():
        d = judge(name, raw); key = judge.key_for(name, d["number"])
        if variant == "clean" and key and key["rbi_number"] in keys: read[key["rbi_number"]] = d
    truth = [perfect(r) for r in keys.values()]; print(f"The capital rule for commercial banks: {len(read)} of the {len(keys)} circulars in the key, every day from {FIRST} to {LAST} ({len(DAYS)} days)\n\n{'days':20s}{'right':>7s}{'wrong, no warning':>20s}{'to a person':>14s}")
    if len(read) < len(keys): print("Not read yet: " + ", ".join(sorted(set(keys) - set(read))))
    final = [after_a_person(d, next(t for t in truth if t["number"] == n)) for n, d in read.items()]
    for name, circulars, warns in (("Patram alone", [alone(d) for d in read.values()], False), ("Patram + Undoc", list(read.values()), True), ("After a person", [d for d, _ in final], True)):
        days, off = score(circulars, truth, warns); print(f"{name:20s}{days['right']:7d}{days['wrong']:20d}{days['person']:14d}")
        for (n, said, right), when in sorted(off.items()): print(f"    {n:18s} {said:10s} but it is {right:10s} {len(when):4d} days, first on {when[0]}")
    print(f"\n\"After a person\": {sum(n for _, n in final)} answers settled in {sum(n > 0 for _, n in final)} circulars, with the answers from the key")
