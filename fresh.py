"""The 12 newest circulars: one fair test of every locked check at once.

python fresh.py results/fresh.jsonl results/more-fresh.jsonl          add "show" to see every answer that is wrong or goes to a person

On 27 December 2026 Patram read the 14 newest notifications on RBI's website, in the order of the website, without choosing. The one of 24 December
that we already had was left out. A rule fixed before anyone saw an answer: a circular of more than 20 pages is left out. Two were (33 and 22 pages),
so 12 remain, with 141 pages. While Patram read, we wrote their answer key (fresh-*.csv) from the printed text, as for every other key, and locked it
with this file before anyone opened Patram's answers about them.

Every check was locked before Patram read these circulars: version 2 (undoc_check.py), version 2.1 (every_change.py), the strict checks (strict.py),
the five more answers of version 4 (undoc_check4.py) and "What must my bank do?" (my_bank.py). Silent errors are counted as in versions.py.
Version 2.1 is scored without Patram's copies of the pages: those are made last, for version 3, and version 3 is not scored here, because the key
of a new text word for word needs RBI's own web text.
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path
from evaluate import Judge, read_raw, stem, table
from every_change import add_lines
from more_fields import FIELDS4
from more_score import judged
from my_bank import KINDS, NO, verdict
from new_circulars import lists
from newest import locked, with_key
from strict import strict
from undoc_check import ABSTAIN, ACCEPT, REVIEW, blank

NAMES = ("Patram alone", "version 2", "version 2.1", "strict checks")
def fresh(name): return locked(name.replace("rbi-", "fresh-"))
def said(value): return dict(value=value or "", status=ABSTAIN if blank(value) else ACCEPT, quote="")

def score(paths):
    """The counts of every check on the 12 circulars, and every answer that is wrong or goes to a person, in words."""
    more, main = defaultdict(list), []
    for p in paths:
        lines = Path(p).read_text(encoding="utf-8").splitlines()
        if Path(p).name.startswith("more"): [more[stem(f)].extend(raw) for (f, v), raw in read_raw(lines).items() if v == "clean"]
        else: main += lines
    judge, five = with_key(fresh, Judge), {r["rbi_number"]: r for r in table("fresh-more-answer-key.csv")}
    eight, four, bank, shown, seen = {n: Counter() for n in NAMES}, {f: Counter() for f in FIELDS4}, Counter(), [], set()
    for (name, variant), raw in read_raw(main).items():
        if variant != "clean": continue
        two = judge(name, raw); key = judge.key_for(name, two["number"])
        if not key or key["rbi_number"] in seen: continue
        seen.add(key["rbi_number"]); rows = judge.changes.get(key["rbi_number"], []); wider = add_lines(two, raw, ()); alone = eight["Patram alone"]; alone["circulars"] += 1
        for x in two["fields"]:
            if x["alone_ok"] is not None: alone["answers"] += 1; alone["silent"] += not x["alone_ok"]
            if x["alone_ok"] is False or x["ok"] is False or x["status"] == REVIEW: shown.append(f"  {key['rbi_number']:22s} {x['field']:17s} {x['status']:8s}{'right' if x['ok'] else 'WRONG' if x['ok'] is False else '':6s} {str(x['value'])[:60]!r} | Patram: {str(x['alone'])[:40]!r} | {x['reason']}")
        for who, r in (("version 2", two), ("version 2.1", wider), ("strict checks", strict(wider))):
            n = eight[who]
            for x in r["fields"]:
                if x["alone_ok"] is not None: n["answers for a person"] += x["status"] == REVIEW; n["silent"] += x["status"] != REVIEW and not x["ok"]
            (mine, gone), (verdicts, lost), count = lists(r, raw, rows); n["changes for a person"] += sum(c["status"] == REVIEW for c in r["changes"])
            n["silent"] += len(lost) + sum(c["status"] != REVIEW and v == "wrong" for c, v in zip(r["changes"], verdicts)); n["lost changes"] += len(lost)
            if who == "version 2":
                alone["changes"] += count; alone["silent"] += mine.count("wrong") + len(gone)
                shown += [f"  {key['rbi_number']:22s} change lost, nobody warned: {w['name']}" for w in lost]
        m = {x["field"]: x for x in judged(more[stem(name)], two, five.get(key["rbi_number"]))} if stem(name) in more else {}
        for f, x in m.items():
            c = four[f]; c["alone right" if x["alone_ok"] else "alone wrong"] += 1; c["to a person" if x["status"] == REVIEW else "right" if x["ok"] else "silent"] += 1
            if x["alone_ok"] is False or x["ok"] is False or x["status"] == REVIEW: shown.append(f"  {key['rbi_number']:22s} {f:17s} {x['status']:8s}{'right' if x['ok'] else 'WRONG' if x['ok'] is False else '':6s} {x['value'][:60]!r} | Patram: {x['alone'][:40]!r} | {x['reason']}")
        row, f = five.get(key["rbi_number"]), {x["field"]: x for x in two["fields"]}
        for kind in KINDS:
            want = verdict(said(key["applies_to"]), said(row["exempt"].split("|")[0].strip() if row and row["exempt"] != "none" else ""), kind, said(key["subject"]))[0]
            for who, got in (("undoc", verdict(f["applies_to"], m.get("exempt"), kind, f["subject"])[0]), ("alone", verdict(said(f["applies_to"]["alone"]), said(m["exempt"]["alone"]) if m else None, kind, said(f["subject"]["alone"]))[0])):
                bank[f"{who} pairs"] += 1
                if want != NO and got == NO: bank[f"{who} left out wrongly"] += 1; shown.append(f"  {key['rbi_number']:22s} left out of the list for {kind} by {'Undoc' if who == 'undoc' else 'Patram alone'}")
                elif want == NO and got != NO: bank[f"{who} shown, not for them"] += 1
    return eight, four, bank, shown

if __name__ == "__main__":
    eight, four, bank, shown = score([a for a in sys.argv[1:] if a != "show"])
    a = eight["Patram alone"]
    print(f"{a['circulars']} circulars, {a['answers']} answers to the first eight questions, {a['changes']} rule changes in the key\n\n{'silent errors':38s}" + "".join(f"{n:>15s}" for n in NAMES))
    print(f"{'  answers and rule changes':38s}" + "".join(f"{eight[n]['silent']:15d}" for n in NAMES) + f"\n{'  to a person: answers + rule changes':38s}{'':15s}" + "".join(f"{'%d + %d' % (eight[n]['answers for a person'], eight[n]['changes for a person']):>15s}" for n in NAMES[1:]))
    print(f"\nFive more answers (version 4){'':9s}{'Patram alone':>15s}{'With Undoc':>32s}\n{'':38s}{'right  wrong':>15s}{'right  silent  to a person':>32s}")
    for f, c in four.items(): print(f"  {f:36s}{c['alone right']:8d}{c['alone wrong']:7d}{c['right']:12d}{c['silent']:8d}{c['to a person']:12d}")
    t = {k: sum(c[k] for c in four.values()) for k in ("alone right", "alone wrong", "right", "silent", "to a person")}
    print(f"  {'all five':36s}{t['alone right']:8d}{t['alone wrong']:7d}{t['right']:12d}{t['silent']:8d}{t['to a person']:12d}")
    print(f"\nWhat must my bank do? {bank['undoc pairs']} pairs of circular and type\n  wrongly left out: Patram alone {bank['alone left out wrongly']}, with Undoc {bank['undoc left out wrongly']}\n  shown, but not for them: Patram alone {bank['alone shown, not for them']}, with Undoc {bank['undoc shown, not for them']}")
    if "show" in sys.argv: print("\n" + "\n".join(shown))
