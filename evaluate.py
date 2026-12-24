"""Judge and score saved Patram answers. No GPU needed.

python evaluate.py results/practice.jsonl            every circular in the file that has an answer key
"""
import csv, difflib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from undoc_check import *

HERE = Path(__file__).parent
CONDITIONS = {"clean": "Clean PDF", "photo": "Phone photo", "fax": "Old fax", "stamp": "Office stamp"}

def table(name):
    with open(HERE / name, encoding="utf-8-sig") as f: return list(csv.DictReader(f))
def stem(p):                                   # ignores letter case and the "(1)" a browser may add
    return re.sub(r"\s*\(\d+\)$", "", Path(p).stem).lower()

# ---------- is an answer right? ----------
def same_title(a, b):
    """Same document: nearly identical wording, and every number, year and 'Second/Third' identical."""
    tidy = lambda x: re.sub(r"dated\s+[a-z]+\s+\d{1,2},?\s+", "", re.sub(r"\(?\s*(?:as )?(?:updated|amended) (?:as )?on[^)]*\)?", "", text(x).lower()))
    a, b = tidy(a), tidy(b); year = r"\b(?:19|20)\d\d\b"; ya, yb = (set(re.findall(year, x)) for x in (a, b))
    na, nb = (sorted(re.findall(r"\d+", re.sub(year, "", x))) for x in (a, b))
    if na != nb or (ya and yb and ya != yb): return False
    if any(bool(re.search(rf"\b{w}\b", a)) != bool(re.search(rf"\b{w}\b", b)) for w in ORDINALS + ["revised", "repeal"]): return False
    return difflib.SequenceMatcher(None, flat(re.sub(year, "", a)), flat(re.sub(year, "", b)), autojunk=False).ratio() >= 0.92
def same_list(want, got):
    want, got = ([x.strip() for x in re.split(r";|\n", text(s)) if x.strip()] for s in (want, got))
    return len(want) == len(got) and all(any(same_title(w, g) for g in got) for w in want)
def words(s):
    s = full_names(s).lower().replace("co-operative", "cooperative").replace("companies", "company")
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", s)} - {"all", "the", "and", "of", "in", "a"}
def correct(f, key, value):
    """True, False, or None when the answer key has no agreed answer."""
    if f == "start_date":
        kind = key["start_type"]
        if kind == "not_stated": return blank(value)
        if kind == "immediate": return "immediate" in text(value).lower() or one_date(value) == key["issue_date"] or text(value) == key["issue_date"]
        return key["start_date"] in (one_date(value), text(value))
    want = key[f]
    if want == "": return None
    if want == "none": return blank(value)
    if blank(value): return False
    if f in ("rbi_number", "reference_number"): return flat(value) == flat(want)
    if f == "issue_date": return one_date(value) == want
    if f == "applies_to":
        each = [words(w) for w in want.split(";")]; return all(w <= words(value) for w in each) and len(words(value) - set().union(*each)) <= 3
    return same_list(want, value) if f in ("amends", "replaces") else same_title(want, value)

# ---------- one circular ----------
class Judge:
    """Turns Patram's raw answers for one circular into verdicts, and scores them when the circular is in the answer key."""
    def __init__(self):
        self.archive = Archive(HERE / "archive.csv"); keys = table("rbi-circulars-answer-key.csv"); self.changes = defaultdict(list)
        self.by_file = {stem(k["pdf_link"]): k for k in keys}; self.by_number = {flat(k["rbi_number"]): k for k in keys}
        for r in table("rbi-changes-answer-key.csv"): self.changes[r["rbi_number"]].append(r)

    def key_for(self, name, number=""):
        return self.by_file.get(stem(name)) or self.by_number.get(flat(name)) or self.by_number.get(flat(number))

    def __call__(self, name, raw):
        latest = {}                                                      # the newest answer wins if a question was asked twice
        for a in raw: latest[a["prompt"], a["page"]] = read_json(a["answer"])
        answers = {p: [latest[k] for k in sorted(latest) if k[0] == p] for p in ("fields", "header", "start", "start_across", "changes", "changes_across")}
        pages = answers["fields"]; verdict = check(answers, self.archive); key = self.key_for(name, verdict["rbi_number"][1]); fields = []
        for f in FIELDS:
            status, value, reason = verdict[f]; alone = next((text(p[f]) for p in pages if p and not blank(p.get(f))), "")   # Patram alone: the first page that gives an answer
            quote = ""
            if f == "replaces": quote = next((text(p["replaces_line"]) for p in pages if p and not blank(p.get("replaces_line"))), "")
            if f == "start_date":                                        # the sentence that proves it, best one first
                lines = [(start_from(text(p.get(q)), text(p.get("start_date")), one_date(verdict["issue_date"][1])), text(p.get(q))) for p in pages + answers["start"] + answers["start_across"] if p for q in ("start_line", "proof_line")]
                quote = next((l for r, l in sorted((x for x in lines if x[0] and x[0][0] == value), key=lambda x: (not x[0][1], len(x[1])))), "")
            fields.append(dict(field=f, value=value, status=status, reason=reason, quote=quote if status != ABSTAIN else "", alone=alone,
                               alone_ok=correct(f, key, alone) if key else None, ok=correct(f, key, value) if key else None))
        listed, want = change_list(answers["changes"]), None
        found = [dict(status=s, where=w, action=a, reason=r, quote=q, ok=None) for s, w, a, r, q in check_changes(answers["changes"], answers["changes_across"])]
        rows = self.changes.get(key["rbi_number"]) if key else None; tally = None
        if rows or (key and key["amends"] == "none" and key["replaces"] == "none"):
            want = [([places(w) for w in [r["where"]] + r["where_also_ok"].split(";") if w.strip()], r["action"], r["where"]) for r in rows or [] if r["change_no"] != "0"]
            def match(items):
                """Which listed changes are really in the circular? Each real change counts once."""
                left, ok = list(want), []
                for where, act in items:
                    hit = next((w for w in left if action_of(act) == w[1] and any(o <= places(where) and len(places(where) - o) <= 2 for o in w[0])), None)
                    ok.append(hit is not None); left = [w for w in left if w is not hit]
                return ok, left
            alone, missed = match([c[:2] for c in listed]); ok, _ = match([(c["where"], c["action"]) for c in found])
            for c, o in zip(found, ok): c["ok"] = o
            accepted = [c for c in found if c["status"] == ACCEPT]
            tally = dict(total=len(want), alone_right=sum(alone), alone_wrong=len(alone) - sum(alone), right=sum(c["ok"] for c in accepted), wrong=sum(not c["ok"] for c in accepted),
                         review=len(found) - len(accepted), missed=[f"{w[2]} {w[1]}" for w in match([(c["where"], c["action"]) for c in found])[1]])
        return dict(number=verdict["rbi_number"][1], title=verdict["subject"][1], date=one_date(verdict["issue_date"][1]) or "", fields=fields, changes=found, scored=bool(key), group=key["set"] if key else "", change_score=tally)

def evaluation(docs):
    """Totals per page condition and per field: right, wrong (nobody would notice) and sent to a person."""
    out = {}
    for d in docs:
        if not d.get("scored"): continue
        e = out.setdefault(d["variant"], dict(circulars=0, fields={f: Counter() for f in FIELDS}, changes=Counter())); e["circulars"] += 1
        for x in d["fields"]:
            if x["alone_ok"] is None: continue
            c = e["fields"][x["field"]]; c["alone_right" if x["alone_ok"] else "alone_wrong"] += 1
            c["review" if x["status"] == REVIEW else "right" if x["ok"] else "wrong"] += 1
        if d["change_score"]: e["changes"].update({k: v for k, v in d["change_score"].items() if k != "missed"})
    names = ("alone_right", "alone_wrong", "right", "wrong", "review")
    return {v: dict(circulars=e["circulars"], fields={f: {n: c[n] for n in names} for f, c in e["fields"].items()}, total={n: sum(c[n] for c in e["fields"].values()) for n in names},
                    changes={n: e["changes"][n] for n in ("total",) + names}) for v, e in out.items()}

def read_raw(lines):
    """Saved answers grouped by circular and page condition: {(name, condition): [answers]}."""
    out = defaultdict(list)
    for line in lines:
        if line.strip(): a = json.loads(line); out[a.get("file") or a["rbi_number"], a.get("variant", "clean")].append(a)
    return out

if __name__ == "__main__":
    judge = Judge(); docs = []
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f: docs += [dict(judge(n, raw), variant=v) for (n, v), raw in read_raw(f).items()]
    for v, e in evaluation(docs).items():
        t, c = e["total"], e["changes"]; n = t["alone_right"] + t["alone_wrong"]; done = t["right"] + t["wrong"]
        print(f"\n{CONDITIONS.get(v, v)}: {e['circulars']} circulars, {n} answers\n{'':20s}{'Patram alone':>15s}{'With Undoc':>32s}\n{'':20s}{'right  wrong':>15s}{'right  wrong  to a person':>32s}")
        for f, x in e["fields"].items(): print(f"{f:20s}{x['alone_right']:8d}{x['alone_wrong']:7d}{x['right']:14d}{x['wrong']:7d}{x['review']:11d}")
        print(f"{'TOTAL':20s}{t['alone_right']:8d}{t['alone_wrong']:7d}{t['right']:14d}{t['wrong']:7d}{t['review']:11d}\n{'rule changes':20s}{c['alone_right']:8d}{c['alone_wrong']:7d}{c['right']:14d}{c['wrong']:7d}{c['review']:11d}   ({c['total']} in the key)")
        print(f"answered without a person: {100 * done / max(n, 1):.1f}%, of which right: {100 * t['right'] / max(done, 1):.1f}%")
    for d in docs:
        for x in d["fields"]:
            if x["alone_ok"] is False or x["ok"] is False or x["status"] == REVIEW: print(f"  {d['number']:21s} {d['variant']:6s} {x['field']:17s} Patram {'right' if x['alone_ok'] else 'WRONG' if x['alone_ok'] is False else '-'}: {x['alone'][:55]!r} | Undoc {x['status']}: {x['value'][:40]!r} {x['reason']}")
