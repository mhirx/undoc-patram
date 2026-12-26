"""Try the page without a GPU. A stand-in answers from the answer key instead of Patram, so this tests the page, never the accuracy.

python tests/standin.py            then open http://127.0.0.1:7861 and drop in PDFs from the folder it prints
python tests/standin.py perfect    the stand-in makes no mistakes
python tests/standin.py model      plays only the Kaggle side: paste the link it prints into the page of python app.py
"""
import json, re, sys, tempfile, time
from collections import defaultdict
from datetime import date
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app, bridge
from evaluate import table
from prompts import PROMPTS
from wording import PAGE

KEYS, CHANGES, PERFECT = table("rbi-circulars-answer-key.csv"), defaultdict(list), "perfect" in sys.argv
WORDS, COPIED = {(r["rbi_number"], r["change_no"]): r["wording"] for r in table("rbi-wording-answer-key.csv")}, defaultdict(int)
VERBS = {"inserted": "inserted", "replaced": "substituted", "deleted": "deleted"}
def order_line(c): return f"{'Paragraph ' if c['where'][0].isdigit() else ''}{c['where']} shall be {VERBS[c['action']]}"
for r in table("rbi-changes-answer-key.csv"):
    if r["change_no"] != "0": CHANGES[r["rbi_number"]].append(r)
QUESTION = {q[0]: name for name, q in PROMPTS.items()}; pages_of = lambda i: 1 + i % 4
def nice(s): d = date.fromisoformat(s); return f"{d:%B} {d.day:02d}, {d.year}"

def new_words(r, c): return WORDS.get((r["rbi_number"], c["change_no"]), c["new_text_start"])
def page_text(r, i, page, wrong=False):
    """What is printed on a page: its orders, each with the new wording, and at the end of the circular its start and the signature."""
    mine, out = [c for j, c in enumerate(CHANGES[r["rbi_number"]]) if j % pages_of(i) + 1 == page], []
    for n, c in enumerate(mine, 1):
        words = re.sub(r"\d", lambda m: str((int(m.group()) + 1) % 10), new_words(r, c), count=1) if wrong else new_words(r, c)
        out += [f"({n}) {order_line(c)}."] if c["action"] == "deleted" else [f"({n}) {order_line(c)} as under:", words]
    return "\n".join(out + ["4. These Amendment Directions shall come into force with immediate effect.", "Yours faithfully,", "(A. Name)", "Chief General Manager"] * (page == pages_of(i) or not mine))

def make_pdfs(folder):
    """Blank pages. The width carries the number of the circular and the height the page number."""
    for i, r in enumerate(KEYS):
        (folder / r["set"]).mkdir(parents=True, exist_ok=True); ims = [Image.new("RGB", (400 + i * 8, 500 + p * 8), "white") for p in range(1, pages_of(i) + 1)]
        ims[0].save(folder / r["set"] / r["pdf_link"].split("/")[-1], "PDF", save_all=True, append_images=ims[1:], resolution=72)

def ask(im, prompt, limit):
    time.sleep(0.05); q = QUESTION.get(prompt, "page" if prompt == PAGE else "direct"); w, h = im.size; w, page = (w / 1.4, 1) if q == "header" else (w, round(((h / 0.84 if q.endswith("across") else h) * 72 / 150 - 500) / 8))
    i = round((w * 72 / 150 - 400) / 8); r = KEYS[i]; last = page == pages_of(i); kind = r["start_type"]
    start = {"dated": (nice(r["start_date"]) if r["start_date"] else "", f"These Directions shall come into force from {nice(r['start_date']) if r['start_date'] else ''}."), "immediate": ("immediate", "These Directions shall come into force with immediate effect."),
             "not_stated": ("not stated", "not stated") if PERFECT else ("immediate", "The deposits shall be reckoned as of 31st March of the immediately preceding financial year.")}[kind]
    if q == "page":                                                       # version 3: a copy of the whole page. In every third circular, the second copy has other numbers
        COPIED[i, page] += 1; return page_text(r, i, page, wrong=i % 3 == 0 and COPIED[i, page] % 2 == 0 and not PERFECT)
    if q == "direct": d = {"new_wording": next((new_words(r, c) for c in CHANGES[r["rbi_number"]] if order_line(c) in prompt), "not stated")}
    elif q == "header": d = {k: r[k] for k in ("rbi_number", "reference_number")} | {"issue_date": nice(r["issue_date"])}
    elif q.startswith("start"): d = {"start_line": "not stated", "start_date": "not stated"}
    elif q == "fields":
        d = {k: "not stated" for k in "rbi_number reference_number issue_date subject applies_to amends replaces replaces_line start_date start_line".split()}
        if page == 1:
            d |= {k: r[k] for k in ("rbi_number", "reference_number", "subject", "applies_to")} | {"issue_date": nice(r["issue_date"])} | {k: "not stated" if r[k] in ("", "none") else r[k].split("; ") for k in ("amends", "replaces")}
            if r["replaces"] not in ("", "none"): d["replaces_line"] = "The earlier Directions shall stand repealed."
            if i % 6 == 2 and not PERFECT: d["rbi_number"] = d["rbi_number"][:-1] + str((int(d["rbi_number"][-1]) + 1) % 10)      # one wrong digit
        if last: d |= {"start_date": start[0], "start_line": start[1]}
    else:
        d = {"changes": [{"where": c["where"], "action": c["action"], "order_line": order_line(c), "new_text": c["new_text_start"]}
                         for j, c in enumerate(CHANGES[r["rbi_number"]]) if q == "changes" and j % pages_of(i) + 1 == page]}
    return json.dumps(d, ensure_ascii=False)

if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp(prefix="undoc-standin-")); make_pdfs(folder)
    if "model" in sys.argv:
        reader = bridge.serve(); reader.ask, reader.patram = ask, "ready"; print(f"Paste this link into the page: http://127.0.0.1:7870/?key={reader.key}\nand drop in PDFs from: {folder}", flush=True)
        while True: time.sleep(60)
    desk = app.start(folder / "session", 7861); desk.ask, desk.patram = ask, "ready"
    print("Open http://127.0.0.1:7861 and drop in PDFs from:", folder)
    while True: time.sleep(60)
