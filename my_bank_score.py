"""What must my bank do? Is a circular ever left out for a type of bank or company that must follow it?

python my_bank_score.py results/practice.jsonl results/more-practice.jsonl
python my_bank_score.py results/test.jsonl results/timeline.jsonl results/more-test.jsonl

For every circular in the answer key and each of the 11 types in my_bank.py, three lists are made with the same rules:
from the answer key (who must follow it, and who does not have to), from Undoc's answers, and from Patram's own answers without any check.
A circular that the key's list shows (as "yes" or "maybe") and another list leaves out is a silent error: nobody would ever look at it.
A circular that the key's list leaves out and another list shows costs a person a minute.
The rules that turn names into types were written with the practice circulars and the 459 other circulars, after the test results of
the other questions were known. So this is no blind test: it shows whether a wrong answer can drop a circular from the list.

Files whose name starts with "more" hold Patram's answers to the five more questions (version 4). Without them, Undoc does not know who is exempt.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path
from evaluate import Judge, read_raw, stem
from more_score import judged, keys
from my_bank import KINDS, MAYBE, NO, YES, verdict
from newest import with_both_keys
from undoc_check import ABSTAIN, ACCEPT, blank

def said(value):
    """An answer that is simply taken as it is: what a list made from Patram alone, or from the key, would use."""
    return dict(value=value or "", status=ABSTAIN if blank(value) else ACCEPT, quote="")

def score(paths):
    """{set: Counter} over every (circular, type) pair, and the pairs where a list left out a circular that applies."""
    more, main = defaultdict(list), []
    for p in paths:
        lines = Path(p).read_text(encoding="utf-8").splitlines()
        if Path(p).name.startswith("more"): [more[stem(f)].extend(raw) for (f, v), raw in read_raw(lines).items() if v == "clean"]
        else: main += lines
    judge, extra, total, dropped, seen = with_both_keys(Judge), keys(), defaultdict(Counter), [], set()
    for (name, variant), raw in read_raw(main).items():
        if variant != "clean": continue
        r = judge(name, raw); k = judge.key_for(name, r["number"])
        if not k or k["rbi_number"] in seen: continue
        seen.add(k["rbi_number"]); row = extra.get(k["rbi_number"]); f = {x["field"]: x for x in r["fields"]}
        m = {x["field"]: x for x in judged(more[stem(name)], r, row)} if stem(name) in more else {}
        exempt_key = (row["exempt"].split("|")[0].strip() if row and row["exempt"] != "none" else "")
        t = total[k["set"]]; t["circulars"] += 1; t["with five more answers"] += bool(m)
        for kind in KINDS:
            want = verdict(said(k["applies_to"]), said(exempt_key) if row else None, kind, said(k["subject"]))[0]
            undoc = verdict(f["applies_to"], m.get("exempt"), kind, f["subject"])[0]
            alone = verdict(said(f["applies_to"]["alone"]), said(m["exempt"]["alone"]) if m else None, kind, said(f["subject"]["alone"]))[0]
            t["pairs"] += 1; t[f"key {want}"] += 1
            for who, got in (("undoc", undoc), ("alone", alone)):
                if want != NO and got == NO: t[f"{who} left out wrongly"] += 1; dropped.append((who, k["set"], k["rbi_number"], kind, want, (f["applies_to"]["value"], m["exempt"]["value"] if m else "") if who == "undoc" else (f["applies_to"]["alone"], m["exempt"]["alone"] if m else "")))
                elif want == NO and got != NO: t[f"{who} shown, not for them"] += 1
                elif want == NO: t[f"{who} left out rightly"] += 1
                else: t[f"{who} shown as {got}"] += 1
    return total, dropped

if __name__ == "__main__":
    total, dropped = score(sys.argv[1:])
    for s, t in total.items():
        print(f"\n{s}: {t['circulars']} circulars ({t['with five more answers']} with the five more answers), {t['pairs']} pairs of circular and type")
        print(f"  The key's list:  {t['key yes']} apply, {t['key maybe']} may apply, {t['key no']} do not apply")
        print(f"  {'':34s}{'Patram alone':>14s}{'With Undoc':>12s}")
        for name, key in (("shown, and it applies", "shown as yes"), ("shown as maybe, and it applies", "shown as maybe"), ("left out rightly", "left out rightly"),
                          ("shown, but not for them", "shown, not for them"), ("LEFT OUT WRONGLY (silent error)", "left out wrongly")):
            print(f"  {name:34s}{t['alone ' + key]:14d}{t['undoc ' + key]:12d}")
    for who, s, number, kind, want, value in dropped: print(f"  left out by {'Undoc' if who == 'undoc' else 'Patram alone'}: {s} {number} for {kind} (key: {want}). Who must follow it: {value[0]!r}. Who does not have to: {value[1]!r}")
