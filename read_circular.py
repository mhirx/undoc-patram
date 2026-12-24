"""Let Patram read one circular. Later questions are asked only when the first answers make them necessary."""
import re, threading, time
import pypdfium2 as pdfium
from PIL import Image
from prompts import PROMPTS, VERSION
from undoc_check import blank, one_date, read_json, start_from, text

PDF = threading.Lock()                        # the PDF reader can only do one thing at a time
def page_count(path):
    with PDF:
        pdf = pdfium.PdfDocument(path)
        try: return len(pdf)
        finally: pdf.close()
def pdf_pages(path, dpi=150):
    with PDF:
        pdf = pdfium.PdfDocument(path)
        try: return [pdf[i].render(scale=dpi / 72).to_pil().convert("RGB") for i in range(len(pdf))]
        finally: pdf.close()
def top_half(page):                            # the numbers and the date, enlarged
    w, h = page.size; return page.crop((0, 0, w, h // 2)).resize((int(w * 1.4), int(h // 2 * 1.4)), 3)
def page_break(a, b, part=0.42):               # bottom of one page above the top of the next, so a split sentence is whole again
    w, k = a.width, int(a.height * part); j = Image.new("RGB", (w, 2 * k), "white")
    j.paste(a.crop((0, a.height - k, w, a.height)), (0, 0)); j.paste(b.crop((0, 0, min(w, b.width), k)), (0, k)); return j

def read_circular(pages, ask, say=lambda message: None):
    """Returns every raw answer: [{prompt, version, page, pages, seconds, answer}]."""
    raw = []
    def put(prompt, page, picture):
        t = time.time()
        try: answer = ask(picture, *PROMPTS[prompt])
        except Exception as e: answer = f"ERROR {type(e).__name__}: {str(e)[:200]}"        # kept, and later sent to a person
        raw.append(dict(prompt=prompt, version=VERSION, page=page, pages=len(pages), seconds=round(time.time() - t, 1), answer=answer))
        return read_json(answer) or {}
    say("reading the number and date"); put("header", 1, top_half(pages[0])); fields = []
    for i, p in enumerate(pages, 1): say(f"reading page {i} of {len(pages)}"); fields.append(put("fields", i, p))
    breaks = [(i, page_break(a, b)) for i, (a, b) in enumerate(zip(pages, pages[1:]), 1)]

    # no sentence proves a start date yet: look for one again, also across page breaks
    if not any((start_from(f.get("start_line"), f.get("start_date"), one_date(fields[0].get("issue_date"))) or (0, False))[1] for f in fields):
        for i, p in enumerate(pages, 1): say(f"looking for the start date, page {i} of {len(pages)}"); put("start", i, p)
        for i, p in breaks: say("looking for the start date across a page break"); put("start_across", i, p)

    # it changes another document: list the changes, also across page breaks
    title = text(fields[0].get("subject")) if fields else ""
    if any(not blank(f.get("amends")) for f in fields) or re.search(r"(?i)amend|modif|repeal|revis", title):
        for i, p in enumerate(pages, 1): say(f"listing the changes, page {i} of {len(pages)}"); put("changes", i, p)
        for i, p in breaks: say("listing the changes across a page break"); put("changes_across", i, p)
    return raw
