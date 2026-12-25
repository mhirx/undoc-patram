"""Is our "Patram alone" fair? Patram reads page by page, so somebody has to pick one answer from several pages.

evaluate.py takes the first page that gives an answer. This script also tries the last page and the most common answer, on the same saved answers.

python baselines.py results/test.jsonl results/stress.jsonl
"""
import sys
from collections import Counter, defaultdict
from evaluate import CONDITIONS, FIELDS, Judge, blank, correct, read_json, read_raw, text

WAYS = {"first page": lambda v: v[0], "last page": lambda v: v[-1], "most common": lambda v: Counter(v).most_common(1)[0][0]}

def wrong_answers(groups):
    """{condition: {way: {question: wrong answers}}}, only for questions that have an answer in the key. Rule changes are not picked from several pages, so they stay the same."""
    judge, out = Judge(), defaultdict(lambda: {w: Counter() for w in WAYS})
    for (name, variant), raw in groups.items():
        latest = {a["page"]: read_json(a["answer"]) for a in raw if a["prompt"] == "fields"}; pages = [latest[p] for p in sorted(latest) if latest[p]]
        header = next((read_json(a["answer"]) for a in raw if a["prompt"] == "header"), None) or {}; key = judge.key_for(name, text(header.get("rbi_number")))
        if not key: continue
        for f in FIELDS:
            said = [text(p[f]) for p in pages if not blank(p.get(f))]
            for w, pick in WAYS.items(): out[variant][w][f] += correct(f, key, pick(said) if said else "") is False
    return out

if __name__ == "__main__":
    lines = [l for path in sys.argv[1:] for l in open(path, encoding="utf-8")]
    for variant, ways in wrong_answers(read_raw(lines)).items():
        print(f"\n{CONDITIONS[variant]}: wrong answers from Patram alone, without the rule changes")
        for w, by in ways.items(): print(f"  {w:12s}{sum(by.values()):4d}   " + ", ".join(f"{f} {n}" for f, n in by.items() if n))
        print(f"  {'best of all':12s}{sum(min(by[f] for by in ways.values()) for f in FIELDS):4d}   the best way for each question, picked afterwards")
