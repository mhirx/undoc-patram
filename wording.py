"""Version 3: the exact new wording of every changed rule.

Version 2 finds the places that a circular changes. Patram then copies the whole pages, letter by letter, and does this twice: once from the page as it is, and once
from the same page without its white edges, so the letters are larger. It does not have to judge where a new text begins or ends: the rules in undoc_check3.py find the
order in the copy and cut out the new text. The text inside the PDF is never read.
To compare, Patram is also asked for each new text directly. That answer is only used for the score of "Patram alone".
"""
import time
from undoc_check3 import copies, name_of_order, next_page, orders_of, pieces          # orders_of and pieces: for app.py and timeline.py

WORDING_VERSION = "w2"
PAGE = """This is one page of an RBI circular. Copy all the text on this page exactly as printed, letter by letter, from the first line to the last line, in reading order.
Keep every number, bracket, quotation mark, heading and note. Start a new line for every paragraph, every list item and every row of a table, and write | between the cells of a table.
Leave nothing out and add nothing. Return only the text."""
DIRECT = """This is a page of an RBI circular. It orders a change to an older rule: {order}
The place that is changed: {where}

Copy the complete new wording that the circular gives for this place. Copy it letter by letter, exactly as printed, from its first word to its last word, with every number, bracket, heading and note.
Do not copy the order itself. If the order only exchanges some words, copy only the new words.

Return only JSON: {{"new_wording": ""}}"""
PAGE_LIMIT, DIRECT_LIMIT = 3500, 3000

def no_edges(page):
    """The page without its white edges, enlarged to about the same number of pixels."""
    from PIL import Image, ImageOps                       # only needed to read, so the scores run without it
    box = ImageOps.invert(page.convert("L")).point(lambda v: 255 if v > 60 else 0).getbbox()
    if not box: return page
    w, h = page.size; box = (max(box[0] - 20, 0), max(box[1] - 20, 0), min(box[2] + 20, w), min(box[3] + 20, h)); cut = page.crop(box)
    if cut.width * cut.height > 0.95 * w * h: return page.resize((int(w * 0.85), int(h * 0.85)), Image.LANCZOS)          # no white edges: smaller letters instead, so it is still another picture
    k = min((w * h / (cut.width * cut.height)) ** 0.5, 1.4); return cut.resize((int(cut.width * k), int(cut.height * k)), Image.LANCZOS)
VIEWS = (lambda page: page, no_edges)

def read_wording(pages, orders, ask, say=lambda message: None):
    """Copies the pages with the orders, twice, and the pages after them until every new text has an end. pages: pictures of the whole circular.
    Returns every raw answer: [{prompt, version, order, reading, page, pages, seconds, answer}]."""
    raw = []
    def put(prompt, reading, n, picture, question, limit, order=None):
        t = time.time()
        try: answer = ask(picture, question, limit)
        except (RuntimeError, ValueError) as e: answer = f"ERROR {type(e).__name__}: {str(e)[:200]}"
        raw.append(dict(prompt=prompt, version=WORDING_VERSION, order=order, reading=reading, page=n, pages=len(pages), seconds=round(time.time() - t, 1), answer=answer))
    copied, n = set(), next_page(orders, [[], []], set(), len(pages))
    while n:
        for reading, view in enumerate(VIEWS, 1): say(f"copying page {n} of {len(pages)}, copy {reading}"); put("page", reading, n, view(pages[n - 1]), PAGE, PAGE_LIMIT)
        copied.add(n); two = copies(raw)[0]; n = next_page(orders, [two[1], two[2]], copied, len(pages))
    for i, o in enumerate(orders, 1):
        n = min(o["pages"][0], len(pages)); say(f"asking for new text {i} of {len(orders)}, page {n}"); put("direct", 0, n, pages[n - 1], DIRECT.format(order=o["quote"][:600], where=o["where"][:200]), DIRECT_LIMIT, name_of_order(o))
    return raw
