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

TEXT = "49. A bank shall apply a risk weight of 125 per cent, if the exposure is above ₹200 crore.\n(1) The limit is 0.50 per cent.\n(2) It applies from April 1, 2027."
def copied(words, line="(ii) Paragraph 49 shall be substituted by the following:", then="(iii) Paragraph 50 shall be deleted.\n4. These Directions shall come into force with immediate effect.\nYours faithfully,\n(A. Name)\nChief General Manager"):
    """A made-up page of a circular, as Patram copies it."""
    return f"RESERVE BANK OF INDIA\nwww.rbi.org.in\nRBI/2026-27/999\n3. The following modifications are made:\n(i) Paragraph 12 shall be deleted.\n{line}\n{words}\n{then}\n\n2"

def test_exact_words():
    """Version 3: the new text runs from the order to the next order, and both copies must be the same. The sentences are made up."""
    from undoc_check3 import ACCEPT, REVIEW, check_wording, joined, lines_of
    order = dict(where="Paragraph 49", action="replaced", quote="Paragraph 49 shall be substituted by the following:", begins=["49. A bank shall apply a risk weight"], proven=True, pages=[1]); pages = lambda *copies: joined({n: lines_of(c) for n, c in enumerate(copies, 1)})
    verdict = lambda a, b=None, whole=True, **more: check_wording(dict(order, **more), [pages(*([a] if isinstance(a, str) else a)), pages(*([b or a] if isinstance(b or a, str) else b or a))], whole)[:3]; page = copied(TEXT)
    assert verdict(page) == (ACCEPT, TEXT, "") and verdict(page, page.replace("₹200 crore.", "**₹ 200 crore** .").replace("0.50 per cent.\n", "0.50 per cent.<br>\n\n"))[0] == ACCEPT                 # spaces, line ends and bold print do not matter
    assert verdict(copied(TEXT, then="4. These Directions shall come into force with immediate effect."))[1] == TEXT == verdict(copied(TEXT, then="Annex I"))[1] == verdict(copied(TEXT, then="Consequential amendments have been made in the other Directions."))[1] == verdict(copied(TEXT, then="(A. Name)\nChief General Manager"))[1]
    for a, b, why in ((page, page.replace("125", "126"), "do not agree: “of 125 per” or “of 126 per”"), (page, page.replace("0.50", "050"), "do not agree"), (page, page.replace("₹", ""), "do not agree"), (page, page.replace("above", "below"), "do not agree"), (page, page.replace("(2) It applies from April 1, 2027.\n", ""), "do not agree"),
                      (copied("49. A bank shall lend.\n(1) A\n(2) B\n(4) D"), None, "after item 2 comes item 4"), (page.replace("49. A bank", "49. Another bank"), None, "begins with other words"), (copied(""), None, "no new text follows"), (page, page.replace("Paragraph 49 shall", "Paragraph 48 shall"), "only one of the two copies"),
                      (page.replace("Paragraph 49 shall", "Paragraph 48 shall"), None, "the order was not found"), (page, copied("").replace("(", "").split("RBI/")[0].replace("R", "").replace("w", "") and "2", "could not be copied"),
                      (page.replace("(ii)", "(i)").replace("(2) It applies", "(ii) Box 7 shall stand deleted.\n(2) It applies"), None, "looks like the next order"), (copied(TEXT, then="4. These Directions shall come into force with immediate effect.\n(3) One\n(4) Two\n(5) Three\n(6) Four"), None, "after the start date")):
        status, _, reason = verdict(a, b); assert status == REVIEW and why in reason, (why, reason)
    first, rest = page.split("(2) It"); two = (first, "(2) It" + rest); assert verdict(two)[:2] == (ACCEPT, TEXT) and verdict((first,), whole=False)[2] == "the end of the new text was not found"                                             # over the end of a page
    assert verdict((first.split("(1)")[0], "(1) The limit" + first.split("(1) The limit")[1] + "(2) It" + rest))[1] == TEXT and "the end" in check_wording(order, [joined({1: lines_of(first), 3: lines_of("(2) It" + rest)})] * 2)[2]                  # page 2 was not copied
    it = "The said paragraph shall be substituted by the following:"; assert "does not name this place" in verdict(copied(TEXT, f"(ii) {it}"), proven=False, quote=it)[2] and verdict(copied(TEXT, f"(ii) {it}"), quote=it)[0] == ACCEPT
    group = copied("44. One.\n45. Two.\n46. Four.", "(ii) Paragraphs 44-47 shall be inserted as under:"); assert "not every paragraph" in verdict(group, where="paragraphs 44-47", action="inserted", quote="Paragraphs 44-47 shall be inserted as under:", begins=[])[2]
    away = "Paragraph 49 shall be substituted by the text given in Annex I."; assert "another part of the circular" in verdict(copied("", away, "Annex I"), quote=away, begins=[])[2]
    direct = "3. The Amendment Directions shall modify the paragraph 49 as below:"; assert verdict(copied(TEXT, direct, "4. The above amendments shall come into force from April 01, 2027."), quote=direct) == (ACCEPT, TEXT, "")
    swap = "In paragraph 134, the words “Table DF 4” shall be substituted with “Table CRD”."; swapped = lambda line: verdict(copied("", line), where="paragraph 134", quote=swap, begins=[]); assert swapped(swap) == (ACCEPT, "Table CRD", "")
    assert "more than one text" in swapped(swap[:-1] + " and the words “DF 5” shall be substituted with “CRE”.")[2]

def test_which_pages_are_copied():
    """Patram copies the page with the order, and the pages after it until the new text has an end."""
    from undoc_check3 import MORE_PAGES, copies, direct_text, joined, lines_of, next_page
    o = dict(where="Paragraph 49", action="replaced", quote="Paragraph 49 shall be substituted by the following:", begins=[], proven=True, pages=[2]); page = copied(TEXT); open_ = page.split("(iii)")[0]; go = lambda a, b, done, total=30: next_page([o], [joined({n: lines_of(t) for n, t in x.items()}) for x in (a, b)], done, total)
    assert go({}, {}, set()) == 2 and go({2: page}, {2: page}, {2}) is None and go({2: open_}, {2: open_}, {2}) == 3 and go({2: open_}, {2: open_}, {2}, 2) is None and go({2: open_}, {2: open_.replace("125", "126")}, {2}) is None         # they differ: a person has to look anyway
    long = {n: open_ if n == 2 else f"({n}) More" for n in range(2, 3 + MORE_PAGES)}; assert go(long, long, set(long)) is None
    assert lines_of("RESERVE BANK OF INDIA\nभारतीय रिज़र्व बैंक\n# **Chapter I**\n| a | b |\n<td>c</td><td>d</td>\nThe bank1 pays.\n1 As defined in the Act.\nPage 2 of 3") == ["Chapter I", "a | b", "c | d", "The bank1 pays."]
    line = lambda reading, answer: dict(prompt="page", reading=reading, page=1, pages=1, answer=answer); assert copies([line(1, page), line(2, page + "\n" + "and so on " * 40)])[0][2] == [] == copies([line(1, page), line(2, "ERROR CUDA out of memory")])[0][2] and copies([line(1, page)])[0][1]                                     # Patram got stuck
    assert direct_text('{"new_wording": "49. A\\nB"}') == "49. A\nB" == direct_text('```json\n{"new_wording": "49. A\\nB') == direct_text('"49. A\\nB"') == direct_text("49. A\nB") and direct_text('"The “bank” or "lender" pays"') == 'The “bank” or "lender" pays' and direct_text('{"new_wording": "not stated"}') == "" == direct_text("ERROR x")

def test_line_ends():
    """Version 3.1: a copy that keeps the printed line ends gives the same new text as one that does not. The sentences are made up."""
    import textwrap
    from line_ends import doubt, mark, missing_page, repaired, unwrap
    from undoc_check3 import check_wording, copies, next_page
    long = ("49. A bank shall review every exposure to a company that is not listed on a stock exchange at least once in a quarter, and it shall report the result to its board.\n(1) The report shall name each borrower whose rating has changed since the last review, the "
            "reason for the change (i.e. the event behind it), and the amount that is outstanding on the day of the report, as laid down in paragraph 12(3) and\n(2) A bank that does not have a board shall send the same report to the head of its local office in India, or to the Reserve Bank.")
    order = "(ii) The paragraph 49 of the Reserve Bank of India (Commercial Banks – Model Portfolio) Directions, 2025 shall be substituted by the following, namely:"; after = "xxviii. In paragraph 50, the word “quarter” shall be substituted with “year”."
    page = f"RBI/2026-27/900\n{order}\n“{long}”\n{after}\n4. The above amendments shall come into force from April 1, 2027.\n(A. Name)\nChief General Manager"; o = dict(where="Paragraph 49", action="replaced", quote=order, begins=[], proven=True, pages=[1])
    answer = lambda text, n=1, total=1: [dict(prompt="page", reading=r, page=n, pages=total, answer=text) for r in (1, 2)]; judged = lambda raw: check_wording(o, [copies(raw)[0][1], copies(raw)[0][2]])
    for width in range(60, 110):
        printed = "\n".join(p for l in page.split("\n") for p in textwrap.wrap(l, width)); status, new, why, _ = judged(repaired(answer(printed + "\n7")))                 # 7 is the page number
        assert status == ACCEPT and new.split() == long.split(), (width, why, new)
    assert judged(repaired(answer(page)))[:2] == (ACCEPT, long) and unwrap(page.split("\n")) == page.split("\n")                                                       # nothing to put together
    head = "\n".join(p for l in page.split("(2) A bank")[0].split("\n") for p in textwrap.wrap(l, 80)); assert missing_page([o], answer(head, 1, 2)) == 2 and missing_page([o], answer(head, 1, 2) + answer("(2) A bank" + page.split("(2) A bank")[1], 2, 2)) is None        # the text goes on over the page
    assert unwrap(["Asset class | Risk", "weight in per cent | 20"]) == ["Asset class | Risk", "weight in per cent | 20"] and mark("xxviii. In") and mark("(ii) at any time") and not mark("(i.e., the event)")
    assert "go on after" in doubt("Paragraph 9 of these Directions shall be replaced by the", "the") and "go on after" in doubt("(ii) Paragraph 7 shall be modified to insert items (1A), (2A),", "insert items (1A), (2A)") and not doubt("Paragraph 13B shall be inserted as under", "13B. A bank")
    assert "next order" in doubt("(7) Paragraph 4 shall be replaced as under:", "4. One\n(8) In Chapter IV, the section C.") and not doubt("(7) Paragraph 4 shall be replaced as under:", "4. One\n(8) A bank shall pay.")
    assert "begins in the order" in doubt("In paragraph 20, the following shall be inserted “7. A deposit is exempt.", "The exemption ends on June 30.") and not doubt("In paragraph 20, the following shall be inserted: “7. A deposit is exempt.", "7. A deposit is exempt.\nThe exemption ends.")

def test_quoted_names():
    """Version 3.2: the name of a chapter in quotes is not the new text. The sentences are made up."""
    from quoted_names import missing_page, plain, repaired, unclear
    from undoc_check3 import copies, cut
    text = lambda order, *after: cut([(1, plain(order))] + [(1, l) for l in after], 0)["text"]; start = "5. These Amendment Directions shall come into force from April 1, 2027."
    named = ["4. The Amendment Directions modify paragraph 31(2) in ‘Chapter II - Loans to staff’ of the Directions as under:", "4. The Amendment Directions modify paragraph 31(2) of 'Chapter-II 'Loans to staff' of the Directions as under:",
             "(1) In Chapter II ‘Loans to staff’, a new clause (d) shall be inserted under paragraph 31(2) on ‘Limits’, as given below:", "(1) In paragraph 31, under the section ‘Remarks’, after clause (c), a new clause (d) shall be inserted.",
             "(1) The following paragraph shall be inserted under the sub-section “B.2 Loans to staff”, namely:", "4. The Amendment Directions modify paragraph 31 titled ‘Loans to staff’ as under:"]
    for order in named: assert text(order, "(d) A branch shall report every loan.", start) == "(d) A branch shall report every loan." and unclear(plain(order)) == "", order
    inside = {"(2) In paragraph 7, the word “weekly” shall be substituted with “daily”.": "daily", "(2) A new item “Gold loans” shall be inserted in Table 4.": "Gold loans", "(2) In paragraph 9, the sub-paragraph “4. A branch shall report daily.” shall be inserted.": "4. A branch shall report daily",
              "(2) In paragraph 9, the following shall be inserted “4. A branch shall report daily.”": "4. A branch shall report daily", "(2) In Chapter II on ‘Loans to staff’, the heading of paragraph 7 shall stand modified as ‘Limits’.": "Limits", "(2) In the table under paragraph 8, the limit shall stand amended to 30 per cent.": "30 per cent"}
    for order, new in inside.items(): assert text(order, start) == new and unclear(plain(order)) == "", order
    for order in ("(3) Annex V of the Directions shall be substituted with the new Annex V of this circular.", "(3) Paragraph 8 shall be modified to insert items 8(4) to 8(6).", "(3) The words “weekly” in paragraph 8 shall be replaced by “daily”:"): assert unclear(plain(order)), order
    page = lambda n, words: [dict(prompt="page", reading=r, page=n, pages=2, answer=words) for r in (1, 2)]; o = dict(where="paragraph 31(2)", action="replaced", quote=named[0], begins=[], proven=True, pages=[1]); one = page(1, named[0] + "\nA branch shall report every loan and")
    assert missing_page([o], one) == 2 and missing_page([o], one + page(2, "each change of it.\n" + start)) is None and "every loan and each change" in " ".join(l for _, l in copies(repaired(one + page(2, "each change of it.\n" + start)))[0][1])

def test_wording_score():
    """Every letter and number counts. Only a list mark that RBI's website drops is forgiven."""
    from wording_score import right
    key = "Explanation –\nUnrated claims above ₹200 crore\nClaims rated earlier"
    assert all(right(key, g) for g in (key, "Explanation - (a) Unrated claims above ₹200 crore (b)Claims rated earlier")) and not any(right(key, g) for g in (key.replace("200", "20"), key.replace("rated earlier", "earlier"), key.replace("claims above", "(a) claims above"), key + " more"))
    assert not right("(i) A bank shall", "A bank shall")

def test_new_texts_of_practice():
    """The score of version 3 on the 13 practice texts, as in LOCKED.md and README.md."""
    import contextlib, io, runpy
    out, argv = io.StringIO(), sys.argv; sys.argv = ["wording_score.py", str(ROOT / "results/practice.jsonl"), str(ROOT / "results/wording-practice.jsonl")]
    try:
        with contextlib.redirect_stdout(out): runpy.run_path(str(ROOT / "wording_score.py"), run_name="__main__")
    finally: sys.argv = argv
    lines = out.getvalue().splitlines(); numbers = {l[:15].strip(): [int(n) for n in re.findall(r"\b\d+\b", l)] for l in lines if l.startswith("Patram")}
    assert lines[0] == "Exact new wording: 13 places in 6 circulars" and numbers == {"Patram alone": [9, 4, 0], "Patram + Undoc": [11, 0, 2, 0]}, numbers

def test_newest():
    """The two newest circulars have their own key. In RBI/2026-27/286, three places are deleted, and Undoc accepted only the first of them. This mistake has to stay in the score."""
    from newest import results, with_both_keys
    docs, _ = results([ROOT / "results/timeline.jsonl"]); d = next(d for d in docs if d["number"] == "RBI/2026-27/286"); n = d["change_score"]
    assert (n["alone_right"], n["alone_wrong"], n["right"], n["wrong"], n["review"]) == (1, 2, 2, 1, 0) and [c["where"] for c in d["changes"] if not c["ok"]] == ["Paragraph 213(2)(iv)(c)"], n
    assert [(x["field"], x["status"]) for x in d["fields"] if not x["ok"]] == [("applies_to", REVIEW)]
    both, locked = with_both_keys(Judge), Judge()                    # the page knows both keys, and the locked key stays as it was
    assert both.key_for("RBI/2026-27/286")["set"] == "timeline" and len(both.by_number) == len(locked.by_number) + 2 and not locked.key_for("RBI/2026-27/286")

def test_new_circulars():
    """The strict count of the new circulars. A right change that is listed twice is no mistake. A change that is not in the list at all is one, unless there is a warning."""
    from new_circulars import compare, score
    from undoc_check import places
    want = [dict(at=[places(w)], action="replaced", name=w) for w in ("paragraph 85(2), Table 16", "paragraph 85(2), note (b)", "paragraph 90")]; line = lambda w, sentence="": (w, "replaced", sentence)
    names = lambda lines: (lambda verdicts, lost: (verdicts, [w["name"] for w in lost]))(*compare(lines, want))
    assert names([line("paragraph 90"), line("paragraph 90"), line("Table 16 in paragraph 85(2)")]) == (["right", "again", "right"], ["paragraph 85(2), note (b)"])
    wrong = lambda sentence: names([line("paragraph 90"), line("4(5)", sentence), line("Table 16 in paragraph 85(2)")]); note = ["paragraph 85(2), note (b)"]
    assert wrong("4(5) Note (b) in paragraph 85(2) shall be replaced") == wrong("4(5)") == (["right", "wrong", "right"], [])                              # a wrong place, but the change is not lost
    assert wrong("4(5) After paragraph 267, a paragraph shall be inserted") == (["right", "wrong", "right"], note)                                          # this line is about another change
    assert names([line("paragraph 90"), ("", "", "")]) == (["right", "wrong"], []) and names([]) == ([], ["paragraph 85(2), Table 16", "paragraph 85(2), note (b)", "paragraph 90"])
    circulars, total, errors = score([ROOT / "results/timeline.jsonl"]); a, u = total["alone"], total["undoc"]
    assert (circulars, a["answers"], a["changes"]) == (12, 96, 37) and (a["wrong answers"], a["wrong changes"], a["lost changes"], a["again changes"], a["silent"]) == (11, 7, 0, 2, 18), a
    assert (u["wrong answers"], u["wrong changes"], u["lost changes"], u["silent"], u["answers for a person"], u["changes for a person"]) == (0, 1, 2, 3, 8, 5) and len(errors) == 3, u

def test_every_change_has_a_line():
    """Version 2.1: two changes in one paragraph are two lines, and the extra one goes to a person. The sentences are made up."""
    import json
    from every_change import add_lines
    def lines(*orders, copied=()):
        raw = [dict(prompt="changes", page=1, answer=json.dumps({"changes": [dict(where=w, action=a, order_line=q, new_text="x") for w, a, q in orders]}))]
        found = [dict(status=s, where=w, action=a, reason=r, quote=q, ok=None) for s, w, a, r, q in check_changes([read_json(raw[0]["answer"])])]; return [(c["status"], c["where"], c["reason"]) for c in add_lines(dict(fields=[], changes=found), raw, copied)["changes"]]
    a, b = (("paragraph 31(2)", "replaced", f"{part} in paragraph 31(2) shall be substituted by the following, namely:") for part in ("Table 4", "Note (c)")); copy = lambda *text: [dict(prompt="page", reading=r, page=1, pages=1, answer="\n".join(text)) for r in (1, 2)]
    one, = lines(a); assert one[0] == ACCEPT and lines(a, a) == [one]                                                       # the same sentence twice is one change
    first, extra = lines(a, b); assert first[0] == ACCEPT and extra == (REVIEW, "Note (c), paragraph 31(2)", "this is another change in the same paragraph")
    first, extra = lines(a, copied=copy(a[2], "Table 4: 5 per cent", "(2) Paragraph 40 shall be deleted.")); assert first == one and extra[:2] == (REVIEW, "Paragraph 40") and "did not list" in extra[2]
    assert lines(a, copied=copy(a[2], "Table 4: 5 per cent")) == [one] and lines(("paragraph 31(2)", "replaced", "not stated"), b)[-1][0] != ""

def test_strict_checks():
    """The strict checks only take away "accept": they change no answer, and what already goes to a person keeps its reason."""
    from strict import ALWAYS, strict
    x = lambda f, status, reason="": dict(field=f, value="v", status=status, reason=reason); r = dict(fields=[x("amends", ACCEPT), x("replaces", ABSTAIN, "not stated"), x("applies_to", REVIEW, "the title names a different reader"), x("start_date", ACCEPT)], changes=[dict(where="1", action="deleted", status=ACCEPT, reason="")]); s = strict(r)
    assert ALWAYS == ("applies_to", "amends", "replaces") and [f["status"] for f in s["fields"]] == [REVIEW] * 3 + [ACCEPT] and s["changes"][0]["status"] == REVIEW
    assert [f["reason"] for f in s["fields"]] == ["in strict mode a person always checks this", "not stated", "the title names a different reader", ""] and [f["value"] for f in s["fields"]] == ["v"] * 4 and r["fields"][0]["status"] == ACCEPT

def test_two_days_old():
    """The circular of 24 December 2026, as in README.md: Patram overlooks 10 repealed circulars and Undoc does not notice it, but the strict checks ask a person."""
    from strict import strict
    with open(ROOT / "results/december.jsonl", encoding="utf-8") as f: ((name, _), raw), = read_raw(f).items()
    r = Judge()(name, raw); asked = lambda r: {x["field"] for x in r["fields"] if x["status"] == REVIEW}
    assert (r["number"], r["date"], len(r["changes"])) == ("RBI/DPSS/2026-27/485", "2026-12-24", 0), r
    assert asked(r) == {"applies_to", "amends"} and {x["field"] for x in r["fields"] if x["status"] == ABSTAIN} == {"replaces"}, r["fields"]
    assert asked(strict(r)) == {"applies_to", "amends", "replaces"}

def test_version_4_rules():
    """The plain rules for the five more answers (undoc_check4.py), on sentences from the practice circulars and made-up ones."""
    from undoc_check4 import act_problem, act_value, deadline_problem, department_code, exempt_problem, letters_code, limit_problem
    assert act_value("in exercise of the powers conferred by Section 35A of the Banking Regulation Act, 1949 and pursuant to Section 42 of the Reserve Bank of India Act, 1934 and Sections 18 and 24, read with section 56 (AACS), of Banking Regulation Act, 1949") == "Banking Regulation Act, 1949; Reserve Bank of India Act, 1934 (sections 18, 24, 35A, 42, 56)"
    assert act_value("The directions contained in this circular have been issued under sections 10(4), 11(1) and 11(2) of the Foreign Exchange Management Act, 1999") == "Foreign Exchange Management Act, 1999 (sections 10, 11)"
    assert act_value("in exercise of the powers conferred by Section 45(L) and Section 45(JA) under Chapter IIIB of the Reserve Bank of India Act, 1934") == "Reserve Bank of India Act, 1934 (sections 45JA, 45L)"
    assert act_problem("Urban Co-operative Banks shall mean Primary Co-operative Banks as defined under section 5(ccv) read with Section 56 of Banking Regulation Act, 1949.", "").startswith("the sentence only mentions")
    assert act_problem("in exercise of the powers conferred by Section 35A of the Banking Regulation Act, 1934", "") == "the year of the Act is not right"
    assert deadline_problem("In respect of any SNFA outstanding in the books of a bank as on September 30, 2026, compliance with these Directions shall be achieved latest by September 30, 2027.", "September 30, 2027") == ""
    assert deadline_problem("A bank shall dispose of the SNFA within the maximum period of disposal as envisaged in the bank's policy, subject to a maximum period of seven years.", "seven years") == ""
    assert deadline_problem("The above amendments shall come into force from April 01, 2027.", "April 01, 2027") == "this is when the circular starts, not a deadline"
    assert deadline_problem("Fresh deposits mobilized by the banks till September 30, 2026 will be exempted from maintenance of CRR and SLR.", "September 30, 2026").startswith("the sentence does not say")
    assert exempt_problem("These Directions shall not apply to Regional Rural Banks.", "Regional Rural Banks") == ""
    assert exempt_problem("The provisions of paragraph 5 shall not apply to Regional Rural Banks.", "Regional Rural Banks").startswith("the sentence leaves them out of one rule")
    assert exempt_problem("The licensed UCBs (except Salary Earners' Banks), which are in compliance with the criteria, may apply for inclusion in the Second Schedule.", "Salary Earners' Banks").startswith("the sentence leaves them out of one rule")
    assert limit_problem(dict(old="₹5,000", new="₹10,000", line="The limit has been enhanced from ₹5,000 to ₹10,000 per transaction.")) == ""
    assert limit_problem(dict(old="16 per cent", new="16.98 per cent", line="Overall, the bank's capital ratio improves from 16 per cent to 16.98 per cent.")) == "the sentence describes numbers, it does not change a rule"
    assert limit_problem(dict(old="three years", new="five years", line="deposits of minimum tenor of three years and maximum tenor of five years")) == "the old or the new value is not one number"
    assert (department_code("Department of Regulation, Central Office"), letters_code("DoS.CO.ARG.21/08.91.021/2026-27"), letters_code("A.P. (DIR Series) Circular No. 02"), letters_code("CO.DPSS.POLC.No.S1/02-10-007/2026-2027")) == ("DOR", "DOS", "FED", "DPSS")

def test_version_4_practice():
    """The five more answers on the 9 practice circulars, as in README.md."""
    from more_score import score
    total, docs = score([ROOT / "results/more-practice.jsonl", ROOT / "results/practice.jsonl"]); t = {k: sum(c[k] for c in total["practice"].values()) for k in ("alone_right", "alone_wrong", "right", "wrong", "review")}
    assert len(docs) == 9 and t == dict(alone_right=26, alone_wrong=19, right=36, wrong=0, review=9), t

def test_version_4_fair():
    """The fair test of version 4: the 28 test circulars, the 12 new ones and the one of 24 December, as in README.md. Patram alone wrong, silent errors, to a person."""
    from more_score import score
    total, docs = score([ROOT / "results/more-test.jsonl", ROOT / "results/test.jsonl", ROOT / "results/timeline.jsonl", ROOT / "results/december.jsonl"])
    t = lambda s: tuple(sum(c[k] for c in total[s].values()) for k in ("alone_wrong", "wrong", "review"))
    assert len(docs) == 41 and (t("test"), t("new"), t("december")) == ((34, 1, 15), (18, 1, 9), (2, 0, 2)), (t("test"), t("new"), t("december"))

def test_my_bank_rules():
    """What must my bank do? (my_bank.py): a type is only left out when that is proven. "maybe" when a name may include it, or has a limit next to it."""
    from my_bank import from_who, left_out, verdict
    a = lambda v, s=ACCEPT: dict(value=v, status=s, quote="")
    assert [from_who("Commercial Banks", k) for k in ("commercial", "small_finance", "urban_coop")] == ["yes", "maybe", "no"]
    assert from_who("All Scheduled Commercial Banks (excluding Regional Rural Banks)", "regional_rural") == "no" and from_who("All Commercial Banks other than RRBs in the north east", "regional_rural") == "maybe"
    assert from_who("NBFCs in the Upper Layer", "nbfc") == "maybe" and from_who("Primary (Urban) Co-operative Banks", "urban_coop") == "yes" and from_who("All Banks", "rural_coop") == "yes" and from_who("the public", "nbfc") == "maybe"
    assert left_out("Small Finance Banks; Payment Banks; Local Area Banks") == dict(small_finance="all", payments="all", local_area="all") and left_out("Government owned NBFCs")["nbfc"] == "part"
    rulebook = a("Reserve Bank of India (Commercial Banks – Credit Risk Management) Directions, 2025")
    assert verdict(a("Commercial Banks"), None, "small_finance", rulebook)[0] == "no" and verdict(a("Commercial Banks"), None, "small_finance", a("Fake Indian Currency Notes"))[0] == "maybe"
    assert verdict(a("Commercial Banks; Small Finance Banks with assets above 500 crore"), None, "small_finance", rulebook)[0] == "maybe"             # named with a limit: never left out
    assert verdict(a("Urban Co-operative Banks", REVIEW), None, "nbfc")[0] == "maybe" and verdict(a("Commercial Banks"), a("Small Finance Banks", REVIEW), "small_finance")[0] == "maybe"   # nothing is left out because of an answer in review
    assert verdict(a("Commercial Banks"), a("Small Finance Banks"), "small_finance")[:2] == ("no", "Small finance banks do not have to follow it")

def test_my_bank_score():
    """What must my bank do? on every saved test, as in README.md: pairs of circular and type, wrongly left out by Patram alone and with Undoc, and shown although not for them."""
    from my_bank_score import score
    practice, _ = score([ROOT / "results/practice.jsonl", ROOT / "results/more-practice.jsonl"]); total, dropped = score([ROOT / "results/test.jsonl", ROOT / "results/timeline.jsonl", ROOT / "results/more-test.jsonl"])
    got = lambda t: (t["pairs"], t["alone left out wrongly"], t["undoc left out wrongly"], t["alone shown, not for them"], t["undoc shown, not for them"])
    assert (got(practice["practice"]), got(total["test"]), got(total["timeline"])) == ((99, 0, 0, 0, 0), (308, 4, 4, 11, 14), (132, 1, 0, 6, 10))
    assert {n for who, _, n, *rest in dropped if who == "undoc"} == {"RBI/2025-26/100"}               # Patram said that the Reserve Bank of India must follow it, and the checks of version 2 accepted that

def test_the_12_newest():
    """The 12 newest circulars, scored once with every locked check, as in README.md: silent errors and what goes to a person."""
    from fresh import score
    eight, four, bank, _ = score([ROOT / "results/fresh.jsonl", ROOT / "results/more-fresh.jsonl"])
    assert [eight[n]["silent"] for n in ("Patram alone", "version 2", "version 2.1", "strict checks")] == [35, 5, 5, 1] and (eight["version 2"]["answers for a person"], eight["version 2"]["changes for a person"]) == (4, 7)
    t = {k: sum(c[k] for c in four.values()) for k in ("alone wrong", "right", "silent", "to a person")}
    assert t == {"alone wrong": 31, "right": 37, "silent": 2, "to a person": 21} and (bank["alone left out wrongly"], bank["undoc left out wrongly"]) == (0, 0)

def test_one_script_runs_every_evaluation():
    """run_evaluation.py, the one script that the hackathon asks for: it runs every evaluation in README.md with plain Python and prints the results."""
    r = subprocess.run([sys.executable, str(ROOT / "run_evaluation.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert r.returncode == 0 and "12 of 12 evaluations ran" in r.stdout and "FAILED" not in r.stdout, r.stdout[-800:] + r.stderr[-800:]

def test_the_trade_off():
    """tradeoff.py, as in README.md: on the 12 newest circulars Undoc accepts 82 of 96 answers, all right, and sends 4 to a person. On the 28 version 1 accepts 171, 5 of them wrong."""
    from tradeoff import rows
    got = {(r["test"], r["who"]): (r["accepted"], r["wrong"], r["person"]) for r in rows()}
    assert got[("12 newest circulars (fair test of all)", "Normal checks, version 2.1")] == (82, 0, 4) and got[("12 newest circulars (fair test of all)", "Patram alone")] == (96, 5, 0)
    assert got[("28 test circulars", "Version 1, locked before")] == (171, 5, 23) and got[("28 test circulars", "Strict checks")] == (128, 0, 85)

def test_every_version():
    """Version 2, version 2.1 and the strict checks on every saved test, as in README.md: silent errors, and what goes to a person (answers, rule changes)."""
    from versions import NAMES, scores
    got = {title: [(n["silent"], n["answers for a person"], n["changes for a person"]) for n in (total[k] for k in NAMES)] for title, total, _ in scores()}; zero = lambda n: (n, 0, 0)
    assert got == {"Practice circulars": [zero(14), (0, 3, 3), (0, 3, 3), (0, 27, 17)], "Test circulars": [zero(40), (3, 26, 3), (3, 26, 3), (0, 85, 24)], "The same as a phone photo": [zero(46), (6, 27, 5), (6, 27, 5), (0, 85, 23)],
                   "The same as an old fax": [zero(42), (6, 26, 1), (6, 26, 1), (0, 85, 22)], "The same with an office stamp": [zero(45), (4, 29, 3), (4, 29, 3), (0, 86, 23)], "New circulars, the first 10": [zero(11), (2, 7, 1), (1, 7, 2), (0, 32, 21)],
                   "New circulars, the last 2 (fair test)": [zero(7), (1, 1, 4), (0, 1, 9), (0, 6, 23)]}, got

def test_new_texts():
    """Every version of the rules on every set of new texts, with the mistakes of the fair tests. As in README.md."""
    import subprocess
    from new_texts import scores
    got = {title: [(n["right"], n["wrong"], n["review"]) for n in total.values()] for title, _, total, _ in scores()}; alone = {title: (n["alone_right"], n["alone_wrong"]) for title, fair, total, _ in scores() for n in [total[fair or "version 3"]]}
    assert got["Practice circulars"] == [(11, 0, 2)] * 3 and got["Test circulars"] == [(13, 3, 1), (17, 0, 0), (17, 0, 0)] and got["New circulars, the first 10"] == [(13, 5, 0), (15, 3, 0), (18, 0, 0)] and got["New circulars, the last 2"] == [(5, 0, 5), (5, 0, 6), (5, 0, 6)], got
    assert alone["Test circulars"] == (11, 6) and alone["New circulars, the first 10"] == (11, 7) and alone["New circulars, the last 2"] == (4, 7), alone
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "wording_score.py"), str(ROOT / "results/test.jsonl"), str(ROOT / "results/wording-test.jsonl")], capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()
    assert [[int(n) for n in re.findall(r"\d+", l[14:])] for l in out[3:5]] == [[11, 6, 0], [13, 3, 1, 0]]                   # the locked scorer of version 3 says the same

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
