"""The new texts of changed rules, word for word: every version of the rules on every set. This repeats the table in README.md.

python new_texts.py                add "show" to see every new text that is wrong or goes to a person

Each version was locked before anyone had looked at Patram's copies of the set that is its fair test (LOCKED.md). A set that showed us a mistake is not a fair test
of the version that repairs it.
"""
import sys
from collections import Counter
import line_ends, quoted_names, undoc_check3
from evaluate import HERE, Judge, read_raw, stem
from newest import with_both_keys
from review import look_up
from undoc_check import ACCEPT
from wording_score import Wordings, count

LAST = ("nt2043855583c178849c8b1d76ed91c4f6229", "297ntf24a93a6bc7943f2a35facce28e4abc3")                    # the Seventh and the Eleventh Amendment: Patram read them last
VERSIONS = {"version 3": undoc_check3.add_wording, "version 3.1": line_ends.add_wording, "version 3.2": quoted_names.add_wording}
SETS = [("Practice circulars", "practice", lambda name: True, ""), ("Test circulars", "test", lambda name: True, "version 3"),
        ("New circulars, the first 10", "timeline", lambda name: name not in LAST, "version 3.1"), ("New circulars, the last 2", "timeline", lambda name: name in LAST, "version 3.2")]

def scores(folder=HERE / "results"):
    """[(set, its fair test, {version: Counter}, [what is not right, in words])]"""
    judge, key, out = with_both_keys(Judge), with_both_keys(Wordings), []
    for title, file, belongs, fair in SETS:
        paths = folder / f"{file}.jsonl", folder / f"wording-{file}.jsonl"; total, notes = {v: Counter() for v in VERSIONS}, []
        if not all(p.exists() for p in paths): continue
        raw, copies = (read_raw(p.read_text(encoding="utf-8").splitlines()) for p in paths)
        for (name, variant), copied in copies.items():
            if not belongs(stem(name)) or (name, variant) not in raw: continue
            answers = raw[name, variant]; k = judge.key_for(name)
            for version, add in VERSIONS.items():
                r, missing = key(k, add(look_up(judge(name, answers), answers), answers, copied)); total[version] += count(r, missing)
                notes += [f"{version}, {k['rbi_number']} {w['where'][:60]}: " + (f"to a person, {w['reason']}" if w["status"] != ACCEPT else "WRONG, no warning") for c in r["changes"] for w in c["wordings"] if w["key"] is not None and (w["status"] != ACCEPT or not w["ok"])]
        if any(n["total"] for n in total.values()): out.append((title, fair, total, notes))
    return out

if __name__ == "__main__":
    print(f"{'':42s}{'right':>7s}{'wrong, no warning':>20s}{'to a person':>14s}")
    for title, fair, total, notes in scores():
        n = next(iter(total.values())); print(f"\n{title}: {n['total']} new texts\n{'  Patram alone':42s}{n['alone_right']:7d}{n['alone_wrong']:20d}{0:14d}")
        for version, n in total.items(): print(f"{'  Patram + Undoc, ' + version + (' (fair test)' if version == fair else ''):42s}{n['right']:7d}{n['wrong']:20d}{n['review']:14d}")
        if n["missed"]: print(f"  {n['missed']} of them belong to a change that Patram did not find")
        if "show" in sys.argv: print(*("      " + x for x in notes), sep="\n")
