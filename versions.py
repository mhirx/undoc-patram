"""Version 2, version 2.1 and the strict checks on every saved test. This repeats a table in README.md.

python versions.py                 add "show" to see every line that version 2.1 adds

Silent errors are counted as in new_circulars.py. "To a person" are the answers and the rule changes that wait for a person.
Version 2.1 and the strict checks were fixed before anyone had looked at Patram's answers about the last 2 new circulars (LOCKED.md). Only those 2 are a fair test
of them. All the other circulars had already shown us where to look.
"""
import sys
from collections import Counter
from evaluate import HERE, Judge, read_raw, stem
from every_change import add_lines
from new_circulars import lists
from new_texts import LAST
from newest import with_both_keys
from strict import strict
from undoc_check import REVIEW

NAMES = ("Patram alone", "version 2", "version 2.1", "strict checks")
SETS = [("Practice circulars", "practice", "clean", None), ("Test circulars", "test", "clean", None), ("The same as a phone photo", "stress", "photo", None), ("The same as an old fax", "stress", "fax", None),
        ("The same with an office stamp", "stress", "stamp", None), ("New circulars, the first 10", "timeline", "clean", False), ("New circulars, the last 2 (fair test)", "timeline", "clean", True)]

def scores(folder=HERE / "results"):
    """[(set, {name: Counter}, [every line that version 2.1 adds, in words])]"""
    judge, out = with_both_keys(Judge), []; saved = lambda name: read_raw((folder / name).read_text(encoding="utf-8").splitlines()) if (folder / name).exists() else {}
    for title, file, variant, last in SETS:
        total, added, copies = {n: Counter() for n in NAMES}, [], {stem(name): a for (name, _), a in saved(f"wording-{file}.jsonl").items()}
        for (name, v), raw in saved(f"{file}.jsonl").items():
            if v != variant or last is not None and (stem(name) in LAST) != last: continue
            two = judge(name, raw); key = judge.key_for(name, two["number"]); more = add_lines(two, raw, copies.get(stem(name), ()) if variant == "clean" else ()); alone = total["Patram alone"]
            for x in two["fields"]:
                if x["alone_ok"] is not None: alone["answers"] += 1; alone["silent"] += not x["alone_ok"]
            for who, r in (("version 2", two), ("version 2.1", more), ("strict checks", strict(more))):
                n = total[who]
                for x in r["fields"]:
                    if x["alone_ok"] is not None: n["answers for a person"] += x["status"] == REVIEW; n["silent"] += x["status"] != REVIEW and not x["ok"]
                if not two["change_score"]: continue
                (said, gone), (verdicts, lost), changes = lists(r, raw, judge.changes.get(key["rbi_number"], [])); n["changes for a person"] += sum(c["status"] == REVIEW for c in r["changes"])
                n["silent"] += len(lost) + sum(c["status"] != REVIEW and v == "wrong" for c, v in zip(r["changes"], verdicts))
                if who == "version 2": alone["changes"] += changes; alone["silent"] += said.count("wrong") + len(gone)
                if who == "version 2.1": added += [f"{r['number']} {c['where']} {c['action']}: {'a change in the key' if v == 'right' else 'not a change of its own'}. {c['reason']}" for c, v in list(zip(r["changes"], verdicts))[len(two["changes"]):]]
        if total["Patram alone"]: out.append((title, total, added))
    return out

if __name__ == "__main__":
    print(f"{'silent errors':40s}" + "".join(f"{n:>15s}" for n in NAMES) + f"\n{'to a person: answers + rule changes':40s}")
    for title, total, added in scores():
        a = total["Patram alone"]; print(f"\n{title}\n{'  %d answers, %d rule changes' % (a['answers'], a['changes']):40s}" + "".join(f"{total[n]['silent']:15d}" for n in NAMES))
        print(f"{'  to a person':40s}{'':15s}" + "".join(f"{'%d + %d' % (total[n]['answers for a person'], total[n]['changes for a person']):>15s}" for n in NAMES[1:]))
        for x in added if "show" in sys.argv else []: print("      extra line in " + x)
