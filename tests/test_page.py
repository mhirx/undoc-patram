"""What the page gets from app.py, tested with the saved answers in results/. Needs requirements.txt, but no GPU.

python tests/test_page.py
"""
import io, sys, tempfile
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

def test_pictures_of_the_page():
    """The page as Patram saw it. A bad copy has the same size and other pixels, also before Patram has read it."""
    k = app.ident(PDFS[0].name); looks = {v: picture(f"{v}/{k}") for v in ("clean", *DAMAGE)}; assert all(r.status_code == 200 and r.headers["content-type"] == "image/jpeg" for r in looks.values())
    assert len({r.content for r in looks.values()}) == 4 and len({Image.open(io.BytesIO(r.content)).size for r in looks.values()}) == 1

def test_no_picture_of_what_is_not_there():
    k, pages = app.ident(PDFS[0].name), desk.docs[f"clean/{app.ident(PDFS[0].name)}"]["pages"]
    for r in (picture(f"clean/{k}", 0), picture(f"clean/{k}", pages + 1), picture("clean/nothing"), picture("../app.py"), picture(f"clean/{app.ident(PDFS[1].name)}")): assert r.status_code == 404

if __name__ == "__main__":
    for name, test in [(n, f) for n, f in globals().items() if n.startswith("test_")]: test(); print("ok ", name)
