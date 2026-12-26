"""The fair test of version 2: all new circulars on the capital rule together, counted strictly.

python new_circulars.py results/timeline.jsonl

evaluate.py and newest.py look at every line of a list on its own. This file also looks at the list as a whole, so it differs from them in two places:
- Patram sometimes lists the same right change again. That is not a mistake, so it is not counted here. evaluate.py counts it as wrong for Patram alone.
- A rule change that is not in the list at all is worse than a wrong one. Here it is a silent error, unless Undoc warns that changes may be missing. evaluate.py does not count it.
The verdicts and the answer keys are the same. We wrote this count after we had seen the first 10 circulars, and before we looked at Patram's answers about the last 2.
Then we found that it was too kind in one place: a line about paragraph 267 stood for the missing change of paragraph 263(1). We corrected that afterwards (see LOCKED.md).
"""
import re, sys
from collections import Counter
import evaluate
from newest import newest, with_key
from undoc_check import ACCEPT, REVIEW, action_of, change_list, places, read_json, touches

OWN = re.compile(r"^\W*(?:\d+(?:\.\d+)*\s*\.?\s*)?(?:\(\w+\)\s*)*")                     # the number of the order itself: "4(5) After paragraph 267, ..."
def about(sentence, change):
    """Can a line with this sentence be about this change? Not when the sentence names another place."""
    said = places(OWN.sub("", sentence)); return not said or any(touches(o, said) for o in change["at"])
def compare(lines, want):
    """lines: [(where, action, sentence)]. want: the changes in the key. Returns ("right", "again" or "wrong" for every line, the changes that have no line at all).
    A line with a wrong place stands for one missing change, when its sentence can be about it: that is a mistake, but the change is not lost. An empty line is the warning that changes may be missing."""
    left, used, verdicts = list(want), [], []
    for where, act, _ in lines:
        fits = lambda w: action_of(act) == w["action"] and any(o <= places(where) and len(places(where) - o) <= 2 for o in w["at"]); hit = next((w for w in left if fits(w)), None)
        if hit: left = [w for w in left if w is not hit]; used.append(hit)
        verdicts.append("right" if hit else "again" if any(map(fits, used)) else "wrong")
    for (_, _, sentence), v in zip(lines, verdicts):
        hit = next((w for w in left if about(sentence, w)), None) if v == "wrong" else None; left = [w for w in left if w is not hit]
    return verdicts, [] if any(not where and not act for where, act, _ in lines) else left

def lists(r, raw, rows):
    """One circular: r is Undoc's result, raw are Patram's answers, rows are its changes in the key. Returns what compare says about Patram's own list and about Undoc's list."""
    latest, want = {}, [dict(at=[places(w) for w in [c["where"]] + c["where_also_ok"].split(";") if w.strip()], action=c["action"], name=f"{c['where']} {c['action']}") for c in rows if c["change_no"] != "0"]
    for a in raw:
        if a["prompt"] == "changes": latest[a["page"]] = read_json(a["answer"])
    return compare(change_list([latest[p] for p in sorted(latest)]), want), compare([(c["where"], c["action"], c["quote"]) for c in r["changes"]], want), len(want)

def score(paths):
    """The totals {who: Counter}, and one line of text for every silent error with Undoc."""
    judges, total, errors, seen = [evaluate.Judge(), with_key(newest, evaluate.Judge)], {"alone": Counter(), "undoc": Counter()}, [], set()
    for path in paths:
        with open(path, encoding="utf-8") as f: groups = evaluate.read_raw(f)
        for (name, variant), raw in groups.items():
            judge = next((j for j in judges if j.key_for(name)), None); key = judge.key_for(name) if judge else None
            if variant != "clean" or not key or key["set"] not in ("timeline", "newest") or key["rbi_number"] in seen: continue
            seen.add(key["rbi_number"]); r, alone, undoc = judge(name, raw), total["alone"], total["undoc"]
            for x in r["fields"]:
                if x["alone_ok"] is None: continue
                alone["answers"] += 1; alone["right answers" if x["alone_ok"] else "wrong answers"] += 1; undoc["answers for a person" if x["status"] == REVIEW else "right answers" if x["ok"] else "wrong answers"] += 1
                if x["status"] != REVIEW and not x["ok"]: errors.append(f"{r['number']} {x['field']}: {x['value'][:80]!r} is wrong")
            (said, gone), (verdicts, lost), n = lists(r, raw, judge.changes[key["rbi_number"]]); alone["changes"] += n; alone.update(f"{v} changes" for v in said); alone["lost changes"] += len(gone)
            undoc["lost changes"] += len(lost); errors += [f"{r['number']} {w['name']}: not in Undoc's list" for w in lost]
            for c, v in zip(r["changes"], verdicts):
                undoc[f"{v} changes" if c["status"] == ACCEPT else "changes for a person"] += 1
                if c["status"] == ACCEPT and v == "wrong": errors.append(f"{r['number']} {c['where']} {c['action']}: accepted, but not right. The sentence: {c['quote'][:120]!r}")
    for n in total.values(): n["silent"] = n["wrong answers"] + n["wrong changes"] + n["lost changes"]
    return len(seen), total, errors

if __name__ == "__main__":
    circulars, total, errors = score(sys.argv[1:]); a, u = total["alone"], total["undoc"]; done = u["right answers"] + u["wrong answers"]
    if not circulars: sys.exit("None of the new circulars is in these files.")
    print(f"New circulars on the capital rule: {circulars} circulars, {a['answers']} answers, {a['changes']} rule changes\n\n{'':24s}{'Patram alone':>14s}{'With Undoc':>14s}")
    for k in ("right answers", "right changes", "answers for a person", "changes for a person", "wrong answers", "wrong changes", "lost changes", "silent"): print(f"{'SILENT ERRORS' if k == 'silent' else k:24s}{a[k]:14d}{u[k]:14d}")
    print(f"\nanswered without a person: {100 * done / a['answers']:.0f}%, of which right: {100 * u['right answers'] / done:.0f}%\nnot counted: {a['again changes']} lines where Patram listed a right change again\n\nWhat got through with Undoc:"); print("\n".join(errors) or "nothing")
