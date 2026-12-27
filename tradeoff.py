"""The trade-off that Track 3 asks for: accuracy among accepted answers against the share sent to a person, on every test.

python tradeoff.py

For the answers to the first eight questions of every circular in an answer key. Each answer gets a status: accept, review (sent to a person)
or abstain (the circular does not say). "Patram alone" accepts every answer. "First checks" is version 1, locked before the 28 test circulars and their bad copies were read.
"Normal checks" is Undoc as it is today, version 2.1: written after the first result, so on the 28 it is no fair test.
"Strict checks" always send who must follow a circular and what it changes or replaces to a person (strict.py).
The rule changes are counted in versions.py and fresh.py. Every check here was locked before the 12 newest circulars were read, so that
row is a fair test of all three. On the other rows the strict checks are no fair test: they were chosen after we had seen those mistakes.
"""
import importlib.util, sys
from collections import Counter
from pathlib import Path
from evaluate import HERE, Judge, read_raw
from every_change import add_lines
from fresh import fresh
from newest import with_both_keys, with_key
from strict import strict
import undoc_check, undoc_check_v1
from undoc_check import ABSTAIN, ACCEPT, REVIEW

SETS = [("28 test circulars", "test.jsonl", "clean", None), ("The same 28 as a phone photo", "stress.jsonl", "photo", None), ("The same 28 as an old fax", "stress.jsonl", "fax", None),
        ("The same 28 with an office stamp", "stress.jsonl", "stamp", None), ("12 new circulars on the capital rule", "timeline.jsonl", "clean", None), ("12 newest circulars (fair test of all)", "fresh.jsonl", "clean", fresh)]
WHO = ("Patram alone", "Version 1, locked before", "Normal checks, version 2.1", "Strict checks")

def first_judge():
    """The judge with version 1 of the checks, which gave the first result on the 28 test circulars."""
    spec = importlib.util.spec_from_file_location("evaluate_first", HERE / "evaluate.py"); first = importlib.util.module_from_spec(spec); sys.modules["undoc_check"] = undoc_check_v1
    try: spec.loader.exec_module(first)
    finally: sys.modules["undoc_check"] = undoc_check
    return first.Judge()

def counts(file, variant, key=None):
    """{who: Counter(accept, abstain, review, right accepted, wrong accepted, right abstained, wrong abstained)} for one test."""
    judge = with_key(key, Judge) if key else with_both_keys(Judge); out = {w: Counter() for w in WHO}; first = None if key or file == "timeline.jsonl" else first_judge()
    for (name, v), raw in read_raw((HERE / "results" / file).read_text(encoding="utf-8").splitlines()).items():
        if v != variant: continue
        two = judge(name, raw)
        if not judge.key_for(name, two["number"]): continue
        for who, r in ([("Version 1, locked before", first(name, raw))] if first else []) + [("Normal checks, version 2.1", add_lines(two, raw)), ("Strict checks", strict(add_lines(two, raw)))]:
            for x in r["fields"]:
                if x["alone_ok"] is None: continue
                c = out[who]; c[x["status"]] += 1
                if x["status"] != REVIEW: c[("right " if x["ok"] else "wrong ") + x["status"]] += 1
        for x in two["fields"]:
            if x["alone_ok"] is not None: c = out["Patram alone"]; c[ACCEPT] += 1; c["right accept" if x["alone_ok"] else "wrong accept"] += 1
    return out

def rows():
    for title, file, variant, key in SETS:
        for who, c in counts(file, variant, key).items():
            n = c[ACCEPT] + c[ABSTAIN] + c[REVIEW]
            if not n: continue
            yield dict(test=title, who=who, answers=n, accepted=c[ACCEPT], abstained=c[ABSTAIN], person=c[REVIEW], right=c["right accept"], wrong=c["wrong accept"],
                       wrong_abstained=c["wrong abstain"], share_person=c[REVIEW] / n, accuracy=c["right accept"] / c[ACCEPT] if c[ACCEPT] else 0.0)

if __name__ == "__main__":
    print(f"{'':44s}{'answers':>8s}{'accepted':>10s}{'right among':>13s}{'wrong':>7s}{'abstained':>11s}{'sent to':>10s}\n{'':44s}{'':8s}{'':10s}{'accepted':>13s}{'accepted':>9s}{'(wrong)':>9s}{'a person':>10s}")
    last = ""
    for r in rows():
        if r["test"] != last: print(f"\n{r['test']}"); last = r["test"]
        print(f"  {r['who']:42s}{r['answers']:8d}{r['accepted']:10d}{100 * r['accuracy']:12.1f}%{r['wrong']:7d}{r['abstained']:7d} ({r['wrong_abstained']}){100 * r['share_person']:9.1f}%")
