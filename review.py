"""A person settles what Undoc sent to review: confirms the answer, or gives the right one.

Undoc's own verdicts and score never change. A person's answers are kept next to them and counted apart.
Each answer belongs to exactly what the person saw: if Undoc shows something else later, it is in review again.
"""
import re
from collections import Counter
from datetime import date
from evaluate import correct
from undoc_check import ABSTAIN, ACCEPT, FIELDS, MONTHS, REVIEW, action_of, blank, one_date, places, read_json, text

ACTIONS = ("inserted", "replaced", "deleted")
def name_of(x): return x.get("field", "change")
def shown(x): return x["value"] if "field" in x else [x["where"], x["action"], x["quote"]]

def tidy(name, answer):
    """A person's answer in the form that Undoc uses. "" means the circular does not say, None that it is not a rule change. ValueError: it cannot be used."""
    words = lambda s: " ".join(str(s).split())
    if name == "change":
        if answer is None: return None
        if not isinstance(answer, dict) or not isinstance(answer.get("where"), str) or blank(answer["where"]) or len(answer["where"]) > 300: raise ValueError("Write where the change is, such as Paragraph 12(3).")
        if answer.get("action") not in ACTIONS: raise ValueError("Choose inserted, replaced or deleted.")
        return dict(where=words(answer["where"]), action=answer["action"])
    if name not in FIELDS or not isinstance(answer, str) or len(answer) > 3000: raise ValueError("This answer cannot be used.")
    a = "; ".join(filter(None, map(words, re.split(r"[;\n]", answer)))) if name in ("amends", "replaces") else words(answer)
    if blank(a): return ""
    if name == "start_date" and a.lower() in ("immediate", "immediately"): return "immediate"
    if name == "start_date" or name == "issue_date" and not one_date(a):
        try: d = date.fromisoformat(a)
        except ValueError: raise ValueError("Choose a date.") from None
        return d.isoformat() if name == "start_date" else f"{d.day} {MONTHS[d.month - 1].capitalize()} {d.year}"
    return a

def offers(x):
    """What a person can confirm with one click: Undoc's answer, or one of the dates when the pages do not agree."""
    out = []
    for a in [dict(where=x["where"], action=x["action"])] if "field" not in x else x["value"].split(" / ") if x["field"] == "start_date" else [x["value"]]:
        try: out.append(tidy(name_of(x), a))
        except ValueError: pass
    return [a for a in out if a]

def look_up(result, raw):
    """Adds the pages on which Patram read each answer, so that a person can find it in the PDF: [first, last]."""
    seen = []
    for a in raw:
        d = read_json(a["answer"])
        if not d: continue
        parts = [d] + [c for c in (d.get("changes") if isinstance(d.get("changes"), list) else []) if isinstance(c, dict)]
        seen.append(([a["page"], a["page"] + 1] if a["prompt"].endswith("across") else [a["page"]] * 2, {text(v) for c in parts for k, v in c.items() if k != "changes"}))
    for x in result["fields"] + result["changes"]:
        x["page"] = next((pages for w in (x["quote"], x.get("value"), x.get("where")) if not blank(w) for pages, words in seen if text(w) in words), None)
    return result

def merge(result, said, key=None, rows=()):
    """Undoc's result, with a person's answers next to it. A settled answer gets "person": {answer, kind, ok}; an open one gets what can be confirmed.
    said: the person's answers for this circular. key, rows: its line in the answer key and its rule changes there. With them, "ok" says if the person is right."""
    def add(x, right):
        if x["status"] != REVIEW: return x
        p = next((p for p in said if p["item"] == name_of(x) and p["shown"] == shown(x)), None); can = offers(x)
        if not p: return dict(x, shown=shown(x), offers=can)
        a = p["answer"]; kind = "removed" if a is None else "confirmed" if a in can or a == "" and blank(x["value"]) else "corrected"
        return dict(x, shown=shown(x), offers=can, person=dict(answer=a, kind=kind, ok=right(x, a, kind), at=p.get("at", "")))
    def change_right(c, a, kind):
        if c["ok"] is None or kind == "confirmed" or c.get("again"): return c["ok"]         # "again": the same right change stands twice in the list, so taking one out is right too
        if c["where"] or c["action"]: return not c["ok"]                                    # taking out a wrong change is right, taking out a right one is wrong
        return not result["change_score"]["missed"]                                        # "changes may be missing": right when none is missing
    fields = [add(x, lambda x, a, kind: correct(x["field"], key, a) if key else None) for x in result["fields"]]
    changes = [add(c, change_right) for c in result["changes"]]; kind = lambda c: c.get("person", {}).get("kind")
    if result.get("change_score") and any(kind(c) == "corrected" for c in changes):          # a corrected change is right if it is in the key and no other change in the list is that one (as in evaluate.py)
        left = [([places(w) for w in [r["where"]] + r["where_also_ok"].split(";") if w.strip()], r["action"]) for r in rows if r["change_no"] != "0"]
        def take(where, action):
            hit = next((w for w in left if action_of(action) == w[1] and any(o <= places(where) and len(places(where) - o) <= 2 for o in w[0])), None)
            left[:] = [w for w in left if w is not hit]; return hit is not None
        for c in changes:
            if c["ok"] and kind(c) not in ("corrected", "removed"): take(c["where"], c["action"])
        for c in changes:
            if kind(c) == "corrected": c["person"]["ok"] = take(**c["person"]["answer"])
    v = {x["field"]: x["person"]["answer"] if "person" in x else x["value"] for x in fields}
    return dict(result, fields=fields, changes=changes, number=v["rbi_number"], title=v["subject"], date=one_date(v["issue_date"]) or "")

def settled(result):
    """The final answers: Undoc's own, and a person's in place of what was in review. The timeline is made from these."""
    def field(x):
        if "person" not in x: return x
        a = x["person"]["answer"]; return dict(x, value=a, status=ACCEPT if a else ABSTAIN, reason="", quote=x["quote"] if x["person"]["kind"] == "confirmed" else "")
    change = lambda c: dict(c, **c["person"]["answer"], status=ACCEPT, reason="") if "person" in c else c
    return dict(result, fields=[field(x) for x in result["fields"]], changes=[change(c) for c in result["changes"] if c.get("person", {}).get("kind") != "removed"])

def tally(docs):
    """What a person settled, counted like evaluate.evaluation: per page condition and per question, right, wrong and still open."""
    out, names = {}, ("right", "wrong", "open")
    state = lambda x: "open" if "person" not in x else {True: "right", False: "wrong"}.get(x["person"]["ok"], "unscored")
    for d in docs:
        if not d.get("scored"): continue
        e = out.setdefault(d["variant"], dict(fields={f: Counter() for f in FIELDS}, changes=Counter()))
        for x in d["fields"]:
            if x["alone_ok"] is not None and x["status"] == REVIEW: e["fields"][x["field"]][state(x)] += 1
        for c in d["changes"] if d["change_score"] else []:
            if c["status"] == REVIEW: e["changes"][state(c)] += 1
    return {v: dict(fields={f: {n: c[n] for n in names} for f, c in e["fields"].items()}, total={n: sum(c[n] for c in e["fields"].values()) for n in names},
                    changes={n: e["changes"][n] for n in names}) for v, e in out.items()}
