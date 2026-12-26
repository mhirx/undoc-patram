"""Version 3.1: the lines of a paragraph belong together.

Patram copies a page letter by letter, and on some pages it also keeps the printed line ends. The rules of version 3 (undoc_check3.py) read line by line, so they
saw only half of an order, such as "Paragraph 9 of these Directions shall be replaced by the", and took the last word for the new text.
This file puts the lines of a paragraph together again, before those rules look at them. The rules themselves stay as they were locked. There is no AI here either.
"""
import re, statistics, time
import undoc_check3 as v3
from undoc_check import ACCEPT, REVIEW
from wording import PAGE, PAGE_LIMIT, VIEWS, WORDING_VERSION

ENDS = re.compile(r"[.:;!?][”’\"')\]]*$|[”\"]$|[:;][\s–—-]*$")                                  # the end of a sentence, a list item or a quoted text
PLACES = r"(?:sub-?)?para(?:graph)?s?|clauses?|(?:sub-?)?sections?|items?|tables?|notes?|chapters?|parts?|annex(?:ure)?s?|nos?\.?"
WANTS_MORE = re.compile(rf"(?i)\b(?:{PLACES}|and|or|to|of|in|on|for|from|under|after|before|by|with|as|the|a|an|this|that|which|words?|figures?|shall|be|is|are)$|\b(?:{PLACES}|and|or|to)\s+\d+[a-z]?(?:\s*\(\w+\))*,?$|\(\w{{1,4}}\),$")      # a line cannot end here for good
SHORT = re.compile(rf"(?i)\b(?:(?:{PLACES})\s+[a-z]|i\.\s?e|e\.\s?g|viz|nos?|rs|dr|shri|smt|sr|vs)\.$")                 # a dot that does not end a sentence: "the section C." or "i.e."
IE = re.compile(r"\W*(?:i\.\s?e|e\.\s?g)\b")
def mark(line): return None if IE.match(line) else v3.MARK.match(line) or re.match(r"\W*(\(?[ivxl]{1,8}[.)]\s*)", line)          # "(ii) " and "xxviii. ", but not "(i.e., ..."
COMPLETE = re.compile(r"(?i)\b(?:the\s+following|as\s+(?:under|below|follows)|given\s+below|namely)\W*$")       # an order may end like this, also without a colon
NUMBERED = re.compile(r"[“\"‘']?(?:[A-Z]{1,2}\.?\d+(?:\.\d+)*\.?|\d{1,3}[A-Z]{1,2}\.?)\s")                     # "B1. ", "A.1 ", "13B. " at the start of a line
ORDER = re.compile(rf"(?:(?:In|After|Before|For|Under|At)\s+(?:\w+\s+){{0,3}}|(?:(?:The|A|An)\s+)?(?:(?i:new|existing|following)\s+)?)(?i:{PLACES})\b")          # how the next order begins, after its number
OPENS = re.compile(rf"\W*(?:(?:In|After|Before|For|Under|At|To)\s+(?:\w+\s+){{0,3}}(?i:{PLACES})\b|(?:The|These|This|A|An|All|Existing|New|Consequential|(?i:{PLACES}))\s)")                   # how a new sentence of the circular begins

def unwrap(lines):
    """The lines of one copied page, with the lines of each paragraph put together."""
    small = [len(a) for a, b in zip(lines, lines[1:]) if "|" not in a + b and re.match(r"[a-z]", b) and not ENDS.search(a)]
    full = 0.8 * statistics.median(small) if len(small) > 2 else 10 ** 6                       # how long is a full line on this page? Only a page with printed line ends can tell
    out, last = [], ""
    for n, l in enumerate(lines):
        if out and goes_on(out[-1], last, lines[n:n + 4], full): out[-1] += " " + l
        else: out.append(l)
        last = l
    return short_starts(out)
def short_starts(lines):
    """A long paragraph about the start date is cut after its first sentence, because the rules only see it as the end of a new text when it is short."""
    return [p for l in lines for p in (re.split(r"(?<=[a-z\d]{2}\.) (?=[A-Z])", l, maxsplit=1) if v3.STARTS.search(l) and len(l.split()) >= 120 else [l])]
def goes_on(whole, last, ahead, full):
    """Does the next line belong to the paragraph before it? whole: that paragraph so far. last: its last printed line. ahead: the next line and the ones after it."""
    line = ahead[0]
    if "|" in last or "|" in line: return False
    if re.match(r"[a-z]", line) and not mark(line): return not re.search(r"[:;][”’\"\s–—-]*$", last)
    if ENDS.search(last) and not SHORT.search(last) or len(last) < full: return False
    if v3.verb_in(whole) and COMPLETE.search(whole): return False                               # the order is complete, so the new text begins here
    if WANTS_MORE.search(last) or len(line.split()) < 4 and re.fullmatch(r"[^()|]*[a-z]\.[”\"]?", line): return True        # also a paragraph whose last line is only "Bank."
    if v3.INTRO.search(whole): return False                                                     # a heading: "(5) Repeal of Chapter IV"
    if mark(line) or NUMBERED.match(line) or re.match(r"[“\"‘']", line): return False
    sentence = line
    for l in ahead[1:]:
        if ENDS.search(sentence): break
        sentence += " " + l
    kind = v3.kind_of(sentence) or v3.kind_of(line, ahead[1] if len(ahead) > 1 else "")
    return not kind or kind == "order" and not OPENS.match(line)

def repaired(raw):
    """Patram's answers for version 3, with the lines of every copied page put together. An answer that is an error, or that got stuck, stays as it is."""
    return [a if a["prompt"] != "page" or a["answer"].startswith("ERROR") or v3.STUCK.search(a["answer"][-2000:]) else dict(a, answer="\n".join(unwrap(v3.lines_of(a["answer"])))) for a in raw]
def doubt(order, new):
    """Three more reasons to ask a person, or "". order: the line with the order. new: the new text."""
    v = v3.verb_in(order); nxt = v3.next_marks(order)
    if not ENDS.search(order) and not COMPLETE.search(order): return "the order seems to go on after its last line"
    for l in new.split("\n")[1:]:
        m = mark(l)
        if m and re.sub(r"[\s.]", "", m[1]).lower().strip("()") in nxt and ORDER.match(l[m.end():]): return "a line in it looks like the next order"
    rest = order[v.end():] if v else ""; at = max(rest.rfind("“"), rest.rfind('"') if rest.count('"') % 2 else -1)
    if at >= 0 and "”" not in rest[at:] and not v3.flat(new).startswith(v3.flat(rest[at:])[:40]): return "the new text begins in the order itself"
    return ""
locked = v3.add_wording
def add_wording(result, raw, lines):
    """The same as in undoc_check3.py, but with the lines of every paragraph put together first."""
    out = locked(result, raw, repaired(lines))
    for w in (w for c in out["changes"] for w in c["wordings"] if w["status"] == ACCEPT):
        why = doubt(w["order"], w["text"])
        if why: w.update(status=REVIEW, reason=why)
    return out

def missing_page(orders, raw):
    """A page that Patram still has to copy, seen after the lines are put together, or None. raw: Patram's answers from wording.py."""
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
