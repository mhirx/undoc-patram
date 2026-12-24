"""Quick tests, no GPU needed. Run: python tests/test_checks.py   (or: pytest tests/test_checks.py)"""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from collections import defaultdict
from evaluate import Judge, evaluation, read_raw, table
from timeline import timelines
from undoc_check import ACCEPT, REVIEW, check_changes, read_json, start_from

def test_practice_scores():
    """The saved practice answers must always give the same scores."""
    judge = Judge()
    with open(ROOT / "results/practice.jsonl", encoding="utf-8") as f: docs = [dict(judge(n, raw), variant=v) for (n, v), raw in read_raw(f).items()]
    e = evaluation(docs)["clean"]
    assert e["total"] == dict(alone_right=63, alone_wrong=8, right=68, wrong=0, review=3), e["total"]
    assert (e["changes"]["right"], e["changes"]["wrong"], e["changes"]["review"]) == (14, 0, 3), e["changes"]

def test_locked_files():
    """The files in LOCKED.md must not change before the 28 test circulars are scored."""
    import hashlib, re
    for name, want in re.findall(r"\| (\S+\.(?:py|csv)) \| ([0-9a-f]{64}) \|", (ROOT / "LOCKED.md").read_text(encoding="utf-8")):
        assert hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == want or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == want, name + " was changed"

def test_start_dates():
    yes = [("These Directions shall come into force with effect from October 1, 2026.", "immediate", "2026-10-01"), ("The provisions shall come into force with immediate effect.", "immediate", "immediate"),
           ("The above amendment shall come into force from the date a bank decides to implement it or from April 1, 2026, whichever is earlier.", "April 1, 2026", "2026-04-01")]
    for line, value, want in yes: assert start_from(line, value) == (want, True), line
    no = ["The balance sheet as of 31st March of the immediately preceding financial year.", "", "not stated"]
    for line in no: assert start_from(line, "immediate") is None, line
    unsure = ["Section A of the Directions shall come into force with immediate effect.", "The directions at para 3 above shall be effective six months from the date of this circular.", "1 Inserted with effect from June 16, 2026 vide the Ninth Amendment Directions, 2026"]
    for line in unsure: assert not (start_from(line, "immediate") or (0, False))[1], line

def test_rule_changes():
    one = lambda **c: check_changes([{"changes": [c]}])[0][0]
    assert one(where="13B", action="inserted", order_line="Paragraph 13B shall be inserted as below:") == ACCEPT
    assert one(where="14B", action="inserted", order_line="Paragraph 13B shall be inserted as below:") == REVIEW      # wrong place
    assert one(where="13B", action="deleted", order_line="Paragraph 13B shall be inserted as below:") == REVIEW       # wrong action
    assert one(where="140N", action="deleted", order_line="not stated") == REVIEW                                      # no proof

def test_untidy_answers():
    assert read_json("```json\nnull\n```") == {} and read_json("I cannot read this page.") is None
    a = read_json('{"changes": [{"where": "21", "action": "inserted", "order_line": "In paragraph 21, the words "5. Fresh deposits" shall be inserted", "new_text": ""}]}')
    assert a["changes"][0]["order_line"] == 'In paragraph 21, the words "5. Fresh deposits" shall be inserted'
    assert read_json('{"changes": [{"where": "13B", "action": "inserted", "order_line": "Paragraph 13B shall be ins').get("cut")

def test_timeline():
    keys = table("rbi-circulars-answer-key.csv"); changes = defaultdict(list)
    for r in table("rbi-changes-answer-key.csv"): changes[r["rbi_number"]].append(r)
    def perfect(r):
        f = lambda n, v, q="": dict(field=n, value="" if v == "none" else v, status=ACCEPT if v not in ("", "none") else "abstain", reason="", quote=q)
        start = {"dated": r["start_date"], "immediate": "immediate", "not_stated": ""}[r["start_type"]]
        return dict(number=r["rbi_number"], title=r["subject"], date=r["issue_date"], fields=[f("rbi_number", r["rbi_number"]), f("issue_date", r["issue_date"]), f("subject", r["subject"]), f("amends", r["amends"]), f("replaces", r["replaces"]), f("start_date", start, r["proof_line"])],
                    changes=[dict(where=c["where"], action=c["action"], status=ACCEPT) for c in changes[r["rbi_number"]]])
    ten, sixth = [perfect(r) for r in keys if r["set"] == "timeline"], [perfect(r) for r in keys if r["rbi_number"] == "RBI/2026-27/90"]
    t = timelines(ten, "2026-12-24")[0]; assert not t["trusted"] and "Sixth Amendment of 2026 is missing" in t["problems"][0]
    t = timelines(ten + sixth, "2026-12-24")[0]; assert t["trusted"] and (t["counts"]["in_force"], t["counts"]["later"], t["counts"]["replaced"]) == (7, 3, 1), t["counts"]
    t = timelines(ten + sixth, "2026-03-01")[0]; assert (t["counts"]["in_force"], t["counts"]["later"]) == (1, 1)

if __name__ == "__main__":
    for name, test in [(n, f) for n, f in globals().items() if n.startswith("test_")]: test(); print("ok ", name)
