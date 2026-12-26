"""Version 4: the plain rules for the five more answers that more_fields.py asks Patram. No AI here.

department  it must fit the letters in the reference number or in the RBI number, such as DOR or DPSS
act         a quoted sentence must say that RBI issues the circular under it ("in exercise of the powers conferred by"), and the Act must be in a fixed list, with its year
deadline    a quoted sentence must give that date or time limit and say that the reader must do something by then. Not the start date, and not an example
exempt      a quoted sentence must say that the circular does not apply to them, and they must be a kind of bank or company
limits      the quoted sentence must give both numbers and say that one replaces the other, and a second reading from another picture must give the same numbers

Written with the 459 other circulars and the 9 practice circulars, never with the 28 test circulars or the 12 new ones.
"""
import json, re, unicodedata
from undoc_check import ABSTAIN, ACCEPT, REVIEW, KNOWN, STARTS_ON, blank, dates_in, flat, full_names, kinds, text

# ---------- reading Patram's answers ----------
KEYS4 = ("department", "act", "act_line", "deadline", "deadline_line", "exempt", "exempt_line")
def read4(answer):
    """One answer as a dict. Broken JSON is read key by key, so one bad comma does not lose the page."""
    a = text(answer)
    if a.startswith("ERROR"): return None
    i = a.find("{")
    try: d = json.loads(a[i:a.rfind("}") + 1]) if i >= 0 else None
    except ValueError: d = None
    if isinstance(d, dict): return d
    d = {k: m.group(1) for k in KEYS4 for m in [re.search(rf'"{k}"\s*:\s*"((?:[^"\\]|\\.)*)"', a)] if m}
    rows = re.findall(r'\{\s*"what"\s*:\s*"([^"]*)"\s*,\s*"old"\s*:\s*"([^"]*)"\s*,\s*"new"\s*:\s*"([^"]*)"\s*,\s*"line"\s*:\s*"([^"]*)"', a)
    if rows: d["limits"] = [dict(what=w, old=o, new=n, line=l) for w, o, n, l in rows]
    return d or ({} if not a.strip("`{}[] \n") or a.strip().lower() in ("null", "none") else None)
def limits_in(d):
    got = (d.get("limits") or d.get("changes")) if isinstance(d, dict) else None
    return [x for x in got if isinstance(x, dict) and not blank(x.get("old")) and not blank(x.get("new"))] if isinstance(got, list) else []

# ---------- department ----------
DEPARTMENTS = {"DOR": "Department of Regulation", "DOS": "Department of Supervision", "DPSS": "Department of Payment and Settlement Systems", "FED": "Foreign Exchange Department",
               "FIDD": "Financial Inclusion and Development Department", "DCM": "Department of Currency Management", "CEPD": "Consumer Education and Protection Department",
               "DGBA": "Department of Government and Bank Accounts", "IDMD": "Internal Debt Management Department", "FMRD": "Financial Markets Regulation Department",
               "FMOD": "Financial Markets Operations Department", "DEPR": "Department of Economic and Policy Research", "DSIM": "Department of Statistics and Information Management",
               "DIT": "Department of Information Technology", "EFD": "Enforcement Department", "DBR": "Department of Banking Regulation", "DBS": "Department of Banking Supervision",
               "DNBR": "Department of Non-Banking Regulation", "DNBS": "Department of Non-Banking Supervision", "DCBR": "Department of Co-operative Bank Regulation",
               "RPCD": "Rural Planning and Credit Department", "DBOD": "Department of Banking Operations and Development", "UBD": "Urban Banks Department"}
NAMES = {flat(v): k for k, v in DEPARTMENTS.items()} | {"paymentandsettlementsystemsdepartment": "DPSS", "departmentofpaymentandsettlementsystem": "DPSS"}
def department_code(s):
    """'Department of Regulation' or 'DOR' -> 'DOR'. None when it is not a known department."""
    f = flat(s)
    if not f: return None
    if f.upper() in DEPARTMENTS: return f.upper()
    return next((NAMES[n] for n in sorted(NAMES, key=len, reverse=True) if n in f), None)
def letters_code(*numbers):
    """The department in the letters of a reference number or an RBI number: 'DOR.STR.REC.19/...' -> 'DOR', 'A.P. (DIR Series) Circular No. 02' -> 'FED'."""
    for n in numbers:
        if re.search(r"(?i)\bA\.?\s?P\.?\s*\(\s*DIR\b", text(n)): return "FED"
        for w in re.split(r"[^A-Za-z]+", text(n)):
            if w.upper() in DEPARTMENTS: return w.upper()
    return None

# ---------- the Act ----------
ACTS = [("Banking Regulation Act", 1949, r"banking regulation act|\bB\.?\s?R\.?\s+Act\b"), ("Reserve Bank of India Act", 1934, r"reserve bank of india act|\bRBI Act\b"),
        ("Payment and Settlement Systems Act", 2007, r"payment and settlement systems?\s*(?:\(PSS\)\s*)?act|\bPSS Act\b"), ("Foreign Exchange Management Act", 1999, r"foreign exchange management act|\bFEMA\b(?!\s*\d)"),
        ("Credit Information Companies (Regulation) Act", 2005, r"credit information companies\s*\(regulation\)\s*act"), ("National Housing Bank Act", 1987, r"national housing bank act|\bNHB Act\b"),
        ("Factoring Regulation Act", 2011, r"factoring regulation act"), ("Prevention of Money-laundering Act", 2002, r"prevention of money[\s-]*laundering act|\bPMLA\b"),
        ("Unlawful Activities (Prevention) Act", 1967, r"unlawful activities\s*\(prevention\)\s*act|\bUAPA\b"), ("Government Securities Act", 2006, r"government securities act"),
        ("Securitisation and Reconstruction of Financial Assets and Enforcement of Security Interest Act", 2002, r"securiti[sz]ation and reconstruction of financial assets|\bSARFAESI\b"),
        ("Deposit Insurance and Credit Guarantee Corporation Act", 1961, r"deposit insurance and credit guarantee corporation act|\bDICGC Act\b"), ("Companies Act", 2013, r"(?<!\(regulation\) )\bcompanies act\b"),
        ("Regional Rural Banks Act", 1976, r"regional rural banks act"), ("State Bank of India Act", 1955, r"state bank of india act"), ("Negotiable Instruments Act", 1881, r"negotiable instruments act"),
        ("Information Technology Act", 2000, r"information technology act"), ("Coinage Act", 2011, r"coinage act"), ("Income-tax Act", 1961, r"income[\s-]*tax act"),
        ("Weapons of Mass Destruction and their Delivery Systems (Prohibition of Unlawful Activities) Act", 2005, r"weapons of mass destruction"),
        ("National Bank for Agriculture and Rural Development Act", 1981, r"national bank for agriculture and rural development act|\bNABARD Act\b"),
        ("Small Industries Development Bank of India Act", 1989, r"small industries development bank of india act"), ("Export-Import Bank of India Act", 1981, r"export[\s-]*import bank of india act")]
AUTHORITY = re.compile(r"(?i)powers?\s+(?:\w+\s+){0,3}conferred|in exercise of|(?:is|are|been|being)\s+issued\s+(?:\w+\s+){0,2}under\s+(?:the\s+)?(?:sub-?)?sec|issued\s+under\s+(?:the\s+)?sec|directive is issued|hereby issues?[^.]{0,60}\bunder\s+sec")
ONE = r"\d+\s*(?:\((?-i:[A-Z]{1,3})\)|(?-i:[A-Z]{1,3})(?![A-Za-z]))?(?:\s*\(\w+\))*"                                     # 35A, 45(L), 10(2), 5(ccv)
SECTION = re.compile(rf"(?i)\bsec(?:tion)?s?\.?\s*({ONE}(?:\s*(?:,|&|\band\b|,?\s*\bread\s+with\b|\bor\b)\s*(?:sec(?:tion)?s?\.?\s*)?(?:sub-?section\s*\(\w+\)\s*of\s*)?{ONE})*)")
def acts_in(s):
    """The Acts of the fixed list that a sentence names: {name: year written next to it, or None}."""
    s, out = unicodedata.normalize("NFKC", text(s)), {}
    for name, year, rx in ACTS:
        for m in re.finditer(rf"(?i){rx}", s):
            y = re.match(r"\s*,?\s*(?:of\s+)?(1[89]\d\d|20\d\d)\b", s[m.end():m.end() + 12]); out.setdefault(name, int(y.group(1)) if y else None)
            if y: out[name] = int(y.group(1))
    return out
def sections_in(s):
    """'sections 21 and 35A', 'Section 45(L)', 'Section 10 (2) read with Section 18' -> {'21', '35A', '45L', '10', '18'}. Sub-sections are left out."""
    out = set()
    for m in SECTION.finditer(unicodedata.normalize("NFKC", text(s))):
        part = re.sub(r"(?i)sub-?section\s*\(\w+\)\s*of", " ", m.group(1)); part = re.sub(r"\(\s*\d+[A-Za-z]?\s*\)|\(\s*[a-z]+\s*\)", " ", part)        # (4), (1A), (a), (ccv): sub-sections and clauses
        out |= {n + (a or b) for n, a, b in re.findall(r"(\d+)\s*(?:\(([A-Z]{1,3})\)|([A-Z]{1,3})(?![A-Za-z]))?", part)}
    return out
def act_value(s):
    """The Acts and sections of a sentence as one line, the same way for every answer and for the answer key."""
    a, n = acts_in(s), sections_in(s)
    if not a: return ""
    return "; ".join(f"{k}, {dict((x, y) for x, y, _ in ACTS)[k]}" for k in a) + (f" (sections {', '.join(sorted(n, key=lambda x: (int(re.match(r'\d+', x).group()), x)))})" if n else "")
def same_act(a, b):
    return set(acts_in(a)) == set(acts_in(b)) and sections_in(a) == sections_in(b)
def act_problem(line, said):
    """Why this sentence does not prove the Act, or ''."""
    if blank(line): return "no sentence says it"
    if not AUTHORITY.search(line): return "the sentence only mentions the Act, it does not say that RBI issues the circular under it"
    a = acts_in(line)
    if not a: return "the Act is not in the list of Acts that RBI uses"
    year = dict((x, y) for x, y, _ in ACTS)
    if any(y and y != year[k] for k, y in a.items()): return "the year of the Act is not right"
    if not blank(said) and acts_in(said) and not set(acts_in(said)) <= set(a): return "Patram names an Act that is not in its sentence"
    return ""

# ---------- the deadline ----------
NUMBERS = dict(one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10, eleven=11, twelve=12, fifteen=15, twenty=20, thirty=30, forty=40, sixty=60, ninety=90)
PERIOD = re.compile(r"(?i)\b(?:within|in|maximum period of|period not exceeding|not exceeding)\s+(?:a\s+(?:maximum\s+)?(?:period\s+)?of\s+)?(?:a\s+maximum\s+of\s+)?(\d+|[a-z]+)(?:\s*\(\d+\))?\s+(working\s+days?|calendar\s+days?|days?|weeks?|months?|years?)\b")
BARE = re.compile(r"(?i)^\W*(?:within\s+)?(\d+|[a-z]+)(?:\s*\(\d+\))?\s+(working\s+days?|calendar\s+days?|days?|weeks?|months?|years?)\W*$")
def deadlines_in(s, bare=False):
    """'by September 30, 2027' -> {'2027-09-30'}, 'within 15 days' -> {'15 days'}. bare: also a short answer such as 'seven years'."""
    out = set(dates_in(s)) | set(re.findall(r"\b(20\d\d-[01]\d-[0-3]\d)\b", text(s)))
    for n, unit in PERIOD.findall(unicodedata.normalize("NFKC", text(s))) + (BARE.findall(text(s)) if bare else []):
        k = int(n) if n.isdigit() else NUMBERS.get(n.lower())
        if k: out.add(f"{k} {re.sub(r'(?i)calendar\s+', '', unit).lower().rstrip('s')}s")
    return out
def deadline_set(s):
    """Every deadline in a short answer or in the key, also several: '2027-09-30; 7 years' -> {'2027-09-30', '7 years'}."""
    return set().union(*(deadlines_in(part, bare=True) for part in re.split(r";|\band\b", text(s)))) if not blank(s) else set()
DUE = re.compile(r"(?i)\b(?:by|before|not later than|no later than|latest by|on or before|within|till|until|up to|upto|deadline|due)\b")
MUST = re.compile(r"(?i)\b(?:shall|must|should|required|requested|advised|expected|has to|have to|needs? to)\b[^.;]{0,120}?\b(?:compl\w*|submit\w*|report\w*|intimat\w*|inform\w*|publish\w*|furnish\w*|send|sent|file\w*|disclos\w*|achiev\w*|complet\w*|apply|obtain\w*|upload\w*|put in place|implement\w*|review\w*|ensure\w*|forward\w*|clos\w*|make\w*|dispos\w*|sell\w*|sold|transfer\w*|repa\w*|convert\w*|settl\w*|pay\w*|credit\w*|refund\w*|resolv\w*|recover\w*|maintain\w*|liquidat\w*|withdraw\w*|exit\w*|wind\w*|migrat\w*|onboard\w*|register\w*|renew\w*)|\bcompliance\b[^.;]{0,60}\bachieved")
STARTS_TOO, STARTS_NOW_WORD = "this is when the circular starts, not a deadline", re.compile(r"(?i)\W*(?:immediate(?:ly)?|with immediate effect|from the date of (?:issue|this circular))\W*$")
EXAMPLE = re.compile(r"(?i)\bfor example\b|\bfor instance\b|\billustrat|\bassume\b|\be\.g\.|\bsay,?\s+(?:₹|rs)|\bcase\s+\d")
def deadline_problem(line, said):
    if blank(line): return "no sentence says it"
    want, got = deadlines_in(said, bare=True), deadlines_in(line)
    if not want: return "this is not a date or a time limit"
    if not want <= got: return "the sentence does not give this date or time limit"
    if STARTS_ON.search(line) or re.search(r"(?i)come into (?:force|effect)|comes into (?:force|effect)|shall be effective|with effect from", line): return STARTS_TOO
    if EXAMPLE.search(line): return "the sentence is an example"
    if not (DUE.search(line) and MUST.search(line)): return "the sentence does not say that the reader must do something by then"
    return ""

# ---------- who does not have to follow it ----------
NOT_APPLY = re.compile(r"(?i)shall\s+not\s+(?:be\s+)?appl|not\s+(?:be\s+)?applicable|do(?:es)?\s+not\s+apply|shall\s+not\s+cover|are\s+exempted\s+from\s+(?:these|this)|is\s+exempted\s+from\s+(?:these|this)")
BUT = re.compile(r"(?i)\bother than\b|\bexcluding\b|\bexcept\b|\bexcept for\b|\bbarring\b")
WHOLE_DOC = re.compile(r"(?i)\b(?:these|this|the said|the above)\s+(?:amendment\s+|master\s+)?(?:directions?|circular|instructions?|guidelines?|regulations?|framework)\b")     # about the whole circular, not about one of its rules
def exempt_problem(line, said):
    if blank(line): return "no sentence says it"
    if not re.search(KNOWN, full_names(said).lower()): return "not a kind of bank or company"
    if not kinds(said) <= kinds(line) | {"bank", "company"}: return "the sentence does not name them"
    if WHOLE_DOC.search(line) and (NOT_APPLY.search(line) or BUT.search(line) and re.search(r"(?i)\bappl(?:y|ies|icable|icability)\b|\bshall mean\b|\bmeans?\b", line)): return ""
    return "the sentence leaves them out of one rule, not out of the whole circular"

# ---------- old and new numbers ----------
MULTIPLY = dict(lakh=100_000, lakhs=100_000, crore=10_000_000, crores=10_000_000, million=1_000_000, billion=1_000_000_000, thousand=1_000)
AMOUNT = re.compile(r"(?i)(₹|rs\.?|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(per\s*cent|percent|%|lakhs?|crores?|million|billion|thousand|basis\s+points|bps|days?|months?|years?)?")
def amounts(s):
    """Every number in a text, written the same way: '₹5 lakh' -> '₹500000', '100 per cent' -> '100%', '2,89,488' -> '289488'."""
    out = []
    for cur, n, unit in AMOUNT.findall(unicodedata.normalize("NFKC", text(s)).replace("₹", " ₹")):
        try: v = float(n.replace(",", ""))
        except ValueError: continue
        u = re.sub(r"\s+", " ", unit.lower()); v = v * MULTIPLY.get(u, 1); k = f"{v:.4f}".rstrip("0").rstrip(".")
        out.append(("₹" if cur else "") + k + ("%" if u in ("per cent", "percent", "%") else " bps" if u in ("basis points", "bps") else f" {u.rstrip('s')}s" if u and u[0] in "dmy" else ""))
    return out
def pair(x):
    """One changed number as 'old -> new', or None when one of them is not a number."""
    o, n = amounts(x.get("old")), amounts(x.get("new"))
    return f"{o[0]} -> {n[0]}" if len(o) == 1 and len(n) == 1 and o[0] != n[0] else None
CHANGE = re.compile(r"(?i)\bfrom\b[^.;]{0,80}?\bto\b|substitut|replac|revis|increas|enhanc|reduc|rais|lower|instead of|in place of|amended to")
ORDERED = re.compile(r"(?i)\bshall\b|\bwill\b|\bha(?:s|ve) been\b|\bstands?\b|\bdecided\b|\bhereby\b|\b(?:is|are) (?:now )?(?:revised|enhanced|increased|reduced|raised|lowered|modified)\b|\bwith effect\b")
def limit_problem(x):
    p, line = pair(x), text(x.get("line"))
    if not p: return "the old or the new value is not one number"
    if blank(line): return "no sentence says it"
    old, new = p.split(" -> ")
    if not {old, new} <= set(amounts(line)): return "the sentence does not give both numbers"
    if EXAMPLE.search(line): return "the sentence is an example"
    if not CHANGE.search(line): return "the sentence does not say that one number replaces the other"
    if not ORDERED.search(line): return "the sentence describes numbers, it does not change a rule"
    return ""

# ---------- all five ----------
def check_more(raw, result=None):
    """raw: Patram's answers to the five more questions about one circular. result: the circular as undoc_check judged it, for the reference number.
    Returns {field: dict(field, status, value, reason, quote, page, alone)} for department, act, deadline, exempt and limits."""
    pages = sorted((a for a in raw if a.get("prompt") == "more"), key=lambda a: a["page"]); seen = [(a["page"], read4(a["answer"])) for a in pages]
    good = [(n, d) for n, d in seen if isinstance(d, dict)]; broken = len(good) < len(seen)
    first = lambda k: next(((n, text(d.get(k))) for n, d in good if not blank(d.get(k))), (None, ""))
    out, put = {}, lambda f, status, value, reason, quote="", page=None, alone="": out.__setitem__(f, dict(field=f, status=status, value=value, reason=reason, quote=quote, page=[page, page] if page else None, alone=alone))
    nothing = (REVIEW, "", "the answer for one page could not be read") if broken else (ABSTAIN, "", "not stated")
    fields = {x["field"]: x for x in (result or {}).get("fields", [])}
    sure = lambda f: fields.get(f, {}).get("status") == ACCEPT and fields[f]["value"]

    # department: the name on the page must fit the letters in the reference number
    n, said = first("department"); letters = letters_code(sure("reference_number") or "", sure("rbi_number") or ""); code = department_code(said)
    if code and letters and code == letters: put("department", ACCEPT, DEPARTMENTS[code], f"it fits the letters {letters} in the reference number", said, n, said)
    elif code and letters: put("department", REVIEW, DEPARTMENTS[code], f"the letters in the reference number say {DEPARTMENTS[letters]}", said, n, said)
    elif said: put("department", REVIEW, said, "not a department that Undoc knows" if not code else "the reference number has no letters to compare with", said, n, said)
    elif letters: put("department", ACCEPT, DEPARTMENTS[letters], f"Patram found no department on the page, but the letters {letters} in the reference number say it", "", None, "")
    else: put("department", *(nothing if broken else (REVIEW, "", "every circular has one, but Patram found none")))

    # the Act: from a sentence that says RBI issues the circular under it. A second question is asked when the first found none.
    again = [(a["page"], read4(a["answer"])) for a in raw if a.get("prompt") == "act_again"]
    lines = [(n, d) for n, d in good + [(n, d) for n, d in again if isinstance(d, dict)] if not blank(d.get("act_line")) or not blank(d.get("act"))]
    alone = first("act")[1]
    proved = [(n, d) for n, d in lines if not act_problem(d.get("act_line"), d.get("act"))]
    if proved: lines = [(n, d) for n, d in lines if AUTHORITY.search(text(d.get("act_line")))]                 # a page that only mentions an Act says nothing against the proven one
    if proved and all(same_act(act_value(d["act_line"]), act_value(proved[0][1]["act_line"])) for _, d in proved):
        n, d = proved[0]; put("act", ACCEPT if len(proved) == len(lines) else REVIEW, act_value(d["act_line"]), "the quoted sentence says that RBI issues it under this Act" if len(proved) == len(lines) else "another page gives an Act without proof", text(d["act_line"]), n, alone)
    elif proved: n, d = proved[0]; put("act", REVIEW, act_value(d["act_line"]), "two pages give different Acts", text(d["act_line"]), n, alone)
    elif lines: n, d = lines[0]; put("act", REVIEW, act_value(d.get("act_line")) or text(d.get("act")), act_problem(d.get("act_line"), d.get("act")), text(d.get("act_line")), n, alone)
    else: put("act", *nothing, alone=alone)

    # the deadline, the exemption and the changed numbers: every page that gives one must prove it
    for f, problem in (("deadline", deadline_problem), ("exempt", exempt_problem)):
        given = [(n, d) for n, d in good if not blank(d.get(f))]; alone = first(f)[1]
        if f == "deadline": given = [(n, d) for n, d in given if not STARTS_NOW_WORD.match(text(d[f])) and problem(d.get("deadline_line"), d[f]) != STARTS_TOO]          # the start date given as a deadline
        bad = [(n, d, problem(d.get(f + "_line"), d.get(f))) for n, d in given]; bad = [b for b in bad if b[2]]
        if bad: n, d, why = bad[0]; put(f, REVIEW, text(d.get(f)), why, text(d.get(f + "_line")), n, alone)
        elif given:
            values = sorted(set().union(*(deadline_set(d[f]) for _, d in given))) if f == "deadline" else list(dict.fromkeys(text(d[f]) for _, d in given))
            n, d = given[0]; put(f, ACCEPT, "; ".join(values), "the quoted sentence says so", text(d.get(f + "_line")), n, alone)
        else: put(f, *nothing, alone=alone)
    twice = {a["page"]: [pair(x) for x in limits_in(read4(a["answer"]) or {})] for a in raw if a.get("prompt") == "limits_again"}
    given = [(n, x) for n, d in good for x in limits_in(d)]; alone = "; ".join(dict.fromkeys(f"{text(x.get('old'))} -> {text(x.get('new'))}" for _, x in given))          # as printed
    why = [(n, x, limit_problem(x) or ("the second reading of the page does not give the same numbers" if pair(x) not in twice.get(n, []) else "")) for n, x in given]; bad = [w for w in why if w[2]]
    if bad: n, x, w = bad[0]; put("limits", REVIEW, alone, w, text(x.get("line")), n, alone)
    elif given: put("limits", ACCEPT, alone, "the quoted sentence gives both numbers, and two readings agree", text(given[0][1].get("line")), given[0][0], alone)
    else: put("limits", *nothing, alone=alone)
    return out
