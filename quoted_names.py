"""Version 3.2: a name in quotes is not the new text.

A short new text can stand in quotes in the order itself: "the word “Friday” shall be substituted with “day”". But RBI also puts the names of chapters in quotes:
"modify paragraph 18(4) in ‘Chapter III - General Guidelines’ of the Directions as under:". The rules of version 3 took such a name for the new text.
This file takes the quotes away from names before those rules look at the order, and asks a person when it is not clear what the quotes mean.
The rules of version 3 (undoc_check3.py) and version 3.1 (line_ends.py) stay as they were locked. There is no AI here either.
"""
import re, time
import line_ends, undoc_check3 as v3
from undoc_check import ACCEPT, REVIEW, action_of
from wording import PAGE, PAGE_LIMIT, VIEWS, WORDING_VERSION

PLACE = rf"(?:{line_ends.PLACES}|forms?|headings?|heads?|titles?|directions?)(?:[\s–—-]*(?:\d[\w.]*|[ivxl]+\b|[a-z]\b)(?:\.\d+)*(?:\s*\(\w+\))*)?"          # "Chapter IV", "paragraph 84(6)"
NAMED = r"(?:titled|entitled|named|called|headed|captioned)"
NAME = re.compile(rf"(?i)\b(?:{PLACE}|{NAMED}|in|of|on|under|from|within)[\s:,–—-]*$")                 # what stands before a name: "in Chapter IV - ", "on ", "paragraph 13 titled "
ITS_NAME = re.compile(rf"(?i)\b(?!items?\b)(?:{PLACE}|{NAMED})[\s:–—-]*$")                              # the same without a comma: "In paragraph 20, “8. New deposits ...” shall be inserted" has no name
ITS_NUMBER = re.compile(r"\W*(?:\d{1,3}[A-Z]{0,2}[.)]|\([a-z\d]{1,5}\))\s")                             # a new paragraph brings its own number: the sub-paragraph “5. New deposits ...” shall be inserted
AMOUNT = re.compile(r"(?i)\W*(?:(?:₹|rs\.?)\s*)?\d|(?:january|february|march|april|may|june|july|august|september|october|november|december)\b")          # "the limit shall stand amended to 45 per cent" needs no quotes
AFTER_VERB = re.compile(r"(?i)^\s*(?:(?:with|by|as|to|to\s+read\s+as|by\s+(?:adding|inserting))\s+)?(?:(?:the|a|an|new|following)\s+)*(?:(?:words?|figures?|numbers?|expressions?|phrases?|terms?|sentences?|entry|entries|items?|dates?|abbreviations?)\s*)?[:,–—-]*\s*$")          # between the verb and the new text: "shall be substituted with the words “X”"
def ends_open(order): return bool(line_ends.COMPLETE.search(order) or re.search(r"[:;][\s–—-]*$", order))              # "... as under:", so the new text comes after the order

def quotes_in(order):
    """Every quoted text in an order that could be taken for the new text: [(match, "new text", "name" or "unclear")]."""
    v = v3.verb_in(order); out = []
    for m in v3.QUOTE.finditer(order) if v else []:
        before = order[:m.start()]
        if m.end() <= v.start():
            if action_of(v.group(0)) != "inserted" or v3.BESIDE.search(before): continue                                    # the old words, or the words that only show the spot
            if not order[m.end():v.start()].strip(" ,"): kind = "unclear" if ITS_NAME.search(before) and not ITS_NUMBER.match(m[0]) else "new text"        # "the words “X” shall be inserted"
            else: kind = "name" if NAME.search(before) else "unclear"
        elif v3.BESIDE.search(before): continue
        else: kind = "new text" if AFTER_VERB.match(order[v.end():m.start()]) else "name" if NAME.search(before) else "unclear"
        out.append((m, kind))
    return out
def plain(order):
    """The order without the quotes around names."""
    out = order
    for m, kind in reversed(quotes_in(order)):
        if kind == "name": out = out[:m.start()] + re.sub(r"[“”\"‘’']", "", m[0]) + out[m.end():]
    v, w = v3.verb_in(order), v3.verb_in(out); return out if w and v.group(0) == w.group(0) else order
def unclear(order):
    """A reason to ask a person, or "". order: a line with an order, after plain()."""
    kinds, got = [kind for _, kind in quotes_in(order)], v3.cut([(1, order)], 0)
    if got["end"] != "in the order": return ""
    if "new text" not in kinds and (kinds or not AMOUNT.match(got["text"])): return "it is not clear where the new text stands"          # "shall be substituted with the revised Annex III"
    if "unclear" in kinds or "name" in kinds: return "the order has more than one text in quotes"
    return "the new text may come after the order" if ends_open(order) else ""

def repaired(raw):
    """Patram's answers for version 3: the lines of every paragraph put together (version 3.1), and the names in the orders without quotes."""
    return [a if a["prompt"] != "page" else dict(a, answer="\n".join(plain(l) for l in a["answer"].split("\n"))) for a in line_ends.repaired(raw)]
def add_wording(result, raw, lines):
    """The same as in line_ends.py, but a name in quotes is never the new text."""
    printed = {plain(l): l for a in line_ends.repaired(lines) if a["prompt"] == "page" for l in a["answer"].split("\n")}; out = line_ends.locked(result, raw, repaired(lines))
    for w in (w for c in out["changes"] for w in c["wordings"]):
        why = (line_ends.doubt(w["order"], w["text"]) or unclear(w["order"])) if w["status"] == ACCEPT else ""
        if why: w.update(status=REVIEW, reason=why)
        w["order"] = printed.get(w["order"], w["order"])                                      # the page shows the order as it is printed
    return out

def missing_page(orders, raw):
    """A page that Patram still has to copy, or None. The same as in line_ends.py, with the names in the orders without quotes."""
    two, (_, total), _ = v3.copies(repaired(raw)); return v3.next_page(orders, [two[1], two[2]], {a["page"] for a in raw if a["prompt"] == "page"}, total) if total else None
def read_on(pages, orders, ask, raw, say=lambda message: None):
    """Copies those pages too, in the same way as wording.py. Returns only the new answers."""
    more = []
    while n := missing_page(orders, raw + more):
        for reading, view in enumerate(VIEWS, 1):
            say(f"copying page {n} of {len(pages)}, copy {reading}"); t = time.time()
            try: answer = ask(view(pages[n - 1]), PAGE, PAGE_LIMIT)
            except (RuntimeError, ValueError) as e: answer = f"ERROR {type(e).__name__}: {str(e)[:200]}"
            more.append(dict(prompt="page", version=WORDING_VERSION, order=None, reading=reading, page=n, pages=len(pages), seconds=round(time.time() - t, 1), answer=answer))
    return more
