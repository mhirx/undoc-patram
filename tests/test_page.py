"""What the page gets from app.py, tested with the saved answers in results/. Needs requirements.txt, but no GPU.

python tests/test_page.py
"""
import io, sys, tempfile, time
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import requests
from PIL import Image
import app, standin
from damage import DAMAGE
PORT = 7872; folder = Path(tempfile.mkdtemp(prefix="undoc-page-")); standin.make_pdfs(folder); PDFS = sorted((folder / "test").glob("*"))
desk = app.start(folder / "session", PORT); desk.add("raw_answers.jsonl", (ROOT / "results/test.jsonl").read_bytes()); desk.add(PDFS[0].name, PDFS[0].read_bytes())
def add(desk, *names):
    for n in names: desk.add("wording.jsonl" if n.startswith("wording") else "raw_answers.jsonl", (ROOT / f"results/{n}.jsonl").read_bytes())
silent = lambda e: (e["total"]["alone_wrong"] + e["changes"]["alone_wrong"], e["total"]["wrong"] + e["changes"]["wrong"])
def picture(id, page=1): return requests.get(f"http://127.0.0.1:{PORT}/picture", params=dict(id=id, page=page), timeout=20)

def test_the_first_result_stays():
    """The page shows the first result on the 28 test circulars (version 1 of the checks) next to that of version 2. These are the numbers in README.md."""
    s = desk.state(0, ""); assert silent(s["first"]["clean"]) == (40, 9) and silent(s["evaluation"]["clean"]) == (40, 3) and s["first"]["clean"]["circulars"] == 28

def test_only_test_circulars_have_a_first_result():
    """Version 2 was written before Patram read the new circulars, so they are judged with version 2 alone. Practice is no test at all."""
    other = app.Desk(folder / "practice-session"); other.add("raw_answers.jsonl", (ROOT / "results/practice.jsonl").read_bytes()); s = other.state(0, ""); assert s["evaluation"]["clean"]["circulars"] == 9 and s["first"] == {}

def test_new_circulars_on_the_page():
    """The fair test on the page has the numbers of new_circulars.py. The score of today is with version 2.1, which adds a line for each of the 2 lost changes."""
    from new_circulars import score
    other = app.Desk(folder / "new-session"); add(other, "wording-timeline", "timeline"); _, total, _ = score([ROOT / "results/timeline.jsonl"]); s = other.state(0, "")
    assert silent(s["fair"]["clean"]) == (total["alone"]["silent"], total["undoc"]["silent"]) == (18, 3) and silent(s["evaluation"]["clean"]) == (18, 1) and s["first"] == {}
    assert [len(d["fair"]["lost"]) for d in other.docs.values()].count(1) == total["undoc"]["lost changes"] == 2 and not any(d["result"]["lost"] or [c for c in d["result"]["changes"] if c.get("extra") and not c["page"]] for d in other.docs.values())

def test_strict_checks_on_the_page():
    """The strict switch: no silent error in any saved test, a restart keeps it, and it can be switched off again. A person settles everything, and the timeline of the capital rule is complete."""
    other = app.Desk(folder / "strict-session"); add(other, "wording-timeline", "test", "stress", "timeline"); normal = other.state(0, "")["evaluation"]; assert not other.strict and other.timeline("2026-12-26")[0]["counts"]["in_force"] == 6
    assert requests.post(f"http://127.0.0.1:{PORT}/strict", params=dict(on="true"), timeout=20).json() == {"strict": True} and desk.strict; desk.switch(False)
    other.switch(True); s = other.state(0, ""); assert s["strict"] and set(s["evaluation"]) == {"clean", "photo", "fax", "stamp"} and all(silent(e)[1] == 0 and e["changes"]["right"] == 0 for e in s["evaluation"].values())
    rule = next(t for t in other.timeline("2026-12-26") if "Capital Adequacy" in t["document"]); assert rule["counts"]["check"] == 13 and not rule["trusted"]
    for d in [d for d in other.docs.values() if d["variant"] == "clean" and any(e["id"] == d["id"] for e in rule["circulars"])]:
        key = other.judge.key_for(d["file"], d["result"]["number"]); r = other._merged(d)
        for x in [x for x in r["fields"] + r["changes"] if x["status"] == app.REVIEW]:
            answer = (dict(where=x["where"], action=x["action"]) if x["ok"] else None) if "field" not in x else {"none": "", "": x["value"]}.get(key[x["field"]], key[x["field"]]) if x["field"] != "start_date" else key["start_date"]
            assert other.review(dict(id=d["id"], item=x.get("field", "change"), shown=app.shown(x), answer=answer)) == ""
    rule = next(t for t in other.timeline("2026-12-26") if "Capital Adequacy" in t["document"]); assert (rule["counts"]["in_force"], rule["counts"]["later"], rule["counts"]["replaced"], rule["trusted"]) == (8, 4, 1, True), rule["problems"]
    shown_now = [v for p in rule["paragraphs"] for v in p["all_now"] if v["number"] == "RBI/2025-26/238"]; assert shown_now and all(v["wordings"] for v in shown_now)          # note (b) and Table 16 each stand there once, with their text
    again = app.Desk(folder / "strict-session"); assert again.strict and again.timeline("2026-12-26") == other.timeline("2026-12-26"); again.switch(False); assert not app.Desk(folder / "strict-session").strict and again.state(0, "")["evaluation"] == normal

def test_five_more_answers():
    """Version 4 on the page: five more answers for each practice circular, the same as more_score.py, in the ZIP, and back after a restart."""
    import csv, zipfile
    from more_score import score
    other = app.Desk(folder / "more-session"); add(other, "practice", "more-practice"); docs = [d for d in other.docs.values() if d["status"] == "done"]
    assert len(docs) == 9 and all([x["field"] for x in d["result"]["more"]] == ["department", "act", "deadline", "exempt", "limits"] for d in docs)
    total, _ = score([ROOT / "results/more-practice.jsonl", ROOT / "results/practice.jsonl"]); want = [sum(c[k] for c in total["practice"].values()) for k in ("right", "wrong", "review")]
    got = Counter("review" if x["status"] == "review" else "right" if x["ok"] else "wrong" for d in docs for x in d["result"]["more"]); assert [got["right"], got["wrong"], got["review"]] == want == [36, 0, 9]
    z = zipfile.ZipFile(io.BytesIO(other.export())); assert "more.jsonl" in z.namelist() and len(list(csv.reader(io.StringIO(z.read("more.csv").decode("utf-8-sig"))))) == 46
    again = app.Desk(folder / "more-session"); assert sum(len(d["result"]["more"]) for d in again.docs.values() if d["status"] == "done") == 45

def test_what_must_my_bank_do():
    """The list for one type of bank, as the page shows it, and its calendar file. Circular 380 is not for small finance banks, and RBI's own sentence says why."""
    other = app.Desk(folder / "bank-session"); add(other, "test", "timeline"); other.add("more.jsonl", (ROOT / "results/more-test.jsonl").read_bytes())
    small = other.my_bank("small_finance", "2026-12-26"); row = next(r for r in small["groups"]["no"] if r["number"] == "RBI/DOR/2025-26/380")
    assert small["circulars"] == 40 and small["unasked"] == 0 and small["counts"] == dict(coming=0, limits=0, in_force=4, maybe=11, no=25) and small["events"] == 0
    assert row["why"] == "Small finance banks do not have to follow it" and "(other than Small Finance Banks, Payment Banks, and Local Area Banks)" in row["proof"] and row["page"] == 2 and small["groups"]["no"][0] is row
    big = other.my_bank("commercial", "2026-12-26"); assert [r["next"] for r in big["groups"]["coming"]] == ["2027-04-01"] * 4 and big["events"] == 6
    ics = app.calendar(big, "20261226T160000Z"); lines = ics.split("\r\n")
    assert lines[0] == "BEGIN:VCALENDAR" and ics.count("BEGIN:VEVENT") == 6 and "DTSTART;VALUE=DATE:20270401" in lines and all(len(l.encode()) <= 75 for l in lines)
    page = requests.get(f"http://127.0.0.1:{PORT}/bank", params=dict(kind="commercial", day="2026-12-26"), timeout=20).json(); assert page["kind"] == "commercial" and page["unasked"] == page["circulars"] == 28
    file = requests.get(f"http://127.0.0.1:{PORT}/bank.ics", params=dict(kind="commercial", day="2026-12-26"), timeout=20); assert file.status_code == 200 and file.headers["content-type"].startswith("text/calendar") and file.text.count("BEGIN:VEVENT") == page["events"]
    for bad in (dict(kind="bank", day="2026-12-26"), dict(kind="commercial", day="today")):
        assert requests.get(f"http://127.0.0.1:{PORT}/bank", params=bad, timeout=20).json() == {} and requests.get(f"http://127.0.0.1:{PORT}/bank.ics", params=bad, timeout=20).status_code == 404

def test_every_saved_answer():
    """app.py --all: every saved answer in results/ opens, also the five more answers and the new texts, and the timeline of the capital rule has all 13 circulars.
    The stress test reads none of them again, until a person adds the PDF of one on the page."""
    other = app.Desk(folder / "all-session"); app.load_saved(other); clean = {d["id"] for d in other.docs.values() if d["variant"] == "clean" and d["status"] == "done"}
    assert len(clean) == 62 and sum(bool(d["result"]["more"]) for d in other.docs.values() if d["id"] in clean) == 62 and len(other.timeline("2026-12-27")[0]["circulars"]) == 13
    assert all(other.docs[k].get("path") for k in clean) and not any(d["status"] == "waiting" for d in other.docs.values())          # every page can be seen, and nothing is read again
    pdf = next(p for p in sorted((ROOT / "circulars").glob("*")) if p.suffix.lower() == ".pdf" and f"photo/{app.ident(p.name)}" not in other.docs)
    assert other.again("photo") == 0 and other.add(pdf.name, pdf.read_bytes(), True) == [f"{pdf.name} is already here."]
    assert [d["file"] for d in other.state(0, "")["docs"] if d["dropped"]] == [pdf.name] and other.again("photo") == 1 and other.again("photo") == 0

def test_pictures_of_the_page():
    """The page as Patram saw it. A bad copy has the same size and other pixels, also before Patram has read it."""
    k = app.ident(PDFS[0].name); looks = {v: picture(f"{v}/{k}") for v in ("clean", *DAMAGE)}; assert all(r.status_code == 200 and r.headers["content-type"] == "image/jpeg" for r in looks.values())
    assert len({r.content for r in looks.values()}) == 4 and len({Image.open(io.BytesIO(r.content)).size for r in looks.values()}) == 1

def test_no_picture_of_what_is_not_there():
    k, pages = app.ident(PDFS[0].name), desk.docs[f"clean/{app.ident(PDFS[0].name)}"]["pages"]
    for r in (picture(f"clean/{k}", 0), picture(f"clean/{k}", pages + 1), picture("clean/nothing"), picture("../app.py"), picture(f"clean/{app.ident(PDFS[1].name)}")): assert r.status_code == 404

def test_new_wordings():
    """Version 3 with the stand-in: every new wording is copied twice in the background, compared, scored and saved. If one number differs, a person is asked."""
    new = app.Desk(folder / "words"); first = folder / "timeline"; new.ask = standin.ask
    for p in sorted(first.glob("*"))[:6]: new.add(p.name, p.read_bytes())
    end = time.time() + 60
    while time.time() < end and (len(new.words) < 6 or new.copying): time.sleep(0.1)
    results = [d["result"] for d in new.docs.values()]; words = [w for r in results for c in r["changes"] for w in c["wordings"]]; score = sum((Counter(r.get("wording_score", {})) for r in results), Counter())
    assert words and all(w["ok"] is not False for w in words if w["status"] == "accept") and any("do not agree" in w["reason"] for w in words) and score["right"] and not score["wrong"] and score["review"]
    again = app.Desk(folder / "words"); assert [d["result"]["changes"] for d in again.docs.values()] == [r["changes"] for r in results]                 # the same after a restart
    other = app.Desk(folder / "words-2"); other.add("undoc-results.zip", new.export()); assert sum(len(c["wordings"]) for d in other.docs.values() for c in d["result"]["changes"]) == len(words)
    rule = new.timeline("2027-04-01")[0]; shown = [w for p in rule["paragraphs"] for v in (p["now"], p["next"]) if v for w in v["wordings"]]; assert shown and any(w["text"] for w in shown)

if __name__ == "__main__":
    for name, test in [(n, f) for n, f in globals().items() if n.startswith("test_")]: test(); print("ok ", name)
