"""The two newest circulars on the capital rule, scored with their own answer key.

python newest.py results/timeline.jsonl results/wording-timeline.jsonl

RBI/2026-27/286 (7 October 2026) and RBI/2026-27/297 (23 October 2026) are not in the locked answer keys. We wrote their correct answers on 26 December from the
printed circulars: for 286 after Patram had read it, for 297 before. They are in the files newest-*.csv, so the locked files stay as they are.
The checks and the scoring are the locked ones. One new text has no key: Annex III, paragraph 4 in 297, because it is a set of tables.
"""
import sys
from collections import Counter, defaultdict
import evaluate, wording_score
from quoted_names import add_wording
from review import look_up
from undoc_check import ACCEPT, REVIEW

locked = evaluate.table
def newest(name): return locked(name.replace("rbi-", "newest-"))
def with_key(table, make):
    """The locked judge or scorer, made with another key."""
    evaluate.table = wording_score.table = table
    try: return make()
    finally: evaluate.table = wording_score.table = locked
def with_both_keys(make):
    """For the page: the locked key, and the two newest circulars next to the other new circulars on the capital rule."""
    return with_key(lambda name: locked(name) + [dict(r, set="timeline") for r in newest(name)], make)

def results(paths):
    """The two circulars as Undoc sees them, and the totals: answers, rule changes and new texts."""
    judge, key, raw, words = with_key(newest, evaluate.Judge), with_key(newest, wording_score.Wordings), defaultdict(list), defaultdict(list)
    for path in paths:
        with open(path, encoding="utf-8") as f: groups = evaluate.read_raw(f)
        for (name, variant), a in groups.items():
            if variant == "clean" and judge.key_for(name): (words if "reading" in a[0] else raw)[name.lower()] += a
    docs, texts = [], Counter()
    for name, a in raw.items():
        d = dict(judge(name, a), variant="clean")
        if words[name]: found, missing = key(judge.key_for(name), add_wording(look_up(d, a), a, words[name])); texts += wording_score.count(found, missing); d = dict(found, variant="clean")
        docs.append(d)
    total = evaluate.evaluation(docs).get("clean")
    return docs, dict(answers=total["total"], changes=total["changes"], texts=texts) if total else None

if __name__ == "__main__":
    docs, total = results(sys.argv[1:])
    if not docs: sys.exit("Neither of the two circulars is in these files.")
    for d in docs: print(d["number"], d["title"])
    print(f"\n{'':14s}{'Patram alone':>15s}{'With Undoc':>32s}\n{'':14s}{'right  wrong':>15s}{'right  wrong  to a person':>32s}")
    for name, x in zip(("answers", "rule changes", "new texts"), total.values()): print(f"{name:14s}{x['alone_right']:8d}{x['alone_wrong']:7d}{x['right']:14d}{x['wrong']:7d}{x['review']:11d}")
    print()
    for d in docs:
        for x in d["fields"]:
            if x["alone_ok"] is False or x["ok"] is False or x["status"] == REVIEW: print(f"{d['number']} {x['field']}: Patram {'right' if x['alone_ok'] else 'wrong'}, {x['alone'][:70]!r}. Undoc: {x['status']}, {x['value'][:70]!r} {x['reason']}")
        for c in d["changes"]:
            if not c["ok"] or c["status"] != ACCEPT: print(f"{d['number']} {c['where']} {c['action']}: {'right' if c['ok'] else 'WRONG'}, Undoc: {c['status']} {c['reason']}")
            for w in c.get("wordings", []): print(f"{d['number']} new text of {w['where']}: Patram {'right' if w['alone_ok'] else '-' if w['key'] is None else 'wrong'}, Undoc: {w['status']}{'' if w['ok'] or w['key'] is None else ' (text is not right)'} {w['reason']}")
        for m in d["change_score"]["missed"]: print(f"{d['number']} {m}: not listed as it is in the circular")
