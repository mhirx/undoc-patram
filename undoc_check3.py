"""Version 3 of the checks: the exact new wording of a rule, and can it be trusted?

There is no AI in this file. Patram copied whole pages, letter by letter, twice (wording.py). These rules find the sentence that orders the change in each copy,
cut out the new text that belongs to it, and decide: accept, or a person has to look.
The checks of version 2 (undoc_check.py) stay as they are and come first: they decide if the change itself is proven.
"""
import difflib, html, json, re, unicodedata
from undoc_check import ACCEPT, CHAPTER, PARA, REVIEW, action_of, blank, chapters, flat, ordered, orders_it, read_json, settle, spot, text, tidy, touches

# ---------- which changes of version 2 have new wording? ----------
PIECE = re.compile(r"(?i)\b(tables?|notes?|proviso|explanation|formula|heading|words?)\b(?:\s*[-–]?\s*(\(\w+\)|\d+[a-z]?\b|[ivx]+\b))?")
def pieces(o): return {(w.lower().rstrip("s"), n.lower()) for w, n in PIECE.findall(o["where"] + " " + o["quote"])}
def one_order(a, b):
    """Are these two readings of one sentence? "Table 16 in paragraph 85(2) shall be ..." and "Note (b) in paragraph 85(2) shall be ..." are not."""
    x, y = sorted((flat(a["quote"]), flat(b["quote"])), key=len); return x in y or pieces(a) == pieces(b) or len(x) < 20

def orders_of(raw, changes):
    """Every sentence that orders new wording: [{change, where, action, quote, pages, begins, proven}]. raw: Patram's answers for one circular. changes: from version 2.
    change: the place in that list. pages: where to look, best page first. begins: how the new wording begins in Patram's earlier answers. proven: does the sentence itself name the place?"""
    latest, listed, out = {}, [], []
    for a in raw:
        if a["prompt"] in ("changes", "changes_across"): latest[a["prompt"], a["page"]] = read_json(a["answer"])
    for (prompt, page), answer in sorted(latest.items()):
        for c in (answer or {}).get("changes") or []:
            if not isinstance(c, dict): continue
            where, act, line = text(c.get("where")), action_of(c.get("action")), text(c.get("order_line")); at = spot(settle(where, act, line), line)
            if act in ("inserted", "replaced") and at: listed.append(dict(where=where, action=act, quote=line, at=at, begins=text(c.get("new_text")), pages=[page, page + 1] if prompt.endswith("across") else [page], sure=not prompt.endswith("across")))
    for n, v in sorted(enumerate(changes), key=lambda x: x[1]["status"] != ACCEPT):
        if v["action"] not in ("inserted", "replaced") or not v["where"]: continue
        at = spot(v["where"], v["quote"]); mine = [o for o in listed if o["action"] == v["action"] and touches(o["at"], at)]; groups = []
        for o in sorted(mine, key=lambda o: (o["quote"] != v["quote"], -len(o["quote"]))):
            g = next((g for g in groups if one_order(o, g[0])), None)
            if g: g.append(o)
            else: groups.append([o])
        for g in groups:
            best = g[0]; line = flat(best["quote"])
            if v["status"] != ACCEPT and len(line) >= 20 and any(line in flat(o["quote"]) or flat(o["quote"]) in line for o in out): continue            # the same sentence already belongs to a proven change
            pages = sorted({p for o in g if o["sure"] for p in o["pages"]}); pages += sorted({p for o in g for p in o["pages"]} - set(pages))
            out.append(dict(change=n, where=v["where"] if best["quote"] == v["quote"] else settle(best["where"], v["action"], best["quote"]), action=v["action"], quote=best["quote"], pages=pages[:3], begins=[o["begins"] for o in g if not blank(o["begins"])],
                            proven=best["quote"] == v["quote"] or orders_it(best["quote"], v["action"]) and ordered(best["at"], best["quote"], v["action"])))
    return sorted(out, key=lambda o: (o["change"], o["pages"]))

# ---------- Patram's copy of a page, as lines ----------
PAGE_NUMBER = re.compile(r"(?i)\W*(?:page\s*)?\d{1,3}(?:\s*(?:of|/)\s*\d{1,3})?\W*")
LETTERHEAD = re.compile(r"(?i)[\u0900-\u097f]|\bshahid\s+bhagat\b|\bcentral\s+office\b.*\bmumbai\b|@rbi\.org\.in|^\W*(?:www\.rbi\.org\.in|reserve\s+bank\s+of\s+india|caution\b.*\brbi\b.*)\W*$")
FOOTNOTE = re.compile(r"[^\w|]*(\d{1,2})\s+(?=[A-Z“‘\"(])[^|]*")
def lines_of(copy):
    """The lines of one copied page: without the marks for bold print and tables, the page number, the letterhead, and footnotes that the text above refers to."""
    s = re.sub(r"(?i)</t[dh]>\s*<t[dh][^<>]*>", " | ", re.sub(r"(?m)^\s*```.*$", "", copy)); s = re.sub(r"(?i)<br\s*/?>|</?(?:p|div|tr|table|thead|tbody|li|ul|ol|h\d)\b[^<>]*>", "\n", s)
    s = html.unescape(re.sub(r"</?[a-zA-Z][^<>]{0,60}>", "", s)); out = []
    for l in s.split("\n"):
        l = re.sub(r"^#{1,6}\s+|\*\*|__", "", re.sub(r"\s+", " ", l).strip()); l = l.strip("| ") if l.startswith("|") or l.endswith("|") else l
        if re.search(r"\w", l): out.append(l)
    extra = lambda l: PAGE_NUMBER.fullmatch(l) or LETTERHEAD.search(l)
    while out and extra(out[-1]): out.pop()
    while len(out) > 1 and extra(out[0]): out.pop(0)
    while len(out) > 1 and FOOTNOTE.fullmatch(out[-1]) and any(re.search(rf"[a-z)”’.,;]{FOOTNOTE.fullmatch(out[-1])[1]}(?!\d)", l) for l in out[:-1]): out.pop()
    return out
GAP = "-- pages that were not copied --"
def joined(pages):
    """[(page, line)] of several pages. A paragraph that goes on after the end of a page becomes one line again."""
    out = []
    for n in sorted(pages):
        if out and n - 1 not in pages: out.append((n, GAP))
        for k, l in enumerate(pages[n]):
            if k == 0 and out and re.match(r"[a-z(₹\d]", l) and re.search(r"[\w,]$", out[-1][1]) and not MARK.match(l): out[-1] = (out[-1][0], f"{out[-1][1]} {l}")
            else: out.append((n, l))
    return out

# ---------- the sentences that order a change, and where the new text of each one begins and ends ----------
DOES = r"(?:re-?)?(?:insert|add|append|substitut|replac|modif|amend|revis|delet|omit|remov|number|renam|defin)\w*"
ORDERS = re.compile(rf"(?i)\b(?:shall|should|will)\s+(?:(?:also|now|\w+ly)\s+)*(?:be|stand)\s+(?:(?:and|be|stand|read|further|\w+ly)\s+)*(?:{DOES}|read\s+as)\b|\b(?:stands?|(?:is|are)\s+(?:hereby|being))\s+{DOES}\b|\b(?:has|have)\s+been\s+re-?numbered\b"
                    r"|(?:(?<=directions )|(?<=guidelines )|(?<=\(revised\) ))(?:shall\s+)?(?:(?:also|further|hereby)\s+)?(?:modif(?:y|ies)|amends?|inserts?|adds?|substitutes?|replaces?|deletes?|omits?)\s+(?=(?:[\w-]+\s+){0,4}(?:(?:sub-?)?para|chapter|annex|table|clause|note))")          # "The Amendment Directions shall modify paragraph 23(5) as below:"
INTRO = re.compile(r"(?i)\bfollowing\s+(?:amendments?|changes?|modifications?|insertions?|substitutions?)\b[^.;“\"]{0,60}\b(?:shall|are|is|have)\b[^.;“\"]{0,40}:?\s*$"                      # "In Chapter IV, the following amendments shall be effected:"
                   rf"|\bthe\s+following\b[^.;:“\"]{{0,60}}\b(?:is|are)\s+{DOES}\s+(?:in|to|from|after)\b[^.;:“\"]{{0,60}}:\s*$"                                                                # "The following districts are deleted from Annex IA:"
                   r"|^\W*(?:\(?\w{1,4}[.)]\s*)*(?:repeal|modification|amendment|change|insertion|deletion|substitution|addition|replacement|omission)s?(?:\s+and\s+\w+)?\s+(?:in|of|to|under)\s+(?:the\s+)?(?:existing\s+|new\s+)?(?:(?:sub-?)?para|chapter|annex|appendix|table|schedule)[^.;:]{0,80}:?\s*$")            # "(2) Modifications in Chapter II"
PLACE = re.compile(rf"(?i)\b(?:{PARA}|chapters?|annex(?:ure)?s?|appendix|appendices|schedules?|parts?|tables?|forms?|notes?|provisos?|explanations?|footnotes?|headings?|titles?|words?|items?|entry|entries|rows?|columns?|definitions?|sections?|sr\.?|following|points?|faqs?|illustrations?)\b")
MARK = re.compile(r"\W*((?:\(?(?:\d{1,3}[A-Z]?|[a-zA-Z]|[ivxIVX]{1,5})[.)]\s*|\d{1,2}\s*(?=\())+)")                      # "ii. ", "(3) ", "4(2) " at the start of an order
STARTS = re.compile(r"(?i)^[^“\"]{0,12}\b(?:these|this|the|above|said|aforesaid)\b[^.;:“\"]{0,80}\b(?:(?:amendments?|modifications?|directions?|circular|instructions|changes)\b[^.;:“\"]{0,80}\b(?:shall|will|would)\s+(?:also\s+)?(?:come\s+into|be\s+effective|take\s+effect|be\s+in\s+force)"
                    r"|(?:amendments?|modifications?|changes)\b[^.;:“\"]{0,60}\b(?:shall|will|would)\s+(?:apply|be\s+applicable)\s+(?:from|with|to\s+all))")
CLOSING = re.compile(r"(?i)\bamendment\s+directions?,\s+20\d\d\b|\bconsequential\s+(?:amendments?|changes?)\b|\b(?:separately|simultaneously)\s+(?:issued|amended)\b|\bto\s+the\s+above\s+(?:amendments?|changes?)\b")        # "Consequential amendments have been made in ..."
SIGNED = re.compile(r"(?i)^\W*yours\s+(?:faithfully|sincerely|truly)|\b(?:chief|deputy|assistant)?\s*general\s+manager\b.{0,40}$|\bexecutive\s+director\b.{0,20}$")
NAME = re.compile(r"\W*(?:(?:Dr|Shri|Smt|Ms|Mr|Mrs)\.?\s+)?[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,5}\W*")
ATTACHED = re.compile(r"(?i)\W*(?:annex(?:ure)?|appendix|schedule)\b[\s\w.–-]{0,12}\W*")

def verb_in(line):
    """The ordering words in a line, or None: "Paragraph 13B shall be inserted as below:" -> the match of "shall be inserted". Quoted text does not count."""
    hidden = re.sub(r"“[^”]*(?:”|$)|\"[^\"]*(?:\"|$)", lambda m: "_" * len(m.group(0)), line); m = ORDERS.search(hidden)
    return m if m and len(hidden[:m.start()].split()) <= 40 and PLACE.search(hidden[:m.start()] + hidden[m.end():m.end() + 80]) else None
def kind_of(line, after=""):
    """Can this line end a new text? "order", "start" (the circular speaks about its start or about itself), "signed", "attached" (an annex begins), or ""."""
    return ("order" if verb_in(line) or INTRO.search(line) else "start" if (STARTS.search(line) or CLOSING.search(line)) and len(line.split()) < 120 else "signed" if SIGNED.search(line) or NAME.fullmatch(line) and SIGNED.search(after) else "attached" if ATTACHED.fullmatch(line) else "")
ROMAN = "i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx xxi xxii xxiii xxiv xxv xxvi xxvii xxviii xxix xxx".split()
def next_marks(line):
    """How the next order would be numbered: "(ii) In paragraph 5 ..." -> {"iii"}, "3(1)" -> {"3(2"}."""
    m = MARK.match(line); mark = re.sub(r"[\s.]", "", m[1]).lower().strip("()") if m else ""; m = re.fullmatch(r"(.*?)(\w+)", mark); out = set()
    if m and m[2].isdigit(): out.add(m[1] + str(int(m[2]) + 1))
    if m and m[2] in ROMAN[:-1]: out.add(m[1] + ROMAN[ROMAN.index(m[2]) + 1])
    if m and len(m[2]) == 1 and m[2].isalpha(): out.add(m[1] + chr(ord(m[2]) + 1))
    return out
def foreign(new, order, above):
    """Why the new text may hold a line that does not belong to it, or "". above: the lines before the order."""
    nxt = next_marks(order); main = next((int(m[1]) for m in (re.match(r"\W*(\d{1,2})\.\s*\D", l) for l in reversed(above) if re.search(r"(?i)modif|amend", l)) if m), None)
    for n, l in enumerate(new.split("\n")):
        m = MARK.match(l); mark = re.sub(r"[\s.]", "", m[1]).lower().strip("()") if m else ""
        if n and mark in nxt and (ORDERS.search(l) or re.search(rf"(?i)\bshall\b|\b{DOES}", l) and PLACE.search(" ".join(l.split()[:9]))): return "a line in it looks like the next order"
        if n and main and re.match(rf"[^\w(]*{main + 1}\.\s*\D", l) and not re.search(rf"(?m)^[^\w(]*{main}\.\s*\D", new): return "a line in it looks like the next paragraph of the circular"
    return "its last line may belong to the next order" if new.rstrip(" ”\"").endswith(":") else ""

LEAD = re.compile(r"(?i)(?:\b(?:the\s+following|as\s+(?:under|below|follows)|namely|given\s+below)\b[^“\"‘:]{0,60})?[:;]\s*[-–—]*\s*|\b(?:the\s+following|as\s+(?:under|below|follows)|namely)\W*$")
QUOTE = re.compile(r"[“\"]([^“”\"]+)[”\"]|(?<!\w)[‘']((?:[^’']|[’'](?=\w))+)[’'](?!\w)")
ELSEWHERE = re.compile(r"(?i)\b(?:placed|given|specified|provided|set\s+out|contained|enclosed|attached|annexed|appended|shown|furnished|as\s+per)\b[^.;:]{0,25}\b(?:annex(?:ure)?s?|appendix|appendices|format|enclosures?|schedule)\b")
BESIDE = re.compile(r"(?i)\b(?:after|before)\s+(?:the\s+)?(?:existing\s+)?(?:words?|figures?|expressions?|phrase|sentence|entry)?\s*$")
def quoted(s):
    """The quoted texts, but not the ones that only show the spot: after the words “Y”, the words “X” shall be inserted."""
    return [m[1] or m[2] for m in QUOTE.finditer(s) if not BESIDE.search(s[:m.start()])]
def cut(lines, i):
    """The new text that line i orders: {text, end, problem}. lines: [(page, line)]. It stands in the order itself ("... shall be substituted with “Y”"), or on the lines after it.
    end: what comes after it. "last line": nothing, so the text may go on after the copied pages. "": pages are missing there. problem: why a person has to look."""
    line = lines[i][1]; v = verb_in(line); before, rest = line[:v.start()], line[v.end():]; lead = LEAD.search(re.split(r"(?<!\w)['‘]|[“\"]", rest)[0]); act = action_of(v.group(0)); after = lambda j: lines[j + 1][1] if j + 1 < len(lines) else ""
    if not lead:
        old, new = quoted(before), quoted(rest); to = re.match(r"(?i)\s*(?:with|by|as|to)\b(?:\s+(?:the\s+)?(?:words?|figures?|expressions?|dates?|phrase))?\s*(\S.*)", rest)
        found = old or new if act == "inserted" else new or ([to[1]] if to else [])
        if found: return dict(text=found[0].strip(" .;,"), end="in the order", problem="the order changes more than one text" if max(len(found), len(old)) > 1 or len(ORDERS.findall(line)) > 1 else "the new text stands in another part of the circular" if ELSEWHERE.search(QUOTE.sub(" ", line)) else "")
    first = rest[lead.end():].strip() if lead else ""; j = i + 1
    while j < len(lines) and lines[j][1] != GAP and not kind_of(lines[j][1], after(j)): j += 1
    new, end = "\n".join([first] * bool(first) + [l for _, l in lines[i + 1:j]]), "last line" if j == len(lines) else kind_of(lines[j][1], after(j))
    kinds_after = [kind_of(lines[k][1], after(k)) for k in range(j + 1, len(lines))] if end == "start" else []; kinds_after = kinds_after[:kinds_after.index("signed")] if "signed" in kinds_after else kinds_after
    late = "order" in kinds_after or kinds_after.count("") > 3
    return dict(text=re.sub(r"^\s*[“\"]|[”\"]\s*[.;]?\s*$", "", new).strip(), end=end, problem="the text may go on after the start date" if late else foreign(new, line, [l for _, l in lines[:i]]) or ("the new text stands in another part of the circular" if ELSEWHERE.search(QUOTE.sub(" ", line)) and len(new.split()) < 25 else ""))

# ---------- can the new text be trusted? ----------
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
ITEM = re.compile(r"(?m)^[\"“‘'\s]*(\(?)(\d{1,3})[.)]\s")
def gap(wording):
    """Numbered items must follow each other: (1), (2), (4) means that one is missing. "(5)" and "244." belong to different lists."""
    before = {}
    for style, n in ITEM.findall(wording):
        n = int(n)
        if style in before and n > before[style] + 1: return f"after item {before[style]} comes item {n}"
        before[style] = n
    return ""
def ordered_range(where):
    """'paragraphs 44-47' -> [44, 45, 46, 47]: each of them must stand in the new wording."""
    m = re.search(r"\b(\d{1,3})\s*(?:-|–|to|and)\s*(\d{1,3})\b(?!\s*\()", where); a, b = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    return list(range(a, b + 1)) if m and a < b <= a + 40 else []

def find(order, lines):
    """The lines that give this order in one copy, best first. The quoted sentence counts most, then the place."""
    at, quote, out = spot(order["where"], order["quote"]), flat(order["quote"]), []
    for i, (page, line) in enumerate(lines):
        if not verb_in(line) or not orders_it(line, order["action"]): continue
        here, words = spot(settle("", order["action"], line), line), flat(line); told = len(quote) >= 20 and (quote in words or words in quote)
        if touches(here, at) or told and (not here or flat(order["where"]) in words): out.append((told + 2 * touches(here, at) + (pieces(dict(where="", quote=line)) == pieces(dict(where="", quote=order["quote"]))) / 2, -i))
    best = max(out, default=(0, 0))[0]; return [-i for score, i in sorted(out, reverse=True) if score == best]
def new_text(order, lines):
    """The new text for one order in one copy of the pages: {text, end, problem, line, page}, or None when the order is not in it."""
    found = find(order, lines)
    if not found: return None
    got = cut(lines, found[0]); return dict(got, line=lines[found[0]][1], page=lines[found[0]][0], problem=got["problem"] or ("more than one order names this place" if len(found) > 1 else ""))
MORE_PAGES = 12                                            # a new text that is longer than this goes to a person
def next_page(orders, two, copied, total):
    """The next page that Patram has to copy, or None when every new text has an end. It also stops when the two copies already differ, because then a person has to look anyway."""
    for o in orders:
        a, b = (new_text(o, lines) for lines in two)
        if not a and not b:
            left = [p for p in o["pages"] if p not in copied and p <= total]
            if left: return left[0]
        elif a and b and "last line" in (a["end"], b["end"]) and same(a["text"], b["text"]):
            n = next(p for p in range(a["page"], total + 2) if p not in copied)
            if n <= total and n - a["page"] <= MORE_PAGES: return n
    return None

def check_wording(order, two, whole=True):
    """order: from orders_of. two: the lines of Patram's two copies. whole: was the last page of the circular copied? Returns (status, new text, reason, page).
    This says nothing about the change itself. A new text only counts when version 2, or a person, also accepts the change."""
    a, b = (new_text(order, lines) for lines in two); best = a or b or dict(text="", page=None); w = best["text"]; begins = [flat(t)[:40] for t in order["begins"] if len(flat(t)) >= 20]
    reason = ("the pages could not be copied" if not all(two) else
              "the order was not found in Patram's copy of the page" if not a and not b else
              "only one of the two copies has this order" if not a or not b else
              a["problem"] or b["problem"] or
              ("no new text follows this order" if not a["text"] or not b["text"] else
               f"the two copies do not agree: {difference(a['text'], b['text'])}" if not same(a["text"], b["text"]) else
               "the end of the new text was not found" if any(x["end"] in ("", "last line")[:1 + (not whole)] for x in (a, b)) else
               "the copy holds another order" if ORDERS.search(w) and PLACE.search(w[:ORDERS.search(w).start()][-120:]) else
               f"a part seems to be missing: {gap(w)}" if gap(w) else
               "not every paragraph in the order has new text" if any(not re.search(rf"(?m)^\W{{0,2}}{n}\b", w) for n in ordered_range(order["where"])) else
               "an earlier reading begins with other words" if a["end"] != "in the order" and begins and not any(t in flat(w) for t in begins) else
               "the order does not name this place clearly" if not order["proven"] and not ordered(spot(order["where"], order["quote"]), a["line"], order["action"]) else ""))
    return (REVIEW if reason else ACCEPT), w, reason, best["page"]

def direct_text(answer):
    """The new text in Patram's answer to the direct question. Often it gives only the text, without the JSON around it."""
    a = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", answer).strip()
    if a.startswith("ERROR"): return ""
    try: w = json.loads(a[:a.rfind("}") + 1] if a.startswith("{") else a, strict=False)
    except ValueError: m = re.search(r'"new_wording"\s*:\s*"(.*)', a, re.S); w = re.sub(r'"?\s*\}?\s*$', "", m[1] if m else a.lstrip('"')).replace("\\n", "\n").replace('\\"', '"')
    if isinstance(w, dict): w = w.get("new_wording", "")
    w = "\n".join(map(text, w)) if isinstance(w, list) else text(w); return "" if blank(w) else w.strip()
STUCK = re.compile(r"(.{1,80}?)\1{11,}\s*$", re.S)          # the same few words again and again up to the end: Patram got stuck there, and the rest of the page is missing
def copies(raw):
    """The saved answers put together: ({1: lines, 2: lines}, the last page that was copied and the number of pages, {order: what Patram answered when it was asked for the new text itself})."""
    pages, alone, last, total = {1: {}, 2: {}}, {}, 0, 0
    for a in raw:
        if a["prompt"] == "page": pages[a["reading"]][a["page"]] = [] if a["answer"].startswith("ERROR") or STUCK.search(a["answer"][-2000:]) else lines_of(a["answer"]); last, total = max(last, a["page"]), a["pages"]
        elif a["prompt"] == "direct": alone[tuple(a["order"])] = direct_text(a["answer"])
    return {r: joined(p) if all(p.values()) else [] for r, p in pages.items()}, (last, total), alone
def name_of_order(o): return [o["where"], o["action"], o["quote"]]

def add_wording(result, raw, lines):
    """The result of version 2 with the new wording next to each change: change["wordings"] = [{where, order, old, status, text, alone, reason, page}].
    raw: Patram's answers for this circular. lines: its answers to the questions in wording.py."""
    changes = [dict(c, wordings=[]) for c in result["changes"]]
    if not lines: return dict(result, changes=changes)
    two, (last, total), alone = copies(lines)
    for o in orders_of(raw, result["changes"]):
        status, w, reason, page = check_wording(o, [two[1], two[2]], last == total); got = new_text(o, two[1]) or new_text(o, two[2]); line = got["line"] if got else o["quote"]; v = verb_in(line)
        old = quoted(line[:v.start()]) if v and o["action"] == "replaced" else []
        changes[o["change"]]["wordings"].append(dict(where=o["where"], order=line, old=old[0] if old else "", status=status, text=w, alone=alone.get(tuple(name_of_order(o)), ""), reason=reason, page=page))
    return dict(result, changes=changes)
