"""What happens when Patram keeps the printed line ends? The same 305 other amendments as in version_3_on_archive.py, once as they are, and once with the lines
broken as on a printed page (76 to 98 letters, another width for every circular). The new text has to be the same both times.

Version 3.1 (line_ends.py) was written with these circulars, so this shows what it repairs. It is not a test of it, and it says nothing about Patram.

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/line_ends_on_archive.py beat-the-giant/data          add a number for other line widths, and "show" to see the wrong texts
"""
import contextlib, io, random, runpy, sys, textwrap
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); args = sys.argv[1:]; sys.argv = sys.argv[:2]
from line_ends import doubt, short_starts, unwrap
from undoc_check import ACCEPT, action_of, settle
from undoc_check3 import check_wording, cut, new_text, same, verb_in
with contextlib.redirect_stdout(io.StringIO()): other = runpy.run_path(str(ROOT / "tests/version_3_on_archive.py"))
width, wrong = random.Random(int(next((a for a in args[1:] if a.isdigit()), 1))), []
total = {(how, version): Counter() for how in ("as it is", "printed line ends") for version in ("version 3", "version 3.1")}
for number, lines in other["circulars"].items():
    orders = [line for n, line, _ in other["orders"] if n == number]
    if not orders: continue
    w = width.randint(76, 98); whole = short_starts(lines)
    printed = [p for l in lines for p in textwrap.wrap(l, w, break_long_words=False) or [l]]
    for line in orders:
        act = action_of(verb_in(line).group(0)); order = dict(where=settle("", act, line), action=act, quote=line, pages=[1], begins=[], proven=True); want = cut([(1, l) for l in whole], whole.index(line))
        for how, page in (("as it is", lines), ("printed line ends", printed)):
            for version, copy in (("version 3", page), ("version 3.1", unwrap(page))):
                copy = [(1, l) for l in copy]; status, got, _, _ = check_wording(order, [copy, copy]); ok = same(got, want["text"])
                if version == "version 3.1" and status == ACCEPT and doubt(new_text(order, copy)["line"], got): status = "review"
                total[how, version]["to a person" if status != ACCEPT else "right" if ok else "wrong"] += 1
                if status == ACCEPT and not ok: wrong.append((how, version, number, line, want["text"], got))
print(f"{sum(total['as it is', 'version 3'].values())} orders for a new text\n\n{'':34s}{'right':>8s}{'wrong, no warning':>20s}{'to a person':>14s}")
for (how, version), n in total.items(): print(f"{how + ', ' + version:34s}{n['right']:8d}{n['wrong']:20d}{n['to a person']:14d}")
if "show" in args:
    for how, version, number, line, want, got in wrong:
        if version == "version 3.1": print(f"\n{number} ({how}): {line[-160:]}\n   it should be: {want[:100]} ... {want[-100:]}\n   it is:        {got[:100]} ... {got[-100:]}")
