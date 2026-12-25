"""Quick tests, no GPU needed. Run: python tests/test_checks.py   (or: pytest tests/test_checks.py)"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from collections import defaultdict
from evaluate import Judge, evaluation, read_raw, table
from timeline import timelines
from timeline_score import DAYS, alone, perfect, score
from undoc_check import ABSTAIN, ACCEPT, REVIEW, Archive, check, check_changes, read_json, start_from

def test_practice_scores():
    """The saved practice answers must always give the same scores."""
    judge = Judge()
    with open(ROOT / "results/practice.jsonl", encoding="utf-8") as f: docs = [dict(judge(n, raw), variant=v) for (n, v), raw in read_raw(f).items()]
    e = evaluation(docs)["clean"]
    assert e["total"] == dict(alone_right=63, alone_wrong=8, right=68, wrong=0, review=3), e["total"]
    assert (e["changes"]["right"], e["changes"]["wrong"], e["changes"]["review"]) == (14, 0, 3), e["changes"]

def test_first_result():
    """Version 1 of the checks must always give the first result on the 28 test circulars again."""
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "evaluate_v1.py"), str(ROOT / "results/test.jsonl")], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert re.search(r"TOTAL +186 +33 +191 +5 +23\b", out) and re.search(r"rule changes +16 +7 +17 +4 +4 +\(21 in the key\)", out), out[:900]

def test_stress_test():
    """The same for the bad copies: phone photo, old fax and office stamp."""
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "evaluate_v1.py"), str(ROOT / "results/stress.jsonl")], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    got = {n: [tuple(map(int, re.search(rf"\n{n}: 28 circulars, 219 answers.*?\n{row} +(\d+) +(\d+) +(\d+) +(\d+) +(\d+)", out, re.S).groups())) for row in ("TOTAL", "rule changes")] for n in ("Phone photo", "Old fax", "Office stamp")}
    assert got == {"Phone photo": [(181, 38, 187, 7, 25), (15, 8, 14, 5, 5)], "Old fax": [(182, 37, 188, 8, 23), (18, 5, 18, 2, 2)], "Office stamp": [(182, 37, 187, 6, 26), (15, 8, 16, 5, 3)]}, got

def test_patram_alone():
    """Patram alone is the first page that gives an answer. The other ways to pick one answer from several pages are worse for Patram."""
    from baselines import wrong_answers
    with open(ROOT / "results/test.jsonl", encoding="utf-8") as f: ways = wrong_answers(read_raw(f))["clean"]
    assert {w: sum(by.values()) for w, by in ways.items()} == {"first page": 33, "most common": 41, "last page": 65}, ways

def test_locked_files():
    """The files in LOCKED.md must be exactly as they were when they were locked."""
    import hashlib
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

def test_places():
    """Which place does an ordering sentence change? The sentences are from the 459 other circulars, never from the 28 test circulars."""
    def one(where, action, line, readings=1):
        page = {"changes": [dict(where=where, action=action, order_line=line)]}; r = check_changes([page], [page] * (readings - 1))[0]; return r[1] if r[0] == ACCEPT else None
    right = [("12(9)", "inserted", "A new paragraph 12(10) shall be inserted after paragraph 12(9) of the said Directions as follows", "Paragraph 12(10)"),
             ("21(9)", "inserted", "a new sub-paragraph (9A) shall be inserted after sub-paragraph 21(9), as given below:", "Paragraph 21(9A)"),
             ("62", "inserted", "In paragraph 62, the following is being inserted after sub-paragraph (9):", "After paragraph 62(9)"),
             ("60A", "inserted", "After paragraph 60 of the Master Direction, the following shall be inserted:", "60A"),
             ("16", "inserted", "new paragraphs 16 A through 16Q shall be inserted after paragraph 16, as given below", "Paragraphs 16A to 16Q"),
             ("Chapter VIII", "inserted", "(2) After Chapter VIII of the Directions, a new Chapter shall be added as under:", "After Chapter VIII"),
             ("Section B.2", "deleted", "(iii) Section B.2 and paragraphs 16, 17, 18 and 19 shall be deleted.", "Paragraphs 16, 17, 18, 19"),
             ("Chapter II", "replaced", "(2) The paragraphs 86 to 92 shall be substituted with", "Paragraphs 86 to 92"),
             ("7", "deleted", "(ii) Sub-paras (1) and (2) under paragraph 7 of the Master Direction shall be omitted.", "Paragraphs 7(1), 7(2)"),
             ("2", "deleted", "Sub-clause (g) of clause (i) of paragraph 2 shall be omitted.", "Paragraph 2(i)(g)"),
             ("Chapter II", "replaced", "(ii) For paragraphs 11 to 13 of the Master Direction, the following shall be substituted and new paragraphs 13A and 13B shall be added, namely:-", "Paragraphs 11 to 13"),
             ("Chapter II", "inserted", "(ii) For paragraphs 11 to 13 of the Master Direction, the following shall be substituted and new paragraphs 13A and 13B shall be added, namely:-", "Paragraphs 13A, 13B"),
             ("10(5)(iii)", "replaced", "(11) The table specified under paragraph 10(5)(iii), shall be modified as below:", "10(5)(iii)")]
    for where, action, line, want in right: assert one(where, action, line) == want, (line, one(where, action, line))
    wrong = [("9", "inserted", "In paragraph 62, the following is being inserted after sub-paragraph (9):"),                       # the paragraph is 62
             ("14", "inserted", "c) after sub-para (14), the following sub-para shall be inserted, namely: -"),                   # of which paragraph?
             ("3(2)", "inserted", "3(2) The following new paragraphs shall be inserted, namely:"),                               # the number of the order itself
             ("197", "deleted", "(i) All Sections and Paragraphs – except Section M and Section O, and Paragraphs 197, 198 and 200 - shall be deleted."),
             ("Chapter IV", "deleted", "Part B of the Chapter IV – Special Cases of Restructuring shall be deleted."),            # only a part of the chapter
             ("28", "deleted", "(v) In paragraph 28, the words ‘final’ and 'within 20 days' shall be deleted."),                 # only a few words
             ("11", "deleted", "3(1) Paragraph 15 of Chapter II shall be deleted and reinserted after paragraph 11 as under:"),
             ("9", "replaced", "(5) The Paragraph 6(2)(i) under Accounting Standard 9 – Revenue Recognition, shall be modified as below:")]
    for where, action, line in wrong: assert one(where, action, line, readings=2) is None, (line, one(where, action, line, readings=2))     # not even when two readings agree
    assert one("5", "inserted", "paragraph" + " " * 100000 + "5 shall be inserted") is None                                           # Patram can repeat itself without end

def test_document_and_reader():
    archive = Archive(ROOT / "archive.csv"); ask = lambda field, **page: check({"fields": [page]}, archive)[field][0]; bank = "Reserve Bank of India (Urban Co-operative Banks – Branch Authorisation) "
    assert ask("amends", subject=bank + "Amendment Directions, 2025", amends=bank + "Directions, 2025") == ACCEPT
    assert ask("amends", subject=bank + "Repeal Directions, 2025", amends=bank + "Directions, 2025") == ABSTAIN                      # it repeals that document
    assert ask("amends", subject="Compliance with Know Your Customer (KYC) norms", amends="Master Direction – Know Your Customer (KYC) Direction, 2016") == REVIEW     # it only mentions that document
    assert ask("applies_to", subject=bank + "Directions, 2025", applies_to="All Primary (Urban) Co-operative Banks") == ACCEPT
    assert ask("applies_to", subject=bank + "Directions, 2025", applies_to="Small Finance Banks") == REVIEW
    dealers = dict(reference_number="A.P. (DIR Series) Circular No. 12", subject="Export and Import of Indian Currency")
    assert ask("applies_to", applies_to="All Authorised Persons", **dealers) == ACCEPT and ask("applies_to", applies_to="Authorised Persons", **dealers) == REVIEW

def test_untidy_answers():
    assert read_json("```json\nnull\n```") == {} and read_json("I cannot read this page.") is None
    a = read_json('{"changes": [{"where": "21", "action": "inserted", "order_line": "In paragraph 21, the words "5. Fresh deposits" shall be inserted", "new_text": ""}]}')
    assert a["changes"][0]["order_line"] == 'In paragraph 21, the words "5. Fresh deposits" shall be inserted'
    assert read_json('{"changes": [{"where": "13B", "action": "inserted", "order_line": "Paragraph 13B shall be ins').get("cut")

def test_timeline():
    keys = table("rbi-circulars-answer-key.csv")
    ten, sixth = [perfect(r) for r in keys if r["set"] == "timeline"], [perfect(r) for r in keys if r["rbi_number"] == "RBI/2026-27/90"]
    t = timelines(ten, "2026-12-24")[0]; assert not t["trusted"] and "Sixth Amendment of 2026 is missing" in t["problems"][0]
    t = timelines(ten + sixth, "2026-12-24")[0]; assert t["trusted"] and (t["counts"]["in_force"], t["counts"]["later"], t["counts"]["replaced"]) == (7, 3, 1), t["counts"]
    t = timelines(ten + sixth, "2026-03-01")[0]; assert (t["counts"]["in_force"], t["counts"]["later"]) == (1, 1)

def test_timeline_score():
    """Every day is right with the answer key itself. A missing circular asks a person, and a wrong start date is a wrong day."""
    truth = [perfect(r) for r in table("rbi-circulars-answer-key.csv") if r["set"] == "timeline" or r["rbi_number"] == "RBI/2026-27/90"]
    assert score(truth, truth)[0] == {"right": len(DAYS)} and len(DAYS) == 448
    days, off = score([d for d in truth if d["number"] != "RBI/2026-27/90"], truth); assert days["wrong"] == 0 and {k[:2] for k in off} == {("RBI/2026-27/90", "missing")}, days      # the numbers show that the Sixth is missing
    tenth = next(d for d in truth if d["number"] == "RBI/2026-27/155"); first = dict(issue_date="June 24, 2026", start_date="immediate")            # it starts on 1 April 2027
    guess = alone(dict(tenth, fields=[dict(x, alone=first.get(x["field"], x["value"])) for x in tenth["fields"]])); days, off = score([guess if d is tenth else d for d in truth], truth)
    assert days == {"right": len(DAYS) - 281, "wrong": 281} and set(off) == {("RBI/2026-27/155", "in_force", "later")}, (days, set(off))

def test_exact_words():
    """Version 3: two copies must be the same, whole, and nothing more than the new wording. The sentences are made up."""
    from undoc_check3 import ACCEPT, REVIEW, check_wording
    text = "49. A bank shall apply a risk weight of 125 per cent, if the exposure is above ₹200 crore.\n(1) The limit is 0.50 per cent.\n(2) It applies from April 1, 2027."
    order = dict(where="Paragraph 49", action="replaced", quote="Paragraph 49 shall be substituted by the following:", begins=["49. A bank shall apply a risk weight"], proven=True, pages=[1])
    copy = lambda w, then="4. These Directions", **more: dict(dict(wording=w, then=then, pages=[1], broken=False, last=False), **more)
    verdict = lambda a, b=None, **more: check_wording(dict(order, **more), [copy(a) if isinstance(a, str) else a, copy(a if b is None else b) if isinstance(a, str) else b])
    assert verdict(text) == (ACCEPT, text, "") and verdict(text, text.replace("₹200 crore.", "₹ 200 crore .").replace("\n", " "))[0] == ACCEPT                        # spaces and line ends do not matter
    for a, b, why in ((text, text.replace("125", "126"), "do not agree: “of 125 per” or “of 126 per”"), (text, text.replace("0.50", "050"), "do not agree"), (text, text.replace("₹", ""), "do not agree"), (text, text.replace(" not", "").replace("above", "below"), "do not agree"),
                      (text.replace("(1) The limit is 0.50 per cent.\n", "(1) A\n(2) B\n") + "\n(4) D", None, "after item 2 comes item 4"), (text + "\n(2) Paragraph 50 shall be deleted.", None, "more than the new wording"),
                      (text + "\n4. These Directions shall come into force with immediate effect.", None, "more than the new wording"), ("Another beginning of the wording, 49.", None, "begins with other words"), ("", None, "found no new wording"), (text, "", "only one of the two")):
        status, _, reason = verdict(a, b); assert status == REVIEW and why in reason, (why, reason)
    assert "no clear end" in verdict(copy(text, None), copy(text))[2] and "goes on for more" in verdict(copy(text, "end of page"), copy(text, "end of page"))[2] and verdict(copy(text, "end of page", last=True), copy(text, "end of page", last=True))[0] == ACCEPT
    from wording import page_ends
    assert all(map(page_ends, ("", "2", "- 3 -", "end of page", "End of the page."))) and not any(map(page_ends, (None, "4.", "4. These Directions", "Yours faithfully")))
    assert "could not be read" in verdict(copy(text), copy(text, broken=True))[2] and "does not name this place" in verdict(text, proven=False)[2]
    assert "every paragraph" in verdict("44. One.\n45. Two.\n47. Four.".replace("47", "46"), where="paragraphs 44-47", begins=[])[2]
    swap = dict(quote="In paragraph 134, the words “Table DF 4” shall be substituted with “Table CRD”.", begins=[]); assert verdict("Table CRD", **swap)[0] == ACCEPT and "the old words" in verdict("Table DF 4", **swap)[2]

def test_wording_score():
    """Every letter and number counts. Only a list mark that RBI's website drops is forgiven."""
    from wording_score import right
    key = "Explanation –\nUnrated claims above ₹200 crore\nClaims rated earlier"
    assert all(right(key, g) for g in (key, "Explanation - (a) Unrated claims above ₹200 crore (b)Claims rated earlier")) and not any(right(key, g) for g in (key.replace("200", "20"), key.replace("rated earlier", "earlier"), key.replace("claims above", "(a) claims above"), key + " more"))
    assert not right("(i) A bank shall", "A bank shall")

def test_words_of_a_day():
    """A circular that changes two parts of one paragraph: both count. An older wording of the same part is shown with its differences."""
    from timeline import paragraphs
    w = lambda order, text: dict(where="paragraph 85(2)", order=order, old="", status="accept", text=text, alone=text, reason="", page=1); c = lambda *words, where="paragraph 85(2)": dict(where=where, action="replaced", status="accept", wordings=list(words))
    e = lambda n, start, *changes: dict(id=str(n), number=str(n), name=f"Amendment {n}", issued=start, start=start, status="in_force", changes=list(changes))
    a, b = e(1, "2026-01-01", c(w("Table 16 in paragraph 85(2) shall be substituted", "Table 16: 5.00 and 7.00"), w("Note (b) in paragraph 85(2) shall be substituted", "a floor of 0.50"))), e(2, "2026-05-01", c(w("Note (b) in paragraph 85(2) shall be substituted", "a floor of 0.75")))
    row, = paragraphs([a, b]); assert [v["number"] for v in row["all_now"]] == ["1", "2"] and row["now"]["wordings"][0]["changed"] == [["same", "a floor of"], ["old", "0.50"], ["new", "0.75"]] and row["now"]["wordings"][0]["before"] == "Amendment 1"
    whole = e(3, "2026-06-01", c(w("Paragraph 85(2) shall be substituted", "All of it"))); row, = paragraphs([a, b, whole]); assert [v["number"] for v in row["all_now"]] == ["3"]

def test_review():
    """A person settles what Undoc sent to review. Undoc's own score stays the same, the person's answers are counted apart, and the timeline uses them."""
    from review import merge, settled, shown, tally, tidy
    judge = Judge()
    with open(ROOT / "results/practice.jsonl", encoding="utf-8") as f: docs = [judge(n, raw) for (n, v), raw in read_raw(f).items()]
    def settle(d, answer):
        key = judge.key_for("", d["number"]); said = [dict(item=x.get("field", "change"), shown=shown(x), answer=answer(x, key)) for x in d["fields"] + d["changes"] if x["status"] == REVIEW]
        return dict(merge(d, said, key, judge.changes.get(key["rbi_number"], [])), variant="clean")
    right = lambda x, key: dict(where=x["where"], action=x["action"]) if "field" not in x else "" if key[x["field"]] in ("", "none") else key[x["field"]]
    wrong = lambda x, key: None if "field" not in x else "Master Direction on Something Else, 1999"          # takes out right changes, names another document
    done = [settle(d, right) for d in docs]
    assert evaluation(done)["clean"]["total"] == dict(alone_right=63, alone_wrong=8, right=68, wrong=0, review=3)            # Undoc's own score does not change
    for answer, want in ((right, dict(right=3, wrong=0, open=0)), (wrong, dict(right=0, wrong=3, open=0)), (lambda x, key: 0, None)):
        t = tally([settle(d, answer) for d in docs] if want else [dict(merge(d, []), variant="clean") for d in docs])["clean"]
        assert (t["total"], t["changes"]) == ((want, want) if want else (dict(right=0, wrong=0, open=3), dict(right=0, wrong=0, open=3))), t
    d = next(d for d in done if any("person" in c for c in d["changes"]))
    assert len(settled(d)["changes"]) == len(d["changes"]) and all(c["status"] == ACCEPT for c in settled(d)["changes"])
    assert all("person" not in x for x in merge(docs[0], [dict(item="rbi_number", shown="something else", answer="x")])["fields"])      # an answer about what Undoc no longer shows is not used
    assert tidy("issue_date", "2026-03-10") == "10 March 2026" and tidy("start_date", "Immediately") == "immediate" and tidy("amends", " not stated ") == "" and tidy("change", None) is None
    for name, bad in (("start_date", "1 April 2027"), ("change", dict(where="", action="inserted")), ("change", dict(where="12", action="moved")), ("subject", 5)):
        try: tidy(name, bad); assert False, (name, bad)
        except ValueError: pass
    keys = table("rbi-circulars-answer-key.csv"); circulars = [perfect(r) for r in keys if r["set"] == "timeline" or r["rbi_number"] == "RBI/2026-27/90"]
    live = {c["number"] for c in timelines(circulars, "2026-12-24")[0]["circulars"] if c["status"] in ("in_force", "later")}
    e = next(e for e in circulars if e["number"] in live and re.fullmatch(r"\d{4}-\d\d-\d\d", e["fields"][-1]["value"])); x = e["fields"][-1]; x.update(status=REVIEW, quote="")
    assert timelines(circulars, "2026-12-24")[0]["counts"]["check"] == 1                                                     # a start date in review: a person must look
    ok = settled(merge(e, [dict(item="start_date", shown=shown(x), answer=x["value"])])); t = timelines([ok if c is e else c for c in circulars], "2026-12-24")[0]
    assert t["trusted"] and t["counts"]["check"] == 0 and any(c["person"] for c in t["circulars"]), t["problems"]

def test_benchmark_titles():
    """Our titles, written the way the public benchmark writes them: without the date and the reference number."""
    from benchmark import documents
    one = lambda v: [(x.instrument_title, x.year) for x in documents(v)]
    assert one("Urban Banks Directions, 2025 (DoR.LIC.REC.No.190/07-01-000/2025-26)") == [("Urban Banks Directions, 2025", 2025)]
    assert one("A.P. (DIR Series) Circular No. 01 dated April 03, 2025") == [("A.P. (DIR Series) Circular No. 01", 2025)]
    assert one("Master Direction - Overseas Investment dated July 24, 2024; Cards Directions, 2025 dated November 28, 2025") == [("Master Direction - Overseas Investment", None), ("Cards Directions, 2025", 2025)]
    assert one("not stated") == []

if __name__ == "__main__":
    for name, test in [(n, f) for n, f in globals().items() if n.startswith("test_")]: test(); print("ok ", name)
