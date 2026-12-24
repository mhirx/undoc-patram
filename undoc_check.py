"""Undoc checks for Patram 1.5: decide accept / review / abstain for every answer about an RBI circular.

There is no AI in this file. Patram reads the page; these rules decide what can be trusted.
This is version 2. Version 1 gave the first result on the 28 test circulars and is kept in undoc_check_v1.py. LOCKED.md says what changed and why.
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
READER = re.compile(r"(?i)reserve bank of india\s*[(\[]\s*([^()\[\]]{4,70}?)\s*[-–—:]\s")                # "Reserve Bank of India (Commercial Banks - ..."
def kinds(s): return {w.rstrip("s") for w in re.findall(r"[a-z]+", full_names(s).lower().replace("co-operative", "cooperative").replace("companies", "company"))} - {"all", "the", "and", "of", "in", "a"}
def wrong_reader(v):
    """Does "who must follow it" disagree with the rest of page 1? Both rules hold in the 459 other circulars."""
    named = READER.search(v["subject"]); named = named.group(1) if named else ""; a, b = kinds(named), kinds(v["applies_to"])
    if re.search(KNOWN, full_names(named).lower()) and not (a <= b or b <= a): return "the title names a different reader"
    if re.search(r"(?i)A\.?\s?P\.?\s*\(\s*DIR", v["reference_number"]) and not re.match(r"(?i)\W*(?:to\b\W*)?all\b", v["applies_to"]): return "these circulars are addressed to 'All ...', so this may come from the text below"
    return ""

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
    elif wrong_reader(v): why["applies_to"].append(wrong_reader(v))
    for f in FIELDS[:5]: out[f] = (REVIEW, v[f], why[f][0]) if why[f] else (ACCEPT, v[f], "")

    nothing = (REVIEW, "", "the answer for one page could not be read") if broken else (ABSTAIN, "", "not stated")

    # what it amends: the circular calls itself an "Amendment" of that document, or a proven change is ordered in it
    # (of 459 other circulars, 293 have a title that amends, and all 293 say "Amendment". Other titles often share their words with a document that is only mentioned)
    repeals = bool(re.search(r"(?i)\brepeal", v["subject"])); amending = bool(re.search(r"(?i)\bamendments?\b", v["subject"])) and not repeals
    orders = [flat(c[4]) for c in check_changes(answers.get("changes", []), answers.get("changes_across", [])) if c[0] == ACCEPT]
    listed = [[a.strip() for a in re.split(r";|\n", text(p.get("amends"))) if a.strip()] for p in pages if p and not blank(p.get("amends"))]
    # (in 459 other circulars, a circular never amends an earlier "Amendment" on its own subject, so such a name goes to a person)
    named = lambda a: DOCUMENT.search(a) and ((amending and same_topic(a, v["subject"]) and not re.search(r"(?i)amendment", a)) or (len(core(a)) >= 12 and any(core(a) in order for order in orders)))
    good = next((l for l in listed if all(map(named, l))), None)
    if good: out["amends"] = (ACCEPT, "; ".join(good), "the title or an ordered change names it")
    elif listed and repeals and all(same_topic(a, v["subject"]) for l in listed for a in l): out["amends"] = (ABSTAIN, "", "the title says it repeals this document, so it does not change it")
    else: out["amends"] = (REVIEW, "; ".join(listed[0]), "neither the title nor an ordered change says that it changes this document") if listed else nothing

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

# --- which places does an ordering sentence change? The sentence decides, not Patram's own summary of it. (Built on the order sentences of 459 other circulars) ---
NUMBER = (r"\d+(?:[A-Z]?\.\d+)*(?:[A-Z]|\s[A-Z](?=\s*(?:to|through|and|,|-|–)\s*\d))?\b(?:\s*\.?\s*\(\w+\))*"             # 21, 13B, 4.2, 7A.4, 10(2)(iii), 115.(1)
          r"(?!\s*(?:%|per\s?cent|(?:days?|months?|years?|crores?|lakhs?)\b|(?:" + "|".join(MONTHS) + r")\s+\d))")             # but not the 10 in "in paragraph 5, 10 per cent"
PART = r"\(\w+\)(?:\s*\(\w+\))*"                                                                                         # (9), (2)(i)
PARA = r"(?:sub-?\s?){0,3}(?:paragra\w+|paras?|clauses?|regulations?)"                                                            # RBI also prints "paragragh"
CHAPTER = r"(?:chapter|annex(?:ure)?|appendix|schedule|part)[\s–-]*(?:[ivxlc]+(?:-?[a-z])?|\d+[a-z]?|(?-i:[A-Z]))\b"                        # Chapter VII-A, Annex 2, Part B
JOIN = r"\s*(?:,|&|-|–|\band\b|\bor\b|\bto\b|\bthrough\b)\s*(?:and\s+)?"
GLUE = JOIN + r"(?:(?:sub-?\s?){0,3}(?:paragra\w+|paras?)\s+)?"
def listing(words, one): return re.compile(rf"(?i)\b{words}\s*(?:nos?\b\.?|numbers?\b)?\s*[-–.:]?\s*((?:{one})(?:{GLUE}(?:{one}))*)")
FULL, SHORTER = listing(PARA, NUMBER), listing(r"(?:sub-?\s?){0,3}(?:paragra\w+|paras?|clauses?|items?|definitions?)", PART)    # "paragraphs 16 and 17", "sub-paras (2) and (7)"
AFTER = re.compile(rf"(?i)\b(after|before)\s+(?:the\s+)?(?:existing\s+|said\s+|new\s+)*{PARA}\s*({NUMBER}|{PART})")
AFTER_PART = re.compile(rf"(?i)\b(after|before)\s+(?:the\s+)?(?:existing\s+)?({CHAPTER})")
WITHIN = re.compile(rf"(?i)\b{PARA}\s*({PART})\s+(?:of|in|to|under)\s+(?:the\s+)?{PARA}\s*({NUMBER}|{PART})")                  # "sub-clause (g) of clause (i) of paragraph 2" is 2(i)(g)
AROUND = re.compile(rf"(?i)\b(?:in|of|to|from|under|within|for)\s+(?:the\s+)?(?:said\s+|existing\s+)*(?:{PARA}\s*{NUMBER}(?:{JOIN}{NUMBER})*|{CHAPTER})")      # "the words ... in paragraph 28", "Part B of Chapter IV"
MENTION = re.compile(rf"(?i)\b(?:(?:specified|referred|mentioned|given|covered|prescribed|defined|provided|set out|laid down|described|contained|stipulated)\s+(?:to\s+)?(?:in|at)|in terms of|as per|in accordance with|according to|subject to)"
                     rf"\s+(?:the\s+)?(?:{PARA}\s*{NUMBER}(?:{GLUE}{NUMBER})*|{CHAPTER})|\bas\s+(?:last\s+)?(?:amended|modified|revised|updated)\b[^,;()]*")
HEADING = re.compile(r"(?<![\w.(])[A-Z](?:\.\s?)?\d+(?:\.\d+)*\b")                                                        # "Section B.2" is a heading, not paragraph 2
QUOTED = re.compile(r"[\"“][^\"”]*(?:[\"”]|$)|(?:‘|(?<!\w)')[^’']*(?:[’']|$)")
EXCEPT = re.compile(r"(?i)\b(?:except|excluding|other than|barring)\b")
VERB = re.compile(r"(?i)\b(?:re-?)?(?:insert(?:ed|s|ing)?|add(?:ed|s|ing)?|substitut(?:e|ed|es|ing)|replac(?:e|ed|es|ing)|modif(?:y|ied|ies|ying)|amend(?:ed|s|ing)?|revis(?:e|ed|es|ing)|delet(?:e|ed|es|ing)|omit(?:ted|s|ting)?|remov(?:e|ed|es|ing))\b(?!-)")

def tidy(line):
    """The ordering words only: no quoted wording and no headings, and 'sub-paragraph (1) of paragraph 3' written as 'paragraph 3(1)'."""
    line = QUOTED.sub(" ", re.sub(r"\s+", " ", text(line))[:2000].replace("’s ", "s ").replace("'s ", "s "))                       # Patram can repeat itself without end; no order is that long
    line = re.sub(r"(?i)\b(sub-?\s?(?:paragraph|para)s?)\s+(\d+[A-Z]?)\b(?!\s*[(.]\s*\w)", r"\1 (\2)", line)                    # "sub-paragraph 13" is not paragraph 13
    for _ in range(3): line = WITHIN.sub(r"paragraph \2\1", line)
    return re.sub(r"\s+", " ", HEADING.sub(" ", line))
def order_words(line, act):
    """(the words that order this kind of change, the whole sentence). '... shall be substituted | and new paragraphs 13A and 13B shall be added' orders two things."""
    line = MENTION.sub(" ", tidy(line)); pieces, start = [], 0
    for v in VERB.finditer(line): pieces.append([action_of(v.group(0)), line[start:v.end()]]); start = v.end()
    if pieces: pieces[-1][1] += line[start:]
    return " ".join(w for a, w in pieces if a == act), line
def compact(n): return re.sub(r"\s|\.(?=\s*\()", "", n)
def capital(n): return re.sub(r"(?<=\d)[a-z]", lambda m: m.group(0).upper(), n)                                          # 3a(6) is printed as 3A(6)
def inside(a, b): return bool(b) and a.startswith(b + "(")                                                               # 21(5) is inside 21
def outer(found): return [n for n in dict.fromkeys(found) if not any(inside(o, n) for o in found)]                       # "In paragraph 5, sub-paragraph 5(6)" is about 5(6)
def items(pattern, one, line):
    """Every number in the lists that follow the word 'paragraph', with 'to' when it closes a range: [('', '16'), ('', '20'), ('to', '22')]."""
    return [("to" if re.search(r"(?i)\bto\b|through|-|–", m.group(1) or "") else "", compact(m.group(2))) for l in pattern.finditer(line) for m in re.finditer(rf"({GLUE})?({one})", l.group(1), re.I)]
def between(a, b):
    """The numbers inside a range: 20 to 23 -> 21, 22;  16a to 16d -> 16b, 16c;  5(i) to 5(iv) -> 5(ii), 5(iii)"""
    x, y = (re.fullmatch(r"(.*?)(\d+|[a-z]+)(\)?)", n) for n in (a, b)); roman = "i ii iii iv v vi vii viii ix x xi xii xiii xiv xv".split()
    if not (x and y and x.group(1) == y.group(1) and x.group(3) == y.group(3)): return []
    p, q = x.group(2), y.group(2); row = roman if x.group(3) and p in roman and q in roman else [str(i) for i in range(int(p), int(q) + 1)][:60] if p.isdigit() and q.isdigit() else list("abcdefghijklmnopqrstuvwxyz")
    return [x.group(1) + n + x.group(3) for n in row[row.index(p) + 1:row.index(q)]] if p in row and q in row else []
def filled(found):
    """The numbers in lower case, with the ones inside a range added."""
    out = []
    for glue, n in found: out += (between(out[-1], n.lower()) if glue and out else []) + [n.lower()]
    return out
def read_order(line, act):
    """The numbers a sentence changes, and the one it only names as 'after ...' or 'before ...'. A sub-paragraph without its paragraph becomes '?(14)'."""
    mine, line = order_words(line, act)
    for words in (mine, line):                                                                                           # first the words that order this kind of change, else the whole sentence
        after, rest = AFTER.search(words), AFTER.sub(" ", words); near = compact(after.group(2)).lower() if after and act == "inserted" else ""
        named = items(FULL, NUMBER, rest); rest = AROUND.sub(" ", rest) if act == "deleted" else rest; full, short = items(FULL, NUMBER, rest), items(SHORTER, PART, rest)
        if after or named or short: break
    base = outer(filled(named or items(FULL, NUMBER, AFTER.sub(" ", line))))
    base = base[0] if len(base) == 1 else near[:near.rfind("(")] if not base and re.match(r"\d.*\(", near) else "?"             # "In paragraph 15, sub-paras (2) and (7)" is 15(2) and 15(7)
    return [(glue, capital(base) + p) for glue, p in short] if short else full, base + near if near.startswith("(") else near, after
def order_of(line, act):
    """What a sentence orders: (the places it changes, the same in words, the paragraph it only names as 'after ...').
    'A new paragraph 12(10) shall be inserted after paragraph 12(9)' -> (['12(10)'], 'Paragraph 12(10)', '12(9)')"""
    full, near, after = read_order(line, act); named = [n for n in outer(filled(full)) if not inside(near, n)]; shown = [(g, n) for g, n in full if n.lower() in named]
    words = "".join((" to " if g and i else ", " if i else "") + n for i, (g, n) in enumerate(shown))
    return named, ("Paragraphs " if len(shown) > 1 else "Paragraph ") + words if named else f"{after.group(1).capitalize()} paragraph {capital(near)}" if near else "", near
def digits(where):
    """The paragraph numbers in Patram's 'where': 'paragraph 21, the sub-paragraph 5' -> {'21'}"""
    for w in (text(where), "paragraph " + text(where)):
        full, near, _ = read_order(w, "inserted"); found = set(outer([n.lower() for _, n in full if n[0] != "?"])) or {near} - {""}
        if found and "?" not in "".join(found): return found
    return set()
def chapters(s):
    """The chapters, annexes, parts and tables in a text: 'Chapter VII-A' -> {'chapter viia'}, 'Annexure 2' -> {'annex 2'}"""
    return {re.sub(r"(?i)^annexure", "annex", re.sub(r"[\s–-]+", " ", m.group(0), count=1)).replace("-", "").lower() for m in re.finditer(rf"(?i)\b(?:{CHAPTER}|table[\s–-]*\d+)", tidy(s))}
def follows(x, near):
    """Can x be the number of something inserted right after near? 60 -> 60A or 61, 12(9) -> 12(10) or 12(9A)."""
    a, b = (re.fullmatch(r"(.*?)(\d+)([a-z]?)(\)?)", n) for n in (x, near))
    return bool(a and b and a.group(1) == b.group(1) and a.group(4) == b.group(4) and ((a.group(2) == b.group(2) and a.group(3) > b.group(3)) or int(a.group(2)) == int(b.group(2)) + 1))
def ordered(at, line, act):
    """Does the sentence order this kind of change at these places? '21(5)' fits a change to paragraph 21, but not its deletion."""
    (named, _, near), (mine, line) = order_of(line, act), order_words(line, act)
    if not any(x[0].isdigit() for x in at): return bool(at) and at <= chapters(AROUND.sub(" ", mine) if act == "deleted" else line)
    return all(any(x == y or inside(x, y) and act != "deleted" for y in named) or (not named and near and (x == near or follows(x, near))) for x in at)
def against(at, line, act):
    """Why the sentence speaks against this place, even when two readings agree on it, or "". '5(14)' can be 'sub-paragraph (14)', but 'paragraph 14' cannot."""
    named, _, near = order_of(line, act); said = named or [near] * bool(near); other = "the sentence names a different place"
    if not any(x[0].isdigit() for x in at): return other if said or chapters(line) and not at <= chapters(order_words(line, act)[1]) else ""
    def fits(x, y):
        if y[0] == "?": y = x.split("(")[0] + y[1:] if "(" in x else ""
        return bool(y) and (x == y or inside(x, y) or inside(y, x) or not named and follows(x, y))
    if said: return "" if all(any(fits(x, y) for y in said) for x in at) else other
    own = re.match(r"\W*(\d+)\)?((?:\s*\(\w+\))*)", text(line)); own = compact(own.group(1) + own.group(2)).lower() if own else ""      # "3(2) The following shall be inserted" is order 3(2), not paragraph 3(2)
    return "this is the number of the order, not of a paragraph that it changes" if any(own and (x == own or inside(own, x) or own.endswith(f"({x})")) for x in at) else ""
def settle(where, act, line):
    """The place of a change in the words of the sentence, when Patram names only the chapter, the paragraph around it, or the paragraph before it."""
    (named, words, near), at, line, own = order_of(line, act), digits(where), tidy(line), AFTER_PART.sub(" ", AROUND.sub(" ", order_words(line, act)[0])); part = AFTER_PART.search(line)
    if not at and chapters(where) and chapters(where) <= chapters(own):                                                  # "Chapter III and para 8 shall be substituted" changes Chapter III itself, "Table 2 under paragraph 9 ..." is in paragraph 9
        return where if FULL.search(own) or not named else f"{where}, {words[0].lower()}{words[1:]}"
    known = "?" not in "".join(named) + near and not re.search(r"(?i)\b(?:annex|appendix|schedule)", where + " " + line)         # paragraph numbers start again in an annex
    if known and words and all(x == near or any(inside(n, x) for n in named or [near]) for x in at): return words
    if act == "inserted" and part and not at and chapters(where) <= chapters(part.group(2)): return f"{part.group(1).capitalize()} {part.group(2)}"
    return where

def change_list(pages):
    """[(where, action, order_line)] exactly as Patram listed them."""
    return [(text(c.get("where")), text(c.get("action")), text(c.get("order_line"))) for p in pages for c in (p or {}).get("changes") or [] if isinstance(c, dict)]
def orders_it(line, act):
    """Do these words order this kind of change?"""
    return bool(not blank(line) and len(line) < 2000 and re.search(r"(?i)shall|stand|is being|are being|modif|insert|amend", line) and act in {action_of(v.group(0)) for v in VERB.finditer(line)})
def spot(where, line):
    """The place of a change: a paragraph number if there is one, else the chapter, also when Patram put it in the other box."""
    return digits(where) or chapters(AROUND.sub(" ", where)) or chapters(where) or chapters(line)
def touches(a, b):
    """'21' and '21(5)' are one place: a reading may be more exact than the other."""
    return any(x == y or x.startswith(y + "(") or y.startswith(x + "(") for x in a for y in b)

def check_changes(pages, across=()):
    """Every change Patram listed, on the pages and across page breaks: [(status, where, action, reason, sentence)].
    A change is accepted when a quoted sentence orders it, and the sentence names the place or two separate readings agree on it."""
    groups = []
    for view, p in enumerate(list(pages) + list(across)):
        for where, act, line in change_list([p]):
            act = action_of(act); where = settle(where, act, line); at = spot(where, line); g = next((g for g in groups if g["act"] == act and at and touches(at, g["at"])), None)
            if not g: g = dict(act=act, at=set(), seen=[]); groups.append(g)
            g["at"] |= at; g["seen"].append((view, where, line, at))
    out = []
    for g in groups:
        act, best = g["act"], None; exact = lambda at: (max(map(len, at), default=0), -len(at))
        named = [x for x in g["seen"] if orders_it(x[2], act) and x[3] and ordered(x[3], x[2], act)]
        words = [x for x in g["seen"] if orders_it(x[2], act)]; views = {x[0] for x in g["seen"] if x[3]}
        reason = ("no paragraph given" if not g["at"] else
                  "the sentence names exceptions" if any(EXCEPT.search(tidy(x[2])) for x in words) else
                  "" if named else
                  "no sentence orders this change" if not words else
                  "the sentence does not say that this place itself is deleted" if act == "deleted" else
                  next(filter(None, (against(x[3], x[2], act) for x in words)), "") or ("" if len(views) > 1 else "only one reading gives this place"))
        best = max(named or words or g["seen"], key=lambda x: (bool(digits(x[1])) or not any(y[0].isdigit() for y in g["at"]), exact(x[3]))); where = best[1]
        if g["at"] and not digits(where) and not chapters(where):                                   # "Part I of FAQs": the part is only in the sentence
            part = next((m.group(0) for x in g["seen"] for m in re.finditer(r"(?i)\b(?:chapter|annex(?:ure)?|part)[\s-]*[ivxlc]+(?:-[a-z])?\b", x[2])), ""); where = ", ".join(filter(None, (part, where)))
        out.append((REVIEW if reason else ACCEPT, where, act, reason, best[2]))
    proven = [flat(c[4]) for c in out if c[0] == ACCEPT]
    out = [c for c in out if c[0] == ACCEPT or places(c[1]) or not (len(flat(c[4])) > 20 and any(flat(c[4])[:60] in q for q in proven))]          # the rest of a sentence that began on the page before
    # "the words X shall be substituted with Y" is one replacement, not a replacement plus a deletion
    out = [c for c in out if not (c[2] == "deleted" and any(o[2] == "replaced" and places(o[1]) == places(c[1]) for o in out))]
    if any(p is None or p.get("cut") for p in pages): out.append((REVIEW, "", "", "Patram's list for one page was not complete, so changes may be missing", ""))
    return out
