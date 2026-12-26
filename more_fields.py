"""Version 4: five more answers about a circular. Patram reads them from the pictures of the pages, and the plain rules in undoc_check4.py decide.

department  the RBI department that issued it
act         the Act and the sections under which RBI issued it
deadline    a date or time limit by which the reader must do something
exempt      who does not have to follow it
limits      a number that it changes, when the page gives the old and the new value

Patram gets one more question about every page. It is asked again only when it is needed: about the Act when no page gave a sentence for it,
and about the numbers on a page where it found one, from a second picture of that page, so that two readings can be compared. The text inside the PDF is never read.
"""
import time
from undoc_check import blank, read_json
from wording import no_edges

MORE_VERSION = "m1"
MORE = """Read this page of an RBI circular. Return only JSON with these keys:
department, act, act_line, deadline, deadline_line, exempt, exempt_line, limits

Rules:
- department: the RBI department that issued it, exactly as printed on this page, for example at the bottom of the first page or above the signature.
- act: the Act and the section under which the Reserve Bank issues it, for example "Section 35A of the Banking Regulation Act, 1949". Take it only from a sentence such as "in exercise of the powers conferred by" or "issued under", never from an Act that is only mentioned.
- act_line: the exact sentence that says so.
- deadline: the date or the time limit by which the reader must do something, such as comply, report, submit, inform or publish, exactly as printed, for example "September 30, 2027" or "within 15 days". Not the date when the circular comes into force.
- deadline_line: the exact sentence that says so.
- exempt: the banks or companies that this circular says it does not apply to, for example after "shall not apply to" or "other than".
- exempt_line: the exact sentence that says so.
- limits: every number that this page changes, when it gives both the old and the new value, for example a limit raised from 100 per cent to 125 per cent. A list: [{"what": "", "old": "", "new": "", "line": ""}], where line is the exact sentence. Never an example or an illustration.
- Copy every value exactly as printed. If a value is not on this page, write "not stated", and an empty list for limits. Do not guess."""
ACT_AGAIN = """Read this page of an RBI circular. Does any sentence say under which Act and section the Reserve Bank issues it, for example "in exercise of the powers conferred by Section 35A of the Banking Regulation Act, 1949" or "issued under sections 10(4) and 11(1) of the Foreign Exchange Management Act, 1999"?
Return only JSON: {"act": "", "act_line": ""}

Rules:
- act_line: copy that sentence exactly.
- act: the Act and the sections in that sentence.
- If no sentence on this page says it, write "not stated" for both. Do not guess."""
LIMITS_AGAIN = """Read this page of an RBI circular. List every number that this page changes, when it gives both the old and the new value, for example a limit raised from 100 per cent to 125 per cent.
Return only JSON: {"limits": [{"what": "", "old": "", "new": "", "line": ""}]}

Rules:
- old and new: copy both numbers exactly as printed, with their units.
- line: copy the exact sentence that gives them.
- Never an example or an illustration. If the page changes no number in this way, return an empty list. Do not guess."""
LIMITS = dict(more=1200, act_again=500, limits_again=900)
FIELDS4 = ("department", "act", "deadline", "exempt", "limits")

def limits_of(answer):
    """The numbers that one answer says are changed: [{what, old, new, line}], only the ones with both values."""
    got = answer.get("limits") if isinstance(answer, dict) else None
    return [x for x in got if isinstance(x, dict) and not blank(str(x.get("old") or "")) and not blank(str(x.get("new") or ""))] if isinstance(got, list) else []

def read_more(pages, ask, say=lambda message: None):
    """Returns every raw answer: [{prompt, version, page, pages, seconds, answer}]. pages: pictures of the whole circular."""
    raw = []
    def put(prompt, n, picture, question):
        t = time.time()
        try: answer = ask(picture, question, LIMITS[prompt])
        except (RuntimeError, ValueError) as e: answer = f"ERROR {type(e).__name__}: {str(e)[:200]}"
        raw.append(dict(prompt=prompt, version=MORE_VERSION, page=n, pages=len(pages), seconds=round(time.time() - t, 1), answer=answer))
        return read_json(answer) or {}
    first = []
    for i, p in enumerate(pages, 1): say(f"five more answers, page {i} of {len(pages)}"); first.append(put("more", i, p, MORE))
    if not any(not blank(a.get("act_line")) for a in first):                       # no sentence for the Act yet: ask again, page by page
        for i, p in enumerate(pages, 1): say(f"looking for the Act, page {i} of {len(pages)}"); put("act_again", i, p, ACT_AGAIN)
    for i, a in enumerate(first, 1):                                                 # a changed number: read it again from a second picture of the same page
        if limits_of(a): say(f"reading the numbers again, page {i}"); put("limits_again", i, no_edges(pages[i - 1]), LIMITS_AGAIN)
    return raw
