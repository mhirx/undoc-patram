"""Does every rule change get its own line in the list? The same 305 other amendments as in version_3_on_archive.py, when every order in them is listed.
It shows each change that version 2 puts together with another one, and that version 2.1 (every_change.py) gives to a person on a line of its own.

Version 2.1 was written with these circulars, so this shows what it repairs. It is not a test of it, and it says nothing about Patram.

git clone https://github.com/BiplawSingh/beat-the-giant
python tests/every_change_on_archive.py beat-the-giant/data
"""
import contextlib, io, json, re, runpy, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.argv = sys.argv[:2]
from every_change import add_lines
from quoted_names import plain
from undoc_check import action_of, check_changes
from undoc_check3 import verb_in
with contextlib.redirect_stdout(io.StringIO()): other = runpy.run_path(str(ROOT / "tests/version_3_on_archive.py"))

n = Counter()
for number, lines in other["circulars"].items():
    if not any(re.search(r"(?i)amendment", l) for l in lines[:12]): continue
    begin = next((i for i, l in enumerate(lines) if other["BEGIN"].search(l)), 4)
    listed = [dict(where=l[:v.start()].strip()[-160:], action=action_of(v.group(0)), order_line=l) for l in map(plain, lines[begin:]) for v in [verb_in(l)] if v]
    raw = [dict(prompt="changes", page=1, answer=json.dumps(dict(changes=listed), ensure_ascii=False))]; two = [dict(status=s, where=w, action=a, reason=why, quote=q) for s, w, a, why, q in check_changes([dict(changes=listed)])]
    extra = add_lines(dict(changes=two), raw)["changes"][len(two):]; n.update(amendments=1, orders=len(listed), lines=len(two), extra=len(extra), circulars=bool(extra))
    for c in extra: print(f"{number}: {c['quote'][:190]}")
print(f"\n{n['amendments']} amendments with {n['orders']} orders. Version 2 makes {n['lines']} lines from them. Version 2.1 adds {n['extra']} lines in {n['circulars']} circulars, all for a person.")
