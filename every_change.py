"""Version 2.1: every change has its own line in the list.

Two sentences can change the same paragraph: "Table 14 in paragraph 75(2) shall be substituted ..." and "Note (b) in paragraph 75(2) shall be substituted ...".
Version 2 took them for one change. The second one was then not in the list, and nobody was warned.
This file goes again through every sentence that Patram listed, and through the orders in its copies of the pages (version 3). A sentence without a line of its own
becomes an extra line for a person. It never accepts anything, and it changes nothing that version 2 decided. There is no AI here either.
"""
import re
from quoted_names import repaired
from undoc_check import REVIEW, action_of, flat, orders_it, places, read_json, settle, spot, text, tidy, touches
import undoc_check3 as v3

def orders(raw, copied=()):
    """Every order that Patram listed, and every order in its copies of the pages: [{where, action, quote, at, listed}]. raw, copied: its saved answers for one circular."""
    latest, found, out = {}, [], []
    for a in raw:
        if a["prompt"] in ("changes", "changes_across"): latest[a["prompt"], a["page"]] = read_json(a["answer"])
    for _, answer in sorted(latest.items()):
        found += [(text(c.get("where")), action_of(c.get("action")), text(c.get("order_line")), True) for c in (answer or {}).get("changes") or [] if isinstance(c, dict)]
    for lines in (v3.copies(repaired(copied))[0] if copied else {}).values():
        found += [("", action_of(v.group(0)), line, False) for _, line in lines for v in [v3.verb_in(line)] if v]
    for where, act, line, listed in found:
        where = settle(where, act, line); at = spot(where, line)
        if at and orders_it(line, act): out.append(dict(where=where, action=act, quote=line, at=at, listed=listed))
    return out
OWN = re.compile(r"^\W*(?:\d+(?:\.\d+)*\s*\.?\s*(?:\(\w+\)\s*)*|(?:\(\w+\)\s*)+|[a-z]{1,5}[.)]\s+)", re.I)                 # the number of the order itself: "3(2) ", "4.1 ", "(ii) ", "xxi. "
def numbers(line):
    """The numbers and parts that a sentence names, without its own number: "4.2 Note (b) in paragraph 75(2) ..." -> {"(b)", "75", "(2)"}."""
    return set(re.findall(r"\(\w{1,5}\)|\d+[a-z]?\b", OWN.sub("", tidy(line)).lower()))
def one_sentence(a, b):
    """Can these be two readings of the same sentence? A short piece, such as "shall be inserted", fits every sentence."""
    x, y = sorted((flat(a), flat(b)), key=len); return x in y or len(x) < 20 or numbers(a) == numbers(b)
def same_change(c, o):
    """Is this line of the list about this order? As in version 2, "deleted and substituted with" is one change."""
    if o["action"] == "deleted" and c["action"] == "replaced": return places(c["where"]) == places(o["where"])
    return c["action"] == o["action"] and touches(spot(c["where"], c["quote"]), o["at"]) and one_sentence(c["quote"], o["quote"]) and v3.one_order(c, o)
def named(o):
    """The place with the part that the sentence names: "Note (b), paragraph 75(2)"."""
    v = v3.verb_in(o["quote"]); part = v3.PIECE.search(o["quote"][:v.start()]) if v else None
    return f"{part[0][0].upper()}{part[0][1:]}, {o['where']}" if part and part[0].lower() not in o["where"].lower() else o["where"]

def add_lines(result, raw, copied=()):
    """The result of version 2, with an extra line for every order that has none."""
    changes = list(result["changes"])
    for o in orders(raw, copied):
        if any(same_change(c, o) for c in changes): continue
        near = any(c["action"] == o["action"] and touches(spot(c["where"], c["quote"]), o["at"]) for c in changes)
        reason = "this is another change in the same paragraph" if near else "this change was not in the list" if o["listed"] else "Patram copied this sentence, but did not list it as a change"
        changes.append(dict(status=REVIEW, where=named(o), action=o["action"], reason=reason, quote=o["quote"], ok=None))
    return dict(result, changes=changes)
