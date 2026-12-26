"""What must my bank do? The list for one type of bank or company, with its dates, and the same dates as a calendar file.

The rules that decide whether a circular applies are in my_bank.py. This file only puts the circulars in order and adds their dates:
the start date (first eight questions) and the deadline (version 4). Only dates from the chosen day on go into the calendar.

python my_bank_list.py small_finance results/test.jsonl results/more-test.jsonl      the list for one type, made from saved answers
"""
import re, sys
from datetime import date, timedelta
from my_bank import KINDS, MAYBE, NO, PLURAL, verdict
from undoc_check import ABSTAIN, ACCEPT, REVIEW, blank, one_date, text

ISO = re.compile(r"\d{4}-\d\d-\d\d")
def start_of(x, issued):
    """The day it starts: (ISO date or '', check, proof). 'immediate' is the day it was issued."""
    if not x or x["status"] == ABSTAIN or blank(x["value"]): return "", False, ""
    v = x["value"]; day = issued if v == "immediate" else v if ISO.fullmatch(v) else ""
    return day, x["status"] == REVIEW or not day, x.get("quote", "")
def deadlines_of(x):
    """Every deadline in the answer: [dict(date, words, check)], where date is ISO for a real date and words a time limit such as '30 days'."""
    if not x or x["status"] == ABSTAIN or blank(x["value"]): return []
    parts = [p.strip() for p in x["value"].split(";") if p.strip()] if x["status"] == ACCEPT else [x["value"].strip()]
    return [dict(date=p if ISO.fullmatch(p) else "", words="" if ISO.fullmatch(p) else p, check=x["status"] == REVIEW) for p in parts]

def listing(results, kind, day):
    """results: circulars as the page shows them, a person's answers included (review.settled). kind: one of KINDS. day: '2026-12-26'.
    Returns the list in five groups: coming (a date from that day on), limits (a time limit such as 'within 30 days'), in_force, maybe, no."""
    groups, seen, asked = {g: [] for g in ("coming", "limits", "in_force", "maybe", "no")}, set(), 0
    for r in results:
        if not r.get("number") or r["number"] in seen: continue
        seen.add(r["number"]); f = {x["field"]: x for x in r["fields"]}; m = {x["field"]: x for x in r.get("more") or []}; asked += bool(m)
        v, why, proof, check = verdict(f.get("applies_to"), m.get("exempt"), kind, f.get("subject"))
        start, start_check, start_proof = start_of(f.get("start_date"), r.get("date") or "")
        due = deadlines_of(m.get("deadline"))
        when = sorted(([start] if start and start > day else []) + [d["date"] for d in due if d["date"] and d["date"] >= day])
        page = lambda x: x["page"][0] if x and x.get("page") else None
        row = dict(id=r.get("id", ""), number=r["number"], title=r.get("title", ""), issued=r.get("date") or "", verdict=v, why=why, proof=proof, check=check,
                   page=page(m.get("exempt")) if proof else page(f.get("applies_to")), start=start, start_check=start_check, start_proof=start_proof, deadlines=due,
                   deadline_proof=m["deadline"]["quote"] if due else "", deadline_page=page(m.get("deadline")) if due else None, next=when[0] if when else "", asked=bool(m))
        groups[NO if v == NO else MAYBE if v == MAYBE else "coming" if when else "limits" if any(d["words"] for d in due) else "in_force"].append(row)
    later = lambda r: r["issued"] or ""
    groups["coming"].sort(key=lambda r: (r["next"], r["number"]))
    for g in ("limits", "in_force", "maybe", "no"): groups[g].sort(key=later, reverse=True)
    groups["no"].sort(key=lambda r: not r["proof"])                                            # first the ones that a quoted sentence leaves out, such as an exemption
    return dict(kind=kind, label=KINDS[kind], plural=PLURAL[kind], day=day, kinds=list(KINDS.items()), groups=groups, counts={g: len(v) for g, v in groups.items()},
                circulars=len(seen), unasked=len(seen) - asked, events=len(events(groups, day)))

# ---------- the dates in a calendar ----------
def events(groups, day):
    """(summary, date, row, proof, check, what) for every start and every deadline from that day on, of the circulars that apply or may apply."""
    out = []
    for g in ("coming", "limits", "in_force", "maybe"):
        for r in groups[g]:
            maybe = " (maybe for you)" if r["verdict"] == MAYBE else ""
            if r["start"] and r["start"] > day: out.append((f"{r['number']} starts{maybe}", r["start"], r, r["start_proof"], r["start_check"] or r["check"], "start"))
            for d in r["deadlines"]:
                if d["date"] and d["date"] >= day: out.append((f"Deadline: {r['number']}{maybe}", d["date"], r, r["deadline_proof"], d["check"] or r["check"], "deadline"))
    return sorted(out, key=lambda e: (e[1], e[0]))
def escape(s): return text(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")
def fold(line):
    """RFC 5545: lines of at most 75 bytes, each further piece starting with a space. A letter is never cut in two."""
    out, piece, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > (75 if not out else 74): out.append(piece); piece, size = "", 0
        piece += ch; size += n
    return "\r\n ".join(out + [piece])
def calendar(listing, stamp):
    """The list's dates as an iCalendar file that Google Calendar and Outlook can open. stamp: when it was made, such as '20261226T160000Z'."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Undoc//What must my bank do//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:" + escape(f"RBI dates for {listing['plural']}")]
    for summary, when, r, proof, check, what in events(listing["groups"], listing["day"]):
        end = (date.fromisoformat(when) + timedelta(days=1)).isoformat(); uid = re.sub(r"[^A-Za-z0-9]+", "-", f"{r['number']}-{what}-{when}-{listing['kind']}")
        about = [r["title"], f"\u201c{proof}\u201d" if proof else "", "A person should check this answer first." if check else "", r["why"] + "." if r["verdict"] == MAYBE else "",
                 "Read by Patram, checked by Undoc. Look at the circular before you act on it."]
        lines += ["BEGIN:VEVENT", f"UID:{uid}@undoc", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{when.replace('-', '')}", f"DTEND;VALUE=DATE:{end.replace('-', '')}",
                  "SUMMARY:" + escape(summary + (" - check first" if check else "")), "DESCRIPTION:" + escape("\n".join(a for a in about if a)), "TRANSP:TRANSPARENT", "END:VEVENT"]
    return "\r\n".join(fold(l) for l in lines + ["END:VCALENDAR"]) + "\r\n"

if __name__ == "__main__":
    from pathlib import Path
    from evaluate import read_raw, stem
    from more_score import judged, keys
    from newest import with_both_keys
    from evaluate import Judge
    kind, paths = sys.argv[1], sys.argv[2:]
    more, main = {}, []
    for p in paths:
        lines = Path(p).read_text(encoding="utf-8").splitlines()
        if Path(p).name.startswith("more"): [more.setdefault(stem(f), []).extend(raw) for (f, v), raw in read_raw(lines).items() if v == "clean"]
        else: main += lines
    judge, key, results = with_both_keys(Judge), keys(), []
    for (name, variant), raw in read_raw(main).items():
        if variant != "clean": continue
        r = judge(name, raw); k = judge.key_for(name, r["number"]); fields = {x["field"]: x for x in r["fields"]}
        extra = judged(more[stem(name)], r, key.get(k["rbi_number"] if k else r["number"])) if stem(name) in more else []
        results.append(dict(r, more=extra, title=fields["subject"]["value"], date=one_date(fields["issue_date"]["value"]) or ""))
    out = listing(results, kind, date.today().isoformat())
    for g, rows in out["groups"].items():
        print(f"\n{g}: {len(rows)}")
        for r in rows: print(f"  {r['number']:24s} {r['next'] or r['start'] or '':10s} {'CHECK ' if r['check'] else ''}{r['why'][:110]}")
