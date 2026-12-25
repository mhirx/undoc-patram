"""Version 3: Patram copies the full new text of every changed rule, twice.

Version 2 finds the places that a circular changes. For each place, Patram is now asked for the exact new wording: once from the page as it is,
and once from the same page without its white edges, so the letters are larger. When the wording goes on after the end of a page, the next page is asked for the rest.
The rules in undoc_check3.py decide if the two copies can be trusted. The text inside the PDF is never read.
"""
import json, re, time
from undoc_check import ACCEPT, action_of, blank, flat, ordered, orders_it, read_json, settle, spot, text, touches

WORDING_VERSION, MORE_PAGES = "w1", 3                      # wording that goes on for more pages than this is sent to a person

FIRST = """This is a page of an RBI circular. It orders a change to an older rule: {order}
The place that is changed: {where}

Copy the complete new wording that the circular gives for this place. Copy it letter by letter, exactly as printed, from its first word to its last word, with every number, bracket, heading and note. Leave out page numbers and footnotes. Write each row of a table on its own line, with | between the cells.
Do not copy the order itself. Stop before the next order, the start date or the signature. If the order only exchanges some words, copy only the new words.

Return only JSON: {{"new_wording": "", "then": ""}}
- new_wording: the complete copy. If the new wording is not on this page, write "not stated".
- then: the first words printed after the new wording. If the page ends first, write "end of page"."""

REST = """This is a page of an RBI circular. The new wording for {where} began on the page before this one. The last words there were: "{tail}"

Copy the rest of this new wording from this page. Copy it letter by letter, exactly as printed, from the first line of the page to the last word of the new wording. Write each row of a table on its own line, with | between the cells.
Leave out page numbers and footnotes. Stop before the next order, the start date or the signature.

Return only JSON: {{"new_wording": "", "then": ""}}
- new_wording: the rest of the copy. If this page does not go on with it, write "not stated".
- then: the first words printed after the new wording. If the page ends first, write "end of page"."""
LIMIT = 3000

def no_edges(page):
    """The page without its white edges, enlarged to about the same number of pixels."""
    from PIL import Image, ImageOps                       # only needed to read, so the scores run without it
    box = ImageOps.invert(page.convert("L")).point(lambda v: 255 if v > 60 else 0).getbbox()
    if not box: return page
    w, h = page.size; box = (max(box[0] - 20, 0), max(box[1] - 20, 0), min(box[2] + 20, w), min(box[3] + 20, h)); cut = page.crop(box)
    if cut.width * cut.height > 0.95 * w * h: return page.resize((int(w * 0.85), int(h * 0.85)), Image.LANCZOS)          # no white edges: smaller letters instead, so it is still another picture
    k = min((w * h / (cut.width * cut.height)) ** 0.5, 1.4); return cut.resize((int(cut.width * k), int(cut.height * k)), Image.LANCZOS)
VIEWS = (lambda page: page, no_edges)

def parse(answer):
    """Patram's answer as (wording, what comes after it). None: not readable. The end is None when the answer was cut off."""
    a = answer.strip(); i, j = a.find("{"), a.rfind("}")
    if a.startswith("ERROR"): return None
    try:
        d = json.loads(a[i:j + 1], strict=False)
        if isinstance(d, dict) and "new_wording" in d:
            w = d["new_wording"]; w = "\n".join(map(text, w)) if isinstance(w, list) else text(w); return w, text(d["then"]) if "then" in d else None
    except ValueError: pass
    m = re.search(r'"new_wording"\s*:\s*"(.*)', a, re.S)
    if not m: return None
    body = m.group(1); end = re.search(r'"\s*,\s*"then"\s*:\s*"(.*?)"?\s*\}?\s*(?:```)?\s*$', body, re.S)
    clean = lambda s: s.replace('\\n', "\n").replace('\\"', '"').strip()
    return (clean(body[:end.start()]), clean(end.group(1))) if end else (clean(re.sub(r'"?\s*\}?\s*(?:```)?\s*$', "", body)), None)
def page_ends(then):
    """Does the copy stop at the bottom of the page? Also when Patram names nothing, or only the page number, as what comes next: then the next page is asked."""
    return then is not None and bool(re.fullmatch(r"[\s–-]*\d{0,3}[\s–-]*", then) or re.search(r"(?i)^\W*(?:the\s+)?(?:end of (?:the |this )?page|page ends)", then))

# ---------- which sentences order new wording? ----------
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
def name_of_order(o): return [o["where"], o["action"], o["quote"]]

# ---------- reading ----------
def read_wording(pages, orders, ask, say=lambda message: None):
    """Two copies of the new wording for every order. pages: pictures of the whole circular.
    Returns every raw answer: [{prompt, version, order, reading, page, pages, seconds, answer}]."""
    raw = []
    def put(prompt, order, reading, n, question):
        t = time.time()
        try: answer = ask(VIEWS[reading - 1](pages[n - 1]), question, LIMIT)
        except (RuntimeError, ValueError) as e: answer = f"ERROR {type(e).__name__}: {str(e)[:200]}"
        raw.append(dict(prompt=prompt, version=WORDING_VERSION, order=name_of_order(order), reading=reading, page=n, pages=len(pages), seconds=round(time.time() - t, 1), answer=answer)); return parse(answer)
    for i, o in enumerate(orders, 1):
        for reading in range(1, len(VIEWS) + 1):
            got = None
            for n in [p for p in o["pages"] if p <= len(pages)]:                       # the order can stand at the end of one page and its wording on the next
                say(f"copying new wording {i} of {len(orders)}, copy {reading}, page {n}"); got = put("wording", o, reading, n, FIRST.format(order=o["quote"][:600], where=o["where"][:200]))
                if got and not blank(got[0]): break
            if not got or blank(got[0]): continue
            words, more = got[0], 0
            while page_ends(got[1]) and n < len(pages) and more < MORE_PAGES:
                n, more = n + 1, more + 1; say(f"copying new wording {i} of {len(orders)}, copy {reading}, page {n}"); got = put("wording_rest", o, reading, n, REST.format(where=o["where"][:200], tail=" ".join(words.split()[-15:])))
                if not got or blank(got[0]): break
                words = got[0]
    return raw

def copies(raw):
    """The saved answers put together: {order: [copy 1, copy 2]}, each {"wording", "then", "pages", "broken", "last"}. The order is (where, action, quote)."""
    out = {}
    for a in raw:
        if a["prompt"] not in ("wording", "wording_rest"): continue
        two = out.setdefault(tuple(a["order"]), [dict(wording="", then=None, pages=[], broken=False, last=False) for _ in VIEWS]); c = two[a["reading"] - 1]; got = parse(a["answer"])
        if got is None: c["broken"] = True; continue
        if blank(got[0]):
            if a["prompt"] == "wording_rest": c["then"] = "next page"                 # the wording ended exactly at the end of the page before
            continue
        c["wording"] = f"{c['wording']}\n{got[0]}" if c["wording"] else got[0]; c["then"], c["last"] = got[1], a["page"] == a["pages"]; c["pages"].append(a["page"])
    return out
