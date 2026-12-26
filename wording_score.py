"""Is the exact new wording right? Every word is compared with the text on RBI's website.

python wording_score.py results/practice.jsonl results/wording-practice.jsonl
python wording_score.py results/test.jsonl results/wording-test.jsonl

A wording is right when every letter and every number is the same as in rbi-wording-answer-key.csv, in the same order. Spaces, commas and quotation marks
do not count. RBI's website drops some list marks, such as "(a)" at the start of a line, so a mark that only Patram has there does not count either.

"Patram alone" is what Patram answers when it is asked for the new text itself, on the page with the order. "Patram + Undoc" is version 3: Patram copies the whole
pages twice, and the rules cut out the new text (undoc_check3.py).
"""
import difflib, json, re, sys
from collections import Counter, defaultdict
from evaluate import Judge, read_raw, table
from review import look_up
from undoc_check import ACCEPT, action_of, flat, places
from undoc_check3 import add_wording, same, tokens
from wording import orders_of

MARK = re.compile(r"\W{0,2}\(?(?:[a-z]|[ivx]{1,5}|\d{1,2})[.)]\W{0,2}", re.I)
def right(key, got):
    """The same words and numbers in the same order?"""
    if same(key, got): return True
    lines = [tokens(l) for l in key.split("\n")]; a, begins = [w for l in lines for w in l], {sum(map(len, lines[:n])) for n in range(len(lines))}        # where the lines of the key begin
    b = tokens(re.sub(r"(^|\s)(\W?\([a-z0-9]{1,4}\))(?=\w)", r"\1\2 ", got)); m = difflib.SequenceMatcher(None, [flat(w) or w for w in a], [flat(w) or w for w in b], autojunk=False)
    return same(key, " ".join(w for kind, i, _, j, l in m.get_opcodes() for w in b[j:l] if not (kind == "insert" and i in begins and MARK.fullmatch(w))))

class Wordings:
    """The correct wordings, and which of them belongs to which order."""
    def __init__(self):
        self.rows = defaultdict(list); words = {(r["rbi_number"], r["change_no"]): r["wording"] for r in table("rbi-wording-answer-key.csv")}
        for r in table("rbi-changes-answer-key.csv"):
            if (r["rbi_number"], r["change_no"]) in words: self.rows[r["rbi_number"]].append(dict(r, wording=words[r["rbi_number"], r["change_no"]]))
    def __call__(self, key, result):
        """Adds "key" and "ok" to every wording of a circular in the key. Returns the result and the places whose wording was not found."""
        left = list(self.rows[key["rbi_number"]]); all_ = [(c, w) for c in result["changes"] for w in c.get("wordings", [])]
        fits = lambda c, w, r: action_of(c["action"]) == r["action"] and any(o <= places(x) | places(w["order"]) for x in (c["where"], w["where"]) for o in [places(p) for p in [r["where"]] + r["where_also_ok"].split(";") if p.strip()])
        close = lambda w, r: difflib.SequenceMatcher(None, flat(r["proof"]), flat(w["where"] + " " + w["order"]), autojunk=False).ratio()
        pairs = sorted(((close(w, r), n, r) for n, (c, w) in enumerate(all_) for r in left if fits(c, w, r)), key=lambda x: -x[0]); used = set()
        for w in (w for _, w in all_): w["key"], w["ok"], w["alone_ok"] = None, None, None
        for _, n, r in pairs:
            w = all_[n][1]
            if w["key"] is None and r["change_no"] not in used: used.add(r["change_no"]); w["key"], w["ok"], w["alone_ok"] = r["wording"], right(r["wording"], w["text"]), right(r["wording"], w["alone"])
        return result, [r for r in left if r["change_no"] not in used]

def count(result, missing):
    """right, wrong (nobody is warned) and to a person, for Patram's own answer and for version 3. A wording counts as accepted only when its change is accepted too."""
    n = Counter(missed=len(missing), total=len(missing))
    for c in result["changes"]:
        for w in c.get("wordings", []):
            if w["key"] is None: continue                              # this place has no correct wording in the key
            n["total"] += 1; n["alone_right" if w["alone_ok"] else "alone_wrong"] += 1
            n["review" if w["status"] != ACCEPT or c["status"] != ACCEPT and "person" not in c else "right" if w["ok"] else "wrong"] += 1
    return n

if __name__ == "__main__":
    judge, key, raw, words = Judge(), Wordings(), defaultdict(list), defaultdict(list)
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f: lines = f.read().splitlines()
        for (name, variant), a in read_raw(lines).items():
            if variant == "clean": (words if "reading" in a[0] else raw)[judge.key_for(name)["rbi_number"] if judge.key_for(name) else name] += a
    total, shown, done = Counter(), [], 0
    for name, a in raw.items():
        k = judge.key_for(name)
        if not k or not key.rows[k["rbi_number"]]: continue
        r = look_up(judge(name, a), a)
        if name not in words and orders_of(a, r["changes"]): continue                  # Patram has not copied them yet
        r, missing = key(k, add_wording(r, a, words.get(name, []))); total += count(r, missing); done += 1; shown += [f"  {k['rbi_number']:21s} {m['where']}: Patram did not find this change" for m in missing]
        for c in r["changes"]:
            for w in c["wordings"]:
                if w["key"] is None: continue
                accepted = w["status"] == ACCEPT and c["status"] == ACCEPT; shown.append(f"  {k['rbi_number']:21s} {w['where'][:38]:38s} {len(w['key'].split()):5d} words | Patram {'right' if w['alone_ok'] else 'WRONG'} | Undoc {'accept' if accepted else 'review'}{'' if w['ok'] else ' (text is not right)'} {w['reason'] or ('' if accepted else 'the change itself needs a person first')}")
    print(f"Exact new wording: {total['total']} places in {done} circulars\n\n{'':18s}{'right':>7s}{'wrong, no warning':>20s}{'to a person':>14s}{'not found':>12s}")
    print(f"{'Patram alone':18s}{total['alone_right']:7d}{total['alone_wrong']:20d}{'':14s}{total['missed']:12d}\n{'Patram + Undoc':18s}{total['right']:7d}{total['wrong']:20d}{total['review']:14d}{total['missed']:12d}\n"); print(*shown, sep="\n")
