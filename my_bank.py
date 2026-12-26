"""What must my bank do? For one type of bank or company: the circulars that apply to it, with their dates and the sentences that prove them.

Made only from answers that Undoc already has: who must follow the circular and its start date (the first eight questions), who does not have to
follow it and the deadline (version 4). Patram reads nothing new. Plain rules, no AI.

A circular is only left out when an answer that Undoc accepted proves it. When Undoc is not sure, the circular is listed as "maybe", never dropped.
A list that leaves out a circular which applies is a silent error. A list with one circular too many costs a person a minute.
These are the rules. The list itself, with its dates and the calendar file, is made in my_bank_list.py. The score: my_bank_score.py.
"""
import re, unicodedata
from undoc_check import ABSTAIN, ACCEPT, READER, REVIEW, blank, text

KINDS = dict(commercial="Commercial bank", small_finance="Small finance bank", payments="Payments bank", regional_rural="Regional rural bank", local_area="Local area bank",
             urban_coop="Urban co-operative bank", rural_coop="Rural co-operative bank", nbfc="NBFC (non-banking financial company)", housing="Housing finance company",
             aifi="All India financial institution", arc="Asset reconstruction company")
PLURAL = dict(commercial="commercial banks", small_finance="small finance banks", payments="payments banks", regional_rural="regional rural banks", local_area="local area banks",
              urban_coop="urban co-operative banks", rural_coop="rural co-operative banks", nbfc="NBFCs", housing="housing finance companies", aifi="All India financial institutions",
              arc="asset reconstruction companies")
BANKS = ("commercial", "small_finance", "payments", "regional_rural", "local_area", "urban_coop", "rural_coop")
YES, MAYBE, NO, OUT, SOME_OF = "yes", "maybe", "no", "out", "some"          # SOME_OF: the type is named, but with a limit next to it
def every(v, kinds=tuple(KINDS)): return {k: v for k in kinds}

# ---------- who must follow it, read with plain rules ----------
SHORT = dict(sfb="small finance bank", pb="payments bank", rrb="regional rural bank", lab="local area bank", ucb="urban cooperative bank", stcb="state cooperative bank",
             dccb="district central cooperative bank", scb="scheduled commercial bank", psb="public sector bank", nbfc="non-banking financial company",
             hfc="housing finance company", aifi="all india financial institution", arc="asset reconstruction company")
def plain(s):
    """Lower case, one kind of dash, 'cooperative', and RBI's short names written out: 'UCBs' -> 'urban cooperative bank'. 'NBFC-UL' is only some NBFCs."""
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", unicodedata.normalize("NFKC", text(s)).lower())
    s = re.sub(r"co\s*-?\s*operative", "cooperative", s)
    s = re.sub(r"\bnbfcs?\s*-\s*([a-z0-9]+)", r"non-banking financial company only \1", s)            # NBFC-UL, NBFC-MFI: one layer or one kind of NBFC
    s = re.sub(r"\b(" + "|".join(SHORT) + r")s?\b", lambda m: SHORT[m.group(1)], s)
    return " ".join(s.split())

# The names of readers, the most exact first. Each one says for which types the circular applies (yes), or may apply (maybe).
# Built from the 459 other circulars of beat-the-giant and the 9 practice circulars. Since RBI's rulebooks of November 2025,
# "commercial banks" sometimes leaves out small finance, payments, regional rural and local area banks, so for these it is only "maybe".
PHRASES = [(re.compile(p), w) for p, w in [
    (r"small finance banks?", {"small_finance": YES}),
    (r"payments? banks?", {"payments": YES}),
    (r"regional rural banks?", {"regional_rural": YES}),
    (r"local area banks?", {"local_area": YES}),
    (r"(?:primary\s*\(?\s*urban\s*\)?|urban)\s*cooperative banks?|primary cooperative banks?", {"urban_coop": YES}),
    (r"(?:rural|state|(?:district\s+)?central)\s*cooperative banks?", {"rural_coop": YES}),
    (r"cooperative banks?", {"urban_coop": YES, "rural_coop": YES}),
    (r"all[- ]india financial institutions?|exim bank|export[- ]import bank of india|national housing bank|nabard|national bank for agriculture and rural development|"
     r"sidbi|small industries development bank of india|nabfid|national bank for financing infrastructure and development", {"aifi": YES}),
    (r"(?:scheduled\s+)?commercial banks?", {"commercial": YES, **every(MAYBE, ("small_finance", "payments", "regional_rural", "local_area"))}),
    (r"(?:public|private)\s+sector banks?|nationali[sz]ed banks?", {"commercial": YES}),
    (r"foreign banks?", {"commercial": MAYBE}),
    (r"scheduled banks?", {"commercial": YES, **every(MAYBE, BANKS[1:])}),
    (r"housing finance compan(?:y|ies)", {"housing": YES}),
    (r"non-?banking financial (?:compan(?:y|ies)|institutions?)", {"nbfc": YES, "housing": MAYBE}),
    (r"asset reconstruction compan(?:y|ies)", {"arc": YES}),
    (r"(?:core investment|mortgage guarantee) compan(?:y|ies)", {"nbfc": MAYBE}),
    (r"credit information compan(?:y|ies)|non-?operative financial holding compan(?:y|ies)|white label atm operators?|(?:mtss )?overseas principals?", {}),   # none of the eleven types
    (r"(?:category[- ]?i+ )?authori[sz]ed (?:dealers?|persons?)(?: category[- ]?i+)?(?: banks?)?|\bad (?:category|cat)[- ]?i+(?: banks?)?", {**every(MAYBE, BANKS), "nbfc": MAYBE}),
    (r"primary dealers?", {"commercial": MAYBE, "nbfc": MAYBE}),
    (r"\ball\s+(?:the\s+)?banks?\b|^\W*banks?\W*$", every(YES, BANKS)),
    (r"\b(?:regulated entit(?:y|ies)|res|entities regulated|lending institutions?|credit institutions?|financial institutions?|participants?|issuers?|operators?|"
     r"providers?|receiving offices?|lenders?|intermediar(?:y|ies))\b", every(MAYBE)),
    (r"\bbanks?\b|\bbanking compan(?:y|ies)", every(MAYBE, BANKS)),                            # some other banks: lead banks, agency banks, banks with a currency chest
    (r"\b(?:compan(?:y|ies)|institutions?|entit(?:y|ies)|corporations?|bureaus?)\b", every(MAYBE)),    # some other kind of company
]]
EXCEPT = re.compile(r"\b(?:excluding|other than|except(?:ing)?(?: for)?|but not|barring|not including|exclusive of)\b")
EXCEPT_END = re.compile(r"[);]|\ball\b|\binclud")
SEPARATOR = re.compile(r"[;,()/]|\band\b|\bor\b")
SOME = re.compile(r"\b(?:upper|middle|base|top) layer|\blayers?\b|\btier\b|\bwith\b|\bhaving\b|\bwhose\b|\bwhich\b|\bthat\b|\babove\b|\bbelow\b|\bup ?to\b|\bmore than\b|"
                  r"\bless than\b|\bexceeding\b|\bonly\b|\bcertain\b|\bselect(?:ed)?\b|\beligible\b|\bidentified\b|\bdesignated\b|\bsystemically\b|\bd-?sibs?\b|\bdeposit[- ]taking\b|"
                  r"\bnon-?deposit|\bconcerned\b|\blisted\b|\bunlisted\b|\bunder\b|\bsection\b|\bexempted\b|\bregistered\b|\bnot\b|\bsome\b|\bspecified\b|\bscheduled\b|\d|₹|\brs\b")

FILLER = {"all", "the", "of", "these", "those", "such", "to", "a", "an", "are", "is", "exempted", "exempt", "excluded", "excluding", "other", "than", "except", "excepting",
          "but", "barring", "including", "exclusive", "for"}
def segment(s, a, b):
    """The words next to a reader's name, up to the next comma, bracket, 'and' or 'or', without the name itself."""
    left = max([m.end() for m in SEPARATOR.finditer(s, 0, a)] or [0]); right = next((m.start() for m in SEPARATOR.finditer(s, b)), len(s))
    return s[left:a] + " " + s[b:right]
def bare(words): return all(w in FILLER for w in re.findall(r"[a-z0-9₹]+", words))           # the name stands alone: 'all small finance banks', not 'government owned NBFCs'
def reach(who, strict=False):
    """Who must follow it, read with plain rules: ({kind: {"yes", "maybe", "out"}}, named). named: some reader was understood at all.
    'out': the type is named on its own after 'excluding' or 'other than'. 'some': the type is named with a limit next to it, such as 'NBFCs in the Upper Layer'.
    strict: any other word next to the name gives "maybe". This is for 'who does not have to follow it', where a wrong "yes" would drop a circular."""
    s = plain(who); spans = []
    for m in EXCEPT.finditer(s):
        end = EXCEPT_END.search(s, m.end()); spans.append((m.start(), min(end.start() if end else len(s), m.end() + 100)))
    work, found, named = s, {}, False
    for rx, kinds in PHRASES:
        for m in rx.finditer(work):
            named = True; out = any(a <= m.start() < b for a, b in spans); next_to = segment(s, m.start(), m.end())
            some = not bare(next_to) if strict or out else bool(SOME.search(next_to))
            for k, v in kinds.items():
                if not out: found.setdefault(k, set()).add((SOME_OF if v == YES else MAYBE) if some else v)
                elif v == YES and not some: found.setdefault(k, set()).add(OUT)                 # a part of a type left out ('excluding foreign banks', 'other than RRBs in the north east') leaves the type in
        work = rx.sub(lambda m: " " * len(m.group(0)), work)
    return found, named
def from_who(who, kind):
    """yes, maybe or no for one type, from the answer to 'who must follow it' alone."""
    found, named = reach(who); got = found.get(kind, set())
    if OUT in got: return MAYBE if YES in got else NO                                          # 'excluding regional rural banks' beats the 'maybe' of 'commercial banks'
    if YES in got: return YES
    if got: return MAYBE
    return NO if named else MAYBE                                                              # other types are named, and this one is not
def left_out(exempt):
    """The types that do not have to follow it: {kind: "all" | "part"}. 'part' when only some of them are left out, or when the name may include them."""
    found, _ = reach(exempt, strict=True)
    return {k: "all" if YES in v else "part" for k, v in found.items() if v & {YES, MAYBE, SOME_OF}}

def rulebook_for(title):
    """The one type that a rulebook is for, from its title: 'Reserve Bank of India (Commercial Banks – Credit Risk Management) Directions, 2025' -> 'commercial'. Else ''.
    Of the 459 other circulars, 76 are rulebooks for commercial banks. All 76 are labelled as meant for commercial banks only, and 61 have a twin for small finance banks."""
    m = READER.search(text(title)); found = reach(m.group(1))[0] if m else {}; yes = [k for k, v in found.items() if YES in v]
    return yes[0] if len(yes) == 1 else ""
def verdict(applies, exempt, kind, title=None):
    """applies: Undoc's answer to 'who must follow it'. exempt: its answer to 'who does not have to follow it' (version 4), or None when that was not asked.
    title: its answer for the title. Each is a dict with value, status and quote. Returns (verdict, why, proof, check). check: an answer behind it went to a person."""
    who = applies["value"] if applies and applies["status"] != ABSTAIN else ""; check = bool(applies) and applies["status"] == REVIEW; proof = ""
    part = left_out(exempt["value"]).get(kind) if exempt and exempt["status"] in (ACCEPT, REVIEW) and not blank(exempt["value"]) else None
    if part == "all" and exempt["status"] == ACCEPT: return NO, f"{PLURAL[kind][0].upper() + PLURAL[kind][1:]} do not have to follow it", exempt["quote"], False       # a sentence says so
    if blank(who): v, why = MAYBE, "Undoc does not know who must follow it"
    else:
        v = from_who(who, kind); why = f"Who must follow it: {who}" if v != MAYBE else f"Who must follow it: {who}. Undoc cannot tell if this includes {PLURAL[kind]}"
        own = rulebook_for(title["value"]) if title and title["status"] == ACCEPT else ""; found = reach(who)[0]
        if v == MAYBE and own and own != kind and found.get(kind) == {MAYBE} and {k for k, s in found.items() if YES in s} == {own}:
            v, why = NO, f"Who must follow it: {who}. The title shows a rulebook for {PLURAL[own]}, and {PLURAL[kind]} have their own rulebooks"
        if v == NO and check: v, why = MAYBE, f"Who must follow it: {who}. A person must check this first"
    if part and v != NO:
        v, proof, check = MAYBE, exempt["quote"], check or exempt["status"] == REVIEW
        why = f"Who does not have to follow it: {exempt['value']}" + (". A person must check this" if exempt["status"] == REVIEW else f". This may include {PLURAL[kind]}")
    return v, why, proof, check
