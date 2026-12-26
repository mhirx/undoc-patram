"""Which version of a rule applies on a given day, and can that answer be trusted?

Built only from answers that Undoc accepted. Anything unproven, and any circular that seems to be missing, is sent to a person.
"""
import difflib, re
from collections import Counter, defaultdict
from undoc_check import ACCEPT, ORDINALS, REVIEW, core, flat, places, text
from undoc_check3 import numbers
from wording import pieces

IN_FORCE, LATER, REPLACED, CHECK, NOT_ISSUED = "in_force", "later", "replaced", "check", "not_issued"

def year_of(title): y = re.findall(r"\b20\d\d\b", title); return y[-1] if y else ""
def amendment_no(title):
    """'Third Amendment Directions' -> 3, 'Amendment Directions' -> 1, anything else -> None."""
    t = title.lower()
    if "amendment" not in t: return None
    return next((i for i, w in enumerate(ORDINALS, 1) if re.search(rf"\b{w}\b", t)), 1)
def short_name(title):
    n = amendment_no(title)
    if not n: return title
    word = "First" if n == 1 else ORDINALS[n - 1].capitalize()
    return f"{word} Amendment, {year_of(title)}".rstrip(", ") + (" (Revised)" if "revised" in title.lower() else "")
def rulebook(title):
    """'... (Commercial Banks – Capital Adequacy) Seventh Amendment Directions, 2026' -> '... (Commercial Banks – Capital Adequacy) Directions'"""
    return " ".join(re.sub(rf"(?i)\b(?:{'|'.join(ORDINALS)}|amendment)\b|\(revised\)|,?\s*\b20\d\d\b", " ", title).split())
def same_document(name, entry):
    """Is this the name of that circular?"""
    return core(name) == core(entry["title"]) and amendment_no(name) == entry["no"] and (not year_of(name) or year_of(name) == year_of(entry["title"])) and ("revised" in name.lower()) == ("revised" in entry["title"].lower())

def entry_of(d):
    f = {x["field"]: x for x in d["fields"]}; got = lambda k: f[k]["value"] if f[k]["status"] == ACCEPT else ""; orders = [flat(w["order"]) for c in d["changes"] for w in c.get("wordings", [])]
    below = lambda c: c.get("extra", False) and any(flat(c["quote"]) in o or o in flat(c["quote"]) for o in orders if o)                       # the new text of this change already stands under another line of the same circular
    start = got("start_date"); start = d["date"] if start == "immediate" else start
    e = dict(id=d.get("id", ""), number=d["number"], title=d["title"], name=short_name(d["title"]), no=amendment_no(d["title"]), issued=d["date"], start=start, proof=f["start_date"]["quote"] if start else "",
             early=bool(start and re.search(r"(?i)\bearlier\b", f["start_date"]["quote"])), why="" if start else f["start_date"]["reason"] or "not stated", person=bool(start and f["start_date"].get("person")),
             replaces=[r.strip() for r in got("replaces").split(";") if r.strip()], asks=f["replaces"]["status"] == REVIEW, changes=[dict(where=c["where"], action=c["action"], status=c["status"], wordings=c.get("wordings", []), below=below(c)) for c in d["changes"] if c["where"] or c["action"]])
    sure = all(f[k]["status"] == ACCEPT for k in ("rbi_number", "issue_date", "subject"))
    return e, [a.strip() for a in got("amends").split(";") if a.strip()], sure

def timelines(results, day, strict=False):
    """results: judged circulars (clean pages). day: '2026-12-24'. One timeline for every document that two or more circulars change.
    strict: the strict switch is on, so a circular only counts when a person has also checked what it replaces."""
    groups, names, seen, loose = defaultdict(list), {}, set(), []
    for d in results:
        if not d["number"] or d["number"] in seen: continue
        seen.add(d["number"]); e, amends, sure = entry_of(d); e["sure"] = sure
        for a in amends or [None]:
            if a is None: loose.append(e); continue
            k = core(a); groups[k].append(dict(e)); names[k] = max(names.get(k, ""), a, key=len)
    topics = Counter(core(e["title"]) for e in loose if e["no"])
    for e in loose:                                                          # the title is about a document on a timeline, or about the same one as another title, but nothing proves that it changes it
        k = core(e["title"])
        if k in groups or topics[k] > 1 and e["no"]: names.setdefault(k, rulebook(e["title"])); groups[k].append(dict(e, unplaced=True))
    out = []
    for k, items in groups.items():
        if len(items) < 2: continue
        problems = []
        for e in items:
            by = next((o for o in items if o is not e and o["issued"] <= day and any(same_document(r, e) for r in o["replaces"])), None)
            twin = next((o for o in items if o is not e and o["no"] and o["no"] == e["no"] and year_of(o["title"]) == year_of(e["title"]) and "revised" in o["title"].lower() and "revised" not in e["title"].lower() and o["issued"] <= day), None)
            e["note"] = ""
            if not e["sure"]: e["status"] = CHECK; e["note"] = "Its number, date or title needs review first"          # never place a circular that is not identified
            elif e["issued"] > day: e["status"] = NOT_ISSUED
            elif by: e["status"] = REPLACED; e["note"] = f"Replaced by {by['number']}, issued {by['issued']}"
            elif twin: e["status"] = CHECK; e["note"] = f"{twin['number']} is a revised version, but no sentence proves that it replaces this one"
            elif e.get("unplaced"): e["status"] = CHECK; e["note"] = "A person must check first which document it changes" if strict else "No proof that it changes this document"
            elif not e["start"]: e["status"] = CHECK; e["note"] = "Start date: " + e["why"]
            elif strict and e["asks"]: e["status"] = CHECK; e["note"] = "A person must check first what it replaces"
            else: e["status"] = IN_FORCE if e["start"] <= day else LATER; e["note"] = "A bank can choose to start earlier" if e["early"] else ""
        live = [e for e in items if e["status"] != NOT_ISSUED]
        if not live: continue
        years = defaultdict(set)
        for e in live:
            if e["no"]: years[year_of(e["title"])].add(e["no"])
        for y, have in sorted(years.items()):                                # amendments are numbered, so a gap means a circular is missing
            known = {e["no"] for e in items if e["no"] and year_of(e["title"]) == y}     # RBI issued the Seventh of 2026 after the Tenth: on a day in between it is not missing
            gone = [n for n in range(1, max(known) + 1) if n not in known and (n < max(have) or n - 1 in have)]
            if gone: problems.append(("The " if len(gone) == 1 else "These are missing: ") + ", ".join(("First" if n == 1 else ORDINALS[n - 1].capitalize()) for n in gone) + f" Amendment of {y}" + (" is missing" if len(gone) == 1 else ""))
        open_ = [e for e in live if e["status"] == CHECK]
        if open_: problems.append(f"{len(open_)} circular{'s need' if len(open_) > 1 else ' needs'} a person first")
        items.sort(key=lambda e: (e["status"] == NOT_ISSUED, e["start"] or "9999", e["issued"]))
        out.append(dict(document=names[k], day=day, trusted=not problems, problems=problems, counts={s: sum(e["status"] == s for e in items) for s in (IN_FORCE, LATER, REPLACED, CHECK, NOT_ISSUED)}, circulars=items, paragraphs=paragraphs(items)))
    return sorted(out, key=lambda t: -len(t["circulars"]))

def spot_name(where):
    """('243 to 249', 'Paragraphs 243 to 249'), ('85(2)', 'Paragraph 85(2)'), ('part iii', 'Annex III') or None."""
    m = re.search(r"\b(\d+[A-Z]?)\s*(to|and|-|–)\s*(\d+[A-Z]?)\b", where)
    if m: k = f"{m.group(1)} {'and' if m.group(2) == 'and' else 'to'} {m.group(3)}"; return k, "Paragraphs " + k
    at = places(where)
    if not at: return None
    k = max(at, key=lambda x: (x[0].isdigit(), "(" in x, len(x)))
    if k[0].isdigit(): return k, "Paragraph " + re.sub(r"^\d+[a-z]?", lambda n: n.group(0).upper(), k)
    m = re.search(r"(?i)\b(chapter|annex(?:ure)?|part)[\s-]*" + re.escape(k[5:]) + r"\b", where); return k, (m.group(1).capitalize() if m else "Part") + " " + k[5:].upper()

def changed_words(old, new):
    """The new text in pieces, with the words that were taken out and put in: [["same", "a risk weight of"], ["old", "100"], ["new", "125"]]."""
    a, b, out = old.split(), re.findall(r"\S+\s*", new), []; key = lambda w: (flat(w) or w.strip(), *numbers(w)); joined = lambda words: "".join(words).rstrip(" ")          # the new text keeps its lines
    for kind, i, k, j, l in difflib.SequenceMatcher(None, [key(w) for w in a], [key(w) for w in b], autojunk=False).get_opcodes():
        out += [["same", joined(b[j:l])]] if kind == "equal" else [[n, w] for n, w in (("old", " ".join(a[i:k])), ("new", joined(b[j:l]))) if w]
    return out
def part(w): return pieces(dict(where=w["where"], quote=w["order"]))                       # "note (b)" or "Table 16" in a paragraph, empty for all of it
def with_older(e, spot, wording, items):
    """The wording, next to what an earlier circular said at the same place. Only when Undoc accepted both."""
    older = None
    for o in sorted(items, key=lambda o: o["issued"]) if wording["status"] == ACCEPT else []:
        if o["issued"] >= e["issued"] or o["status"] in (CHECK, NOT_ISSUED): continue
        for c in o["changes"]:
            at = spot_name(c["where"]) if c["status"] == ACCEPT else None
            for w in c["wordings"] if at and at[0] == spot else []:
                if w["status"] == ACCEPT and part(w) == part(wording): older = (o["name"], w["text"])
    return dict(wording, before=older[0], changed=changed_words(older[1], wording["text"])) if older else wording

def paragraphs(items):
    """For every paragraph that was changed: the version that applies on that day, and the next one, each with its exact words if Patram copied them.
    "all_now" and "all_next" hold every change that counts: one circular can change Table 16 and note (b) of the same paragraph, and then both apply."""
    rows = {}; parts = lambda c: pieces(dict(where=c["where"], quote=" ".join(w["order"] for w in c["wordings"])))
    for e in items:
        if e["status"] not in (IN_FORCE, LATER, CHECK): continue
        for c in e["changes"]:
            spot = spot_name(c["where"]) if c["status"] == ACCEPT and not c.get("below") else None
            if not spot: continue
            r = rows.setdefault(spot[0], dict(place=spot[1], now=None, next=None, check=False, all_now=[], all_next=[])); mine = parts(c); v = dict(parts=mine, id=e["id"], number=e["number"], name=e["name"], action=c["action"], start=e["start"], copied=any(k["wordings"] for k in e["changes"]), wordings=[with_older(e, spot[0], w, items) for w in c["wordings"]])
            if e["status"] == CHECK: r["check"] = True
            elif e["status"] == IN_FORCE:                                      # items are in order of start date, so the last one wins, but only over the same part
                r["now"] = v; r["all_now"] = [o for o in r["all_now"] if o["number"] == v["number"] or mine and o["parts"] != mine] + [v]
            else: r["next"] = r["next"] or v; r["all_next"].append(v)
    for r in rows.values():
        for v in r["all_now"] + r["all_next"]: v.pop("parts", None)
    return [r for _, r in sorted(rows.items(), key=lambda x: (0, int(re.match(r"\d+", x[0]).group()), x[0]) if x[0][0].isdigit() else (1, 0, x[0]))]
