"""What does version 3.2 change? The same 305 other amendments as in version_3_on_archive.py. It shows every order that version 3.1 and version 3.2 decide
differently, so everyone can see which one is right. The last lines show version 3.2 when the lines are broken as on a printed page.

Version 3.2 (quoted_names.py) was written with these circulars, so this shows what it repairs. It is not a test of it, and it says nothing about Patram.

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/quoted_names_on_archive.py beat-the-giant/data          add numbers for other line widths, such as 1 2 3
"""
import contextlib, io, random, runpy, sys, textwrap
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); args = sys.argv[1:]; sys.argv = sys.argv[:2]
from line_ends import doubt, short_starts, unwrap
from quoted_names import plain, unclear
from undoc_check import ACCEPT, action_of, settle
from undoc_check3 import check_wording, new_text, same, verb_in
with contextlib.redirect_stdout(io.StringIO()): other = runpy.run_path(str(ROOT / "tests/version_3_on_archive.py"))

def judged(line, lines, names):
    """(accepted?, the new text, why a person has to look) for one order in one copy of the circular. names: version 3.2 instead of 3.1."""
    act = action_of(verb_in(line).group(0)); copy = [(1, plain(l) if names else l) for l in lines]
    status, new, why, _ = check_wording(dict(where=settle("", act, line), action=act, quote=line, pages=[1], begins=[], proven=True), [copy, copy])
    if status == ACCEPT: order = new_text(dict(where=settle("", act, line), action=act, quote=line), copy)["line"]; why = doubt(order, new) or (unclear(order) if names else "")
    return not why, new, why
short = lambda s: (s if len(s) < 150 else s[:90] + " ... " + s[-50:]).replace("\n", " / ")
orders, total, changed, whole = [(n, line) for n, line, _ in other["orders"]], Counter(), 0, {}
for number, line in orders:
    lines = unwrap(other["circulars"][number]); before, now = judged(line, lines, False), judged(line, lines, True); total["3.1", before[0]] += 1; total["3.2", now[0]] += 1; whole[number, line] = now
    if before[0] != now[0] or not same(before[1], now[1]): changed += 1; print(f"{number} {line[-200:]}\n   3.1: {'accepted' if before[0] else 'to a person'}: {short(before[1])}\n   3.2: {'accepted: ' + short(now[1]) if now[0] else 'to a person: ' + now[2]}\n")
print(f"{len(orders)} orders for a new text, {changed} decided differently\nversion 3.1: {total['3.1', True]} accepted, {total['3.1', False]} to a person\nversion 3.2: {total['3.2', True]} accepted, {total['3.2', False]} to a person")
for seed in [int(a) for a in args[1:] if a.isdigit()] or [1]:
    width, n = random.Random(seed), Counter()
    for number, lines in other["circulars"].items():
        mine = [line for k, line in orders if k == number]
        if not mine: continue
        w = width.randint(76, 98); printed = unwrap([p for l in lines for p in textwrap.wrap(l, w, break_long_words=False) or [l]])
        for line in mine:
            ok, new, _ = judged(line, printed, True); want = whole[number, line]; n["to a person" if not ok else "same" if same(new, want[1]) else "another text"] += 1
    print(f"version 3.2 with printed line ends (lines {seed}): {n['same']} accepted with the same text, {n['another text']} with another text, {n['to a person']} to a person")
