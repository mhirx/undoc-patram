"""Undoc checks for Patram 1.5: decide accept / review / abstain for every answer about an RBI circular.

There is no AI in this file. Patram reads the page; these rules decide what can be trusted.
"""
import bisect, csv, difflib, json, re, unicodedata
from collections import defaultdict
from datetime import datetime

FIELDS = ["rbi_number", "reference_number", "issue_date", "subject", "applies_to", "amends", "replaces", "start_date"]
ACCEPT, REVIEW, ABSTAIN = "accept", "review", "abstain"
MONTHS = "january february march april may june july august september october november december".split()
ORDINALS = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split()

# ---------- small helpers ----------
def text(v):
    return "; ".join(map(text, v)) if isinstance(v, list) else "" if v is None else str(v).strip()
def blank(v):
    return text(v).lower().strip(' ."') in {"", "not stated", "none", "null", "n/a", "nil"}
def flat(s):
    s = unicodedata.normalize("NFKC", text(s)).lower().replace("co-operative", "cooperative")
    return re.sub(r"[^a-z0-9]", "", s)
def dates_in(s):
    """Every date printed in a sentence, as 2026-04-27."""
    s, out = unicodedata.normalize("NFKC", text(s)).lower(), []
    found = [(y, m, d) for m, d, y in re.findall(r"([a-z]+)\s+(\d{1,2}),?\s+(\d{4})", s)]
    found += [(y, m, d) for d, m, y in re.findall(r"(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+),?\s+(\d{4})", s)]
    for y, m, d in found:
        if m in MONTHS:
            try: out.append(datetime(int(y), MONTHS.index(m) + 1, int(d)).date().isoformat())
            except ValueError: pass
    return out
def one_date(s):
    d = dates_in(s); return d[0] if d else None
KEYS = "rbi_number reference_number issue_date subject applies_to amends replaces replaces_line start_date start_line proof_line where action order_line new_text".split()
def read_loosely(a):
    """For JSON that Patram broke with quote marks inside a sentence, or that was cut off: take the text between the known keys."""
    hits, out, items, cut = list(re.finditer(r'"(' + "|".join(KEYS) + r')"\s*:\s*', a)), {}, [], False
    for n, m in enumerate(hits):
        raw = a[m.end():hits[n + 1].start() if n + 1 < len(hits) else len(a)].strip()
        if raw.startswith("["): v = re.findall(r'"([^"]*)"', raw)
        elif raw.startswith('"'):
            end = raw.rfind('"'); v = raw[1:end] if end > 0 else raw[1:]; cut |= end <= 0
        else: v = re.split(r"[,}\]]", raw)[0].strip()
        v = v.replace('\\"', '"').replace("\\n", " ") if isinstance(v, str) else v
        if m.group(1) == "where": items.append({})
        (items[-1] if items else out)[m.group(1)] = v
    if not hits: return None
    if items: out["changes"] = [c for c in items if len(c) >= 3]; cut |= len(out["changes"]) < len(items)
    if cut: out["cut"] = True
    return out
def read_json(answer):
    """Patram's answer as a dict. A bare 'null' means the page had nothing: an empty dict, not an error. None: not readable."""
    a = answer.strip()
    if a.strip("`").replace("json", "").strip() in ("null", "{}", "[]", ""): return {}
    i, k = a.find("{"), a.find("[")
    try:
        if 0 <= k < i or i < 0 <= k: return {"changes": [c for c in json.loads(a[k:a.rfind("]") + 1]) if isinstance(c, dict)]}
        d = json.loads(a[i:a.rfind("}") + 1]); return d if isinstance(d, dict) else None
    except ValueError: return read_loosely(a)
def core(title):
    """The topic of a document name, without 'RBI', 'Directions', years or 'Third Amendment'."""
    drop = r"reserve bank of india|master direction|directions?|amendment|\(?revised\)?|repeal|\(?updated as on[^)]*\)?|\b(?:19|20)\d\d\b|\b(?:" + "|".join(ORDINALS) + r")\b"
    title = re.sub(drop, "", unicodedata.normalize("NFKC", text(title)).lower().replace("co-operative", "cooperative"))
    return flat(re.sub(r"\b(bank|compan(?:y|ie)|institution|norm)s\b", r"\1", title))
def same_topic(a, b):
    a, b = core(a), core(b); return min(len(a), len(b)) >= 12 and (a in b or b in a)

# ---------- check 1: does it fit with the other circulars? ----------
class Archive:
    """Circulars already on file. Within one numbering series, dates never go backwards."""
    def __init__(self, path):
        self.series = defaultdict(list)
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["group"] == "": self.series["RBI", r["fin_year"]].append((int(r["number"]), r["issue_date"]))
                if r["department"]: self.series[r["department"], r["fin_year"]].append((int(r["dept_number"]), r["issue_date"]))
        for s in self.series.values(): s.sort()
    def problem(self, series, number, day):
        s = self.series.get(series, []); i = bisect.bisect_left(s, (number,))
        if i < len(s) and s[i][0] == number: return f"number {number} is already used by another circular"
        if i and s[i-1][1] > day: return f"dated {day}, but number {s[i-1][0]} before it is dated {s[i-1][1]}"
        if i < len(s) and s[i][1] < day: return f"dated {day}, but number {s[i][0]} after it is dated {s[i][1]}"
        return ""
def fin_year(day):
    y, m = int(day[:4]), int(day[5:7]); y -= m < 4; return f"{y}-{(y + 1) % 100:02d}"
def split_rbi(v):
    m = re.fullmatch(r"RBI/(?:([A-Za-z]+)/)?(20\d\d)-(?:20)?(\d\d)/(\d+)", re.sub(r"\s", "", text(v)))
    return ((m.group(1) or "").upper(), f"{m.group(2)}-{m.group(3)}", int(m.group(4))) if m else None
def split_ref(v):
    v = text(v); year = re.search(r"/\s*(20\d\d)-(?:20)?(\d\d)\s*$", v)
    m = re.match(r"(?:RBI/)?(?:CO\.)?([A-Za-z]{2,6})[.\s(/].*?(?:No\.?\s*|REC\.?\s*|[A-Z]\.|BC\.?\s*)?(?:S-?)?(\d+)\s*/\s*\d", v)
    return (m.group(1).upper(), int(m.group(2)), f"{year.group(1)}-{year.group(2)}" if year else None) if m else None

# ---------- check 2: does the quoted sentence really prove the start date? ----------
STARTS_NOW = re.compile(r"(?i)(?:with|from) immediate effect|on the day (?:they|these)[\w ]* are placed on|effective immediately|immediately (?:up)?on (?:its |their |the )?(?:issue|issuance)|(?:force|effect) immediately|(?:from|on) (?:the )?date of (?:its |their |the |this )?(?:issue|issuance|circular|publication)|from the date of this")
STARTS = re.compile(r"(?i)into (?:force|effect)|with effect|effective|effect from|applicable|apply from|implement|commence")
DATE = r"(?:[A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+,?\s+\d{4})"
STARTS_ON = re.compile(r"(?i)(?:into (?:force|effect)|with effect|effective|takes? effect|effect)[^.;:]{0,30}?\b(?:from|on|w\.?e\.?f\.?)\s+(?:the\s+)?(" + DATE + ")")
# The sentence must speak about the circular as a whole ("These Directions shall come into force ..."), not about a part of it,
# another law, or a footnote ("Inserted with effect from ..."). Found on 459 circulars that are not in our test.
WHOLE = re.compile(r"(?i)\b(?:these|this|the|said|above|aforesaid|revised|amended|such)\b[^.;:]{0,90}?\b(?:directions?|regulations?|guidelines?|circular|provisions?|instructions?|amendments?|framework|norms|changes|notification|scheme|modifications?|revisions?)\b"
                   r"[^.;:]{0,70}?\b(?:shall|will|comes?|are|is|becomes?|be|takes?|would)\b[^.;:]{0,160}?(?:into (?:force|effect)|effective|effect|applicable|implement)")
NOT_WHOLE = re.compile(r"(?i)\b(?:section|part|para(?:graph)?|chapter|annex(?:ure)?|clause|sub-?paragraph)s?\s+[\w().-]+\s+(?:of|in)\s+(?:the|these|this)\b|\b(?:at|in) para(?:graph)?s?\s+\d+\s+above|\b(?:inserted|amended|substituted|deleted|modified|replaced|added)\s+(?:with effect|w\.?e\.?f)"
                       r"|\b(?:months?|days?|weeks?|years?)\s+(?:from|after)\b|\bha[sd]\s+(?:come|been brought)")
def start_from(proof, value, issue=None):
    """What a quoted sentence proves about the start: (date or 'immediate', does it speak about the whole circular?) or None.
    The sentence counts, not Patram's own summary of it."""
    if blank(proof): return None
    line, claimed = text(proof), one_date(value); whole = bool(WHOLE.search(line) and not NOT_WHOLE.search(line)); said = [d for m in STARTS_ON.finditer(line) for d in dates_in(m.group(1))]
    if claimed and (claimed == said[0] if said else claimed in dates_in(line) and STARTS.search(line)): return claimed, whole
    if not claimed and len(set(said)) == 1: return said[0], whole
    year = re.search(r"(?i)(?:effect|force|effective|applicable|apply)[^.]{0,40}?(?:financial year|FY)[^0-9]{0,8}(20\d\d)", line)
    if year and not said and (not claimed or claimed == f"{year.group(1)}-04-01"): return f"{year.group(1)}-04-01", whole          # "from Financial Year 2026-27" = 1 April 2026
    if not said and (not claimed or claimed == issue) and STARTS_NOW.search(line): return "immediate", whole
    return None

ENDS = re.compile(r"(?i)supersed|supersession|repeal|withdraw|cease|rescind|replac")
DOCUMENT = re.compile(r"(?i)\b(directions?|circulars?|regulations?|guidelines?|notifications?|instructions?|framework)\b")
SHORT = dict(nbfc="non-banking financial company", ucb="urban cooperative bank", rrb="regional rural bank", sfb="small finance bank", lab="local area bank", rcb="rural cooperative bank", aifi="all india financial institution", arc="asset reconstruction company", cic="credit information company")
def full_names(s): return re.sub(r"(?i)\b(" + "|".join(SHORT) + r")s?\b", lambda m: SHORT[m.group(1).lower()], text(s))
KNOWN = "bank|company|companies|institution|dealer|person|corporation|corp|bureau|operator|provider|participant|issuer|entit"

def check(answers, archive):
    """answers: Patram's parsed answers for one circular, {"fields": [...], "header": [...], "start": [...], "start_across": [...]}, each in page order.
    All but "fields" are second readings and may be missing. Returns {field: (status, value, reason)}."""
    pages = answers["fields"]; first = pages[0] if pages and pages[0] else {}; broken = any(p is None or p.get("cut") for p in pages)
    v = {f: text(first.get(f)) for f in FIELDS[:5]}; why = defaultdict(list); out = {}
    issue, rbi, ref = one_date(v["issue_date"]), split_rbi(v["rbi_number"]), split_ref(v["reference_number"])

    for f in FIELDS[:5]:
        if blank(v[f]): why[f].append("Patram's answer could not be read" if not first else "every circular has one, but Patram found none")
    if not rbi: why["rbi_number"].append("not a valid RBI number")
    if not issue: why["issue_date"].append("not a valid date")
    again = (answers.get("header") or [None])[0]                    # a second reading of the top of page 1 must agree
    if answers.get("header"):
        for f, same in (("rbi_number", flat), ("reference_number", flat), ("issue_date", one_date)):
            if not again or same(text(again.get(f))) != same(v[f]): why[f].append("two readings of the page do not agree")
    if rbi and issue:
        bad = "year does not match the issue date" if rbi[1] != fin_year(issue) else archive.problem(("RBI", rbi[1]), rbi[2], issue) if rbi[0] == "" else ""
        if bad: why["rbi_number"].append(bad); why["issue_date"].append(bad)
    if flat(v["reference_number"]) == flat(v["rbi_number"]): why["reference_number"].append("same as the RBI number")
    elif ref and issue:
        bad = "year does not match the issue date" if ref[2] not in (None, fin_year(issue)) else archive.problem((ref[0], fin_year(issue)), ref[1], issue)
        if bad: why["reference_number"].append(bad); why["issue_date"].append(bad)
    if not re.search(KNOWN, full_names(v["applies_to"]).lower()): why["applies_to"].append("not a type of bank or company")
    for f in FIELDS[:5]: out[f] = (REVIEW, v[f], why[f][0]) if why[f] else (ACCEPT, v[f], "")

    nothing = (REVIEW, "", "the answer for one page could not be read") if broken else (ABSTAIN, "", "not stated")

    # what it amends: the circular's own title names the document, or a proven change is ordered in it
    orders = [flat(c[4]) for c in check_changes(answers.get("changes", []), answers.get("changes_across", [])) if c[0] == ACCEPT]
    listed = [[a.strip() for a in re.split(r";|\n", text(p.get("amends"))) if a.strip()] for p in pages if p and not blank(p.get("amends"))]
    # (in 459 other circulars, a circular never amends an earlier "Amendment" on its own subject, so such a name goes to a person)
    named = lambda a: DOCUMENT.search(a) and ((same_topic(a, v["subject"]) and not re.search(r"(?i)amendment", a)) or (len(core(a)) >= 12 and any(core(a) in order for order in orders)))
    good = next((l for l in listed if all(map(named, l))), None)
    out["amends"] = (ACCEPT, "; ".join(good), "the title or an ordered change names it") if good else (REVIEW, "; ".join(listed[0]), "neither the title nor an ordered change names this document") if listed else nothing

    # what it replaces: a real document, not the one it amends, and a sentence must say so
    named = [(text(p.get("replaces")), text(p.get("replaces_line"))) for p in pages if p and not blank(p.get("replaces"))]
    if named:
        r, line = named[0]
        reason = ("not the name of a document" if not DOCUMENT.search(r) else
                  "says the same document is amended and replaced" if good and flat(r) in map(flat, good) else
                  "no sentence proves it" if blank(line) or not ENDS.search(line) else
                  "the sentence says it was replaced BY this document" if re.search(r"(?i)(?:replaced|superseded) (?:by|with)", line) else "")
        out["replaces"] = (REVIEW, r, reason) if reason else (ACCEPT, r, "a sentence confirms it")
    else: out["replaces"] = nothing

    # when it starts: only believe a page whose quoted sentence really says so
    claims = [(text(p.get("start_date")), text(p.get("start_line") or p.get("proof_line"))) for p in pages + answers.get("start", []) + answers.get("start_across", []) if p]
    claims = [c for c in claims if not blank(c[0]) or not blank(c[1])]
    found = [(start_from(line, value, issue), line) for value, line in claims]; sure = {f[0] for f, _ in found if f and f[1]}; unsure = {f[0] for f, _ in found if f and not f[1]}
    if issue in sure: sure.discard("immediate")                                     # "from the date of issue" and that date are the same thing
    clash = any(f is None and dates_in(line) and re.search(r"(?i)into (?:force|effect)|with effect", line) for f, line in found)
    if len(sure) == 1 and not clash:
        s = sure.pop(); early = s != "immediate" and issue and s < issue
        out["start_date"] = (REVIEW, s, "starts before it was issued") if early else (ACCEPT, s, "the quoted sentence confirms it")
    elif sure or clash: out["start_date"] = (REVIEW, " / ".join(sorted(sure)), "Patram's date and its quoted sentence do not agree" if clash else "pages give different start dates")
    elif unsure: out["start_date"] = (REVIEW, " / ".join(sorted(unsure)), "the quoted sentence may be about only a part of the circular")
    else: out["start_date"] = nothing if broken else (ABSTAIN, "", "no sentence says when it starts")
    return out

# ---------- check 3: is each rule change really ordered by the circular? ----------
ORDERS = {"inserted": r"insert|add", "replaced": r"substitut|replac|modif|amend|revis", "deleted": r"delet|omit|remov"}
def action_of(s):
    s = text(s).lower(); return next((a for a in ("deleted", "inserted", "replaced") if re.search(ORDERS[a], s)), s)
def places(s):
    """'sub-paragraph (1) of paragraph 3' -> {'3(1)'};  'Paragraph 117 under Chapter IV' -> {'117', 'part iv'}"""
    s = re.sub(r"(?i)sub-?paragraphs?\s*\(?(\w+)\)?\s+(?:of|in|to)\s+(?:the\s+)?paragraph\s+(\d+[A-Z]?(?:\s*\(\w+\))*)", r"\2(\1)", text(s))
    s = re.sub(r"(?i)(\d+[A-Z]?(?:\s*\(\w+\))*)\s*,?\s*(?:the\s+)?sub-?paragraph\s*[\"'“”‘’(]*(\w+)\)?", r"\1(\2)", s)
    roman = r"(?i)\b(?:chapter|annex|part)[\s-]*([ivxlc]+(?:-[a-z])?)\b"; big = re.findall(roman, s); s = re.sub(roman, " ", s)
    return {"part " + b.lower() for b in big} | {re.sub(r"\s", "", n).lower() for n in re.findall(r"\d+[A-Z]?\b(?:\s*\(\w+\))*", s)}

def ordered_places(line):
    """The places named by the ordering words themselves, not by the quoted old or new wording."""
    line = re.sub(r"[\"“][^\"”]*(?:[\"”]|$)|[‘'][^’']*(?:[’']|$)", " ", text(line).replace("’s ", "s ").replace("'s ", "s "))
    spans = re.findall(r"(?i)\b(?:sub-?|new )?(?:paragraphs?|paras?|clauses?|chapters?|annex(?:ure)?s?|parts?|tables?|sections?|regulations?)\b[^,;:]{0,60}", line)
    return set().union(*map(places, spans)) if spans else set()
def ordered(where, line, act):
    """Do the ordering words name this place? '21(5)' fits an order about paragraph 21; a new 60A fits 'after paragraph 60'."""
    want, named = places(where), ordered_places(line); after = act == "inserted" and re.search(r"(?i)\bafter\b", line)
    def fits(x, y):
        if x == y or x.startswith(y + "(") or y.startswith(x + "("): return True
        a, b = re.match(r"\d+", x), re.match(r"\d+", y)
        return bool(after and a and b and 0 <= int(a.group()) - int(b.group()) <= 1)
    want = {x for x in want if x[0].isdigit()} or want                    # a chapter name is only needed when there is no paragraph number
    return bool(want) and all(any(fits(x, y) for y in named) for x in want)

def change_list(pages):
    """[(where, action, order_line)] exactly as Patram listed them."""
    return [(text(c.get("where")), text(c.get("action")), text(c.get("order_line"))) for p in pages for c in (p or {}).get("changes") or [] if isinstance(c, dict)]
def orders_it(line, act):
    """Do these words order this kind of change?"""
    return bool(not blank(line) and re.search(r"(?i)shall|stand|is being|are being|modif|insert|amend", line) and re.search(ORDERS.get(act, "$^"), line.lower()))
def spot(where, line):
    """The place of a change. Patram often puts the chapter in one box and the paragraph in the other, so look in both."""
    w = places(where); digits = {x for x in w if x[0].isdigit()}; o = {x for x in ordered_places(line) if x[0].isdigit()}
    return digits or o or w or ordered_places(line)
def touches(a, b):
    """'21' and '21(5)' are one place: a reading may be more exact than the other."""
    return any(x == y or x.startswith(y + "(") or y.startswith(x + "(") for x in a for y in b)

def check_changes(pages, across=()):
    """Every change Patram listed, on the pages and across page breaks: [(status, where, action, reason, sentence)].
    A change is accepted when a quoted sentence orders it, and the sentence names the place or two separate readings agree on it."""
    groups = []
    for view, p in enumerate(list(pages) + list(across)):
        for where, act, line in change_list([p]):
            act, at = action_of(act), spot(where, line); g = next((g for g in groups if g["act"] == act and at and touches(at, g["at"])), None)
            if not g: g = dict(act=act, at=set(), seen=[]); groups.append(g)
            g["at"] |= at; g["seen"].append((view, where, line, at))
    out = []
    for g in groups:
        act, best = g["act"], None; exact = lambda at: (max(map(len, at), default=0), -len(at))
        named = [x for x in g["seen"] if orders_it(x[2], act) and x[3] and ordered(" ".join("paragraph " + y.upper() if y[0].isdigit() else y.replace("part", "chapter") for y in x[3]), x[2], act)]
        words = [x for x in g["seen"] if orders_it(x[2], act)]; views = {x[0] for x in g["seen"] if x[3]}
        reason = "no paragraph given" if not g["at"] else "" if named or (words and len(views) > 1) else "no sentence orders this change" if not words else "only one reading gives this place"
        best = max(named or words or g["seen"], key=lambda x: exact(x[3])); where = max(g["seen"], key=lambda x: (bool({y for y in places(x[1]) if y[0].isdigit()}) or not any(y[0].isdigit() for y in g["at"]), exact(places(x[1]))))[1]
        if any(y[0].isdigit() for y in g["at"]) and not any(y[0].isdigit() for y in places(where)):
            where = ("After paragraph " if re.search(r"(?i)\bafter\b", best[2]) else "Paragraph ") + max(best[3], key=len).upper()
        if g["at"] and not places(where):                                   # "Part I of FAQs": the part is only in the sentence
            part = next((m.group(0) for x in g["seen"] for m in re.finditer(r"(?i)\b(?:chapter|annex(?:ure)?|part)[\s-]*[ivxlc]+(?:-[a-z])?\b", x[2])), ""); where = ", ".join(filter(None, (part, where)))
        out.append((REVIEW if reason else ACCEPT, where, act, reason, best[2]))
    proven = [flat(c[4]) for c in out if c[0] == ACCEPT]
    out = [c for c in out if c[0] == ACCEPT or places(c[1]) or not (len(flat(c[4])) > 20 and any(flat(c[4])[:60] in q for q in proven))]          # the rest of a sentence that began on the page before
    # "the words X shall be substituted with Y" is one replacement, not a replacement plus a deletion
    out = [c for c in out if not (c[2] == "deleted" and any(o[2] == "replaced" and places(o[1]) == places(c[1]) for o in out))]
    if any(p is None or p.get("cut") for p in pages): out.append((REVIEW, "", "", "Patram's list for one page was not complete, so changes may be missing", ""))
    return out
