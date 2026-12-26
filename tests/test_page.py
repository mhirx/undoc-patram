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
silent = lambda e: (e["total"]["alone_wrong"] + e["changes"]["alone_wrong"], e["total"]["wrong"] + e["changes"]["wrong"])
def picture(id, page=1): return requests.get(f"http://127.0.0.1:{PORT}/picture", params=dict(id=id, page=page), timeout=20)

def test_the_first_result_stays():
    """The page shows the first result on the 28 test circulars (version 1 of the checks) next to that of version 2. These are the numbers in README.md."""
    s = desk.state(0, ""); assert silent(s["first"]["clean"]) == (40, 9) and silent(s["evaluation"]["clean"]) == (40, 3) and s["first"]["clean"]["circulars"] == 28

def test_only_test_circulars_have_a_first_result():
    """Version 2 was written before Patram read the new circulars, so they are judged with version 2 alone. Practice is no test at all."""
    other = app.Desk(folder / "practice-session"); other.add("raw_answers.jsonl", (ROOT / "results/practice.jsonl").read_bytes()); s = other.state(0, ""); assert s["evaluation"]["clean"]["circulars"] == 9 and s["first"] == {}

def test_new_circulars_on_the_page():
    """The page counts the new circulars as new_circulars.py does. The count of the test circulars is the same with and without it (see above)."""
    from new_circulars import score
    other = app.Desk(folder / "new-session"); other.add("raw_answers.jsonl", (ROOT / "results/timeline.jsonl").read_bytes()); _, total, _ = score([ROOT / "results/timeline.jsonl"])
    assert silent(other.state(0, "")["evaluation"]["clean"]) == (total["alone"]["silent"], total["undoc"]["silent"]); lost = [n for d in other.docs.values() for n in d["result"].get("lost", [])]; assert len(lost) == total["undoc"]["lost changes"]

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
