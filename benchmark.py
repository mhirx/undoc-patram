"""Score our 28 test circulars with answers made by someone else: the public benchmark beat-the-giant, by Biplaw Singh.

git clone https://github.com/BiplawSingh/beat-the-giant
python benchmark.py beat-the-giant              with version 1 of the checks, locked before any answer about these 28 was seen
python benchmark.py beat-the-giant version-2    with version 2, written after the first result: not a fair test
python benchmark.py beat-the-giant strict       with version 2 and the strict checks: not a fair test either

This is a part of the benchmark, not all of it. It has 101 test documents. 9 of them are our practice circulars and 62 are among the
459 circulars that helped to build the checks, so those cannot be scored. 2 are in our timeline set, which Patram has not read yet.

The benchmark asks five things about a document. Patram was asked three of them. "What does it change or replace?" counts as two answers,
so there are 4 answers for each circular. An answer is right when the benchmark's own scorer finds nothing wrong and nothing missing in it.
"""
import csv, json, re, sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as Record
MODE = next((a for a in sys.argv[1:] if a in ("version-2", "strict")), "")
if __name__ == "__main__" and not MODE: import undoc_check_v1; sys.modules["undoc_check"] = undoc_check_v1          # as in evaluate_v1.py
from evaluate import HERE, Judge, flat, read_raw
from strict import strict
from undoc_check import REVIEW, blank

QUESTIONS = {"applies_to": "Who must follow it", "amends": "Changes this document", "replaces": "Replaces this document", "start_date": "Starts on"}
MODELS = {"gpt-5.4-mini+guide": "GPT-5.4 mini, with a guide", "ft-r16_llama-3.1-8b-instruct": "Llama 3.1 8B, trained on RBI", "gpt-5.4-mini": "GPT-5.4 mini", "gpt-4o-mini": "GPT-4o mini", "openai_gpt-oss-120b": "gpt-oss-120b"}

# ---------- our answers, written the way the benchmark writes them ----------
def documents(v):
    """'Directions, 2025 (DOR.No.12/2025-26) dated November 28, 2025' -> its title and its year, without the reference number.
    A numbered circular has the year of its date, as in the benchmark's guide."""
    out = []
    for name in [] if blank(v) else filter(str.strip, re.split(r";|\n", v)):
        m = re.search(r"(?i)[\s,(]*\bdated\s+[a-z]+\s+\d{1,2},?\s+(\d{4}).*", name); title = re.sub(r"\s*\([^()]*\d/[^()]*\)\s*$", "", name[:m.start()] if m else name)
        years = re.findall(r"\b(?:19|20)\d\d\b", title); year = years[-1] if years else m.group(1) if m and re.search(r"(?i)circular\s+no", title) else None
        out.append(Record(instrument_title=title.strip(), year=int(year) if year else None, relation=None))
    return out
def readers(v):
    """'All NBFCs / Commercial Banks' -> every kind of bank or company in it, with the benchmark's names."""
    return [n for part in ([] if blank(v) else re.split(r";|\n| / ", v)) if part.strip() for n in entities.scan_entities(part) or [part]]
def start(v):
    day = task.norm_date(v); return Record(mode="not_stated" if blank(v) else "dated" if day else "immediate" if "immediate" in v.lower() else v, date=day)

def right(question, gold, pred, issued):
    """The benchmark's own rules decide. gold, pred: dicts with the four answers."""
    a, b = gold[question], pred[question]
    if question == "start_date": return scorer.commencement_key(Record(commencement=a), issued) == scorer.commencement_key(Record(commencement=b), issued)
    if question == "applies_to": return scorer._applies_keys(Record(applies_to=a)) == scorer._applies_keys(Record(applies_to=b))
    c = scorer.amends_counts(Record(amends=a), Record(amends=b), strict=False); return c.fp == c.fn == 0
def four(r):
    """The four answers in a record of the benchmark: one of its labels, or an answer from a model."""
    changes = [x for x in r.amends if scorer._val(x.relation) == "amends"]
    return dict(applies_to=r.applies_to, amends=changes, replaces=[x for x in r.amends if x not in changes], start_date=r.commencement)
def record(line):
    """None when the model gave nothing usable. The benchmark counts that as wrong."""
    try: return four(task.Extraction.model_validate({k: line[k] for k in ("instrument_type", "applies_to", "amends", "commencement", "legal_authority")}))
    except (KeyError, ValueError): return None

if __name__ == "__main__":
    B = Path(next((a for a in sys.argv[1:] if a != MODE), "beat-the-giant"))
    if not (B / "scorer.py").is_file(): sys.exit(f"The benchmark is not in the folder {B}. Get it first: git clone https://github.com/BiplawSingh/beat-the-giant")
    sys.path.append(str(B)); import entities, scorer, task                              # its own names for banks, its scorer and its rules for titles and dates
    lines = lambda p: [json.loads(l) for l in open(B / p, encoding="utf-8") if l.strip()]
    gold = {flat(r["number"]): record(r) for r in lines("data/labels/test.jsonl")}
    with open(B / "data/index.csv", encoding="utf-8") as f: issued = {flat(r["number"]): r["issue_date"] for r in csv.DictReader(f)}
    judge = Judge(); rows = {"Patram alone": {}, "Patram + Undoc": {}}; seen, silent, asked = [], [], []
    with open(HERE / "results/test.jsonl", encoding="utf-8") as f: groups = read_raw(f)
    for (name, _), raw in groups.items():
        d = judge(name, raw); d = strict(d) if MODE == "strict" else d; key = judge.key_for(name, d["number"]); n = flat(key["rbi_number"]); assert key["set"] == "test" and n in gold; seen.append(n)
        for x in d["fields"]:
            q = x["field"]
            if q not in QUESTIONS: continue
            say = lambda v: {q: readers(v) if q == "applies_to" else start(v) if q == "start_date" else documents(v)}
            rows["Patram alone"][n, q] = "right" if right(q, gold[n], say(x["alone"]), issued[n]) else "wrong"
            ok = right(q, gold[n], say(x["value"]), issued[n]); rows["Patram + Undoc"][n, q] = "review" if x["status"] == REVIEW else "right" if ok else "wrong"
            if x["status"] == REVIEW: asked.append(ok)
            if rows["Patram + Undoc"][n, q] == "wrong": silent.append((key["rbi_number"], QUESTIONS[q], x["value"] or "not stated", gold[n][q]))
    for model, name in MODELS.items():                                                                             # saved answers of other models, for the same 28
        said = {flat(r["number"]): record(r) for r in lines(f"data/bench/{model}.jsonl")}
        rows[name] = {(n, q): "right" if said.get(n) and right(q, gold[n], said[n], issued[n]) else "wrong" for n in seen for q in QUESTIONS}
    print(f"{len(seen)} of the {len(gold)} test documents in beat-the-giant, {len(seen) * len(QUESTIONS)} answers, checks version {2 if MODE else 1}{', strict' if MODE == 'strict' else ''}\n")
    print(f"{'':28s}{'right':>7s}{'wrong, no warning':>19s}{'to a person':>13s}")
    for name, r in rows.items(): c = Counter(r.values()); print(f"{name:28s}{c['right']:7d}{c['wrong']:19d}{c['review']:13d}")
    print(f"\n{'by question':28s}{'Patram alone':>26s}{'Patram + Undoc':>30s}\n{'':28s}{'right   wrong':>26s}{'right   wrong   to a person':>30s}")
    for q, label in QUESTIONS.items():
        a, u = (Counter(v for (_, k), v in rows[name].items() if k == q) for name in ("Patram alone", "Patram + Undoc")); print(f"{label:28s}{a['right']:18d}{a['wrong']:8d}{u['right']:11d}{u['wrong']:8d}{u['review']:14d}")
    print(f"\nOf the {len(asked)} sent to a person, {asked.count(False)} were really wrong.\n\nWrong, and nobody was warned:")
    show = lambda g: "; ".join(g) if g and isinstance(g[0], str) else "; ".join(x.instrument_title + (f", {x.year}" if x.year else "") for x in g)
    for number, q, said, g in silent: print(f"  {number:21s} {q}: {said[:110]!r}\n{'':24s}the benchmark says: {(show(g) if isinstance(g, list) else ' '.join(filter(None, (scorer._val(g.mode), g.date))))[:150] or 'nothing'}")
