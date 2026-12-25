"""Version 3 of the checks: can the exact new wording of a rule be trusted?

There is no AI in this file. Patram copied the wording twice (wording.py). These rules decide: accept, or a person has to look.
The checks of version 2 (undoc_check.py) stay as they are and come first: they decide if the change itself is proven.
"""
import difflib, re, unicodedata
from undoc_check import ACCEPT, REVIEW, QUOTED, flat, text
from wording import MORE_PAGES, copies, name_of_order, orders_of, page_ends

NUMBERS = re.compile(r"(?<![\w.)])-(?=\d)|\d+(?:[.,]\d+)*|[₹%<>≤≥]")
def numbers(s):
    """Every number and every sign that changes its meaning, in order: 'above ₹200 crore, 1.25%' -> ['₹', '200', '1.25', '%']"""
    return NUMBERS.findall(re.sub(r"[‐‑‒–—−]", "-", unicodedata.normalize("NFKC", text(s))))
def tokens(s): return [w for w in re.split(r"[\s|]+", unicodedata.normalize("NFKC", text(s))) if flat(w) or numbers(w)]
def same(a, b): return flat(a) == flat(b) and numbers(a) == numbers(b)
def difference(a, b):
    """The first place where two copies are not the same, in words a person can use."""
    a, b = tokens(a), tokens(b); m = difflib.SequenceMatcher(None, [flat(w) or w for w in a], [flat(w) or w for w in b], autojunk=False)
    for kind, i, k, j, l in m.get_opcodes():
        if kind != "equal": show = lambda w, x, y: "“" + " ".join(w[max(x - 1, 0):min(y, x + 6) + 1]) + "”"; return f"{show(a, i, k)} or {show(b, j, l)}"
    return ""

ORDER = re.compile(r"(?i)\b(?:paragraphs?|paras?|sub-?paragraphs?|chapter|annex(?:ure)?|table|note|words)\b[^.;:]{0,120}\bshall (?:be|stand) (?:inserted|substituted|deleted|replaced|modified|omitted)\b")
AFTER_IT = re.compile(r"(?i)\b(?:these|the above|this|the)\b[^.;:]{0,60}\b(?:amendments?|directions)\b[^.;:]{0,40}\b(?:shall|will|would) come into (?:force|effect)|yours faithfully|chief general manager")
MARK = re.compile(r"(?m)^[\"“‘'\s]*(\(?)(\d{1,3})[.)]\s")
def gap(wording):
    """Numbered items must follow each other: (1), (2), (4) means that Patram left one out. "(5)" and "244." belong to different lists."""
    before = {}
    for style, n in MARK.findall(wording):
        n = int(n)
        if style in before and n > before[style] + 1: return f"after item {before[style]} comes item {n}"
        before[style] = n
    return ""
def ordered_range(where):
    """'paragraphs 44-47' -> [44, 45, 46, 47]: each of them must stand in the new wording."""
    m = re.search(r"\b(\d{1,3})\s*(?:-|–|to|and)\s*(\d{1,3})\b(?!\s*\()", where); a, b = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    return list(range(a, b + 1)) if m and a < b <= a + 40 else []

def old_words(order):
    """"the words 'Table DF 4' shall be substituted with ..." -> 'Table DF 4', else ""."""
    q = QUOTED.findall(text(order)); return q[0].strip(" ‘’“”\"'") if q and re.search(r"(?i)\bwords?\b", text(order)) else ""

def check_wording(order, two):
    """order: from wording.orders_of. two: Patram's two copies of the new wording. Returns (status, wording, reason).
    This says nothing about the change itself. A wording only counts when version 2, or a person, also accepts the change."""
    a, b = two; w = a["wording"] or b["wording"]; begins = [flat(t)[:40] for t in order["begins"] if len(flat(t)) >= 20]
    reason = ("Patram's copy could not be read" if a["broken"] or b["broken"] else
              "Patram found no new wording" if not w else
              "only one of the two copies found the new wording" if not a["wording"] or not b["wording"] else
              f"the wording goes on for more than {MORE_PAGES + 1} pages" if any(page_ends(c["then"]) and not c["last"] for c in two) else
              "Patram's copy has no clear end" if a["then"] is None or b["then"] is None else
              f"the two copies do not agree: {difference(a['wording'], b['wording'])}" if not same(a["wording"], b["wording"]) else
              "the copy holds more than the new wording" if ORDER.search(w) or AFTER_IT.search(w) else
              "these are the old words" if old_words(order["quote"]) and flat(w) == flat(old_words(order["quote"])) else
              f"a part seems to be missing: {gap(w)}" if gap(w) else
              "not every paragraph in the order has new wording" if any(not re.search(rf"(?m)^\W{{0,2}}{n}\b", w) for n in ordered_range(order["where"])) else
              "an earlier reading begins with other words" if begins and not any(t in flat(w) for t in begins) else
              "the order does not name this place clearly" if not order["proven"] else "")
    return (REVIEW if reason else ACCEPT), w, reason

def add_wording(result, raw, lines):
    """The result of version 2 with the new wording next to each change: change["wordings"] = [{where, order, old, status, text, alone, reason, page}].
    raw: Patram's answers for this circular. lines: its answers to the questions in wording.py."""
    done = copies(lines); changes = [dict(c, wordings=[]) for c in result["changes"]]
    for o in orders_of(raw, result["changes"]):
        two = done.get(tuple(name_of_order(o)))
        if not two: continue
        status, w, reason = check_wording(o, two)
        changes[o["change"]]["wordings"].append(dict(where=o["where"], order=o["quote"], old=old_words(o["quote"]), status=status, text=w, alone=two[0]["wording"], reason=reason, page=next((c["pages"][0] for c in two if c["pages"]), None)))
    return dict(result, changes=changes)
