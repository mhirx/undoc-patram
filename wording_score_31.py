"""The score of version 3.1: wording_score.py with the lines of every paragraph put together first (line_ends.py).

python wording_score_31.py results/timeline.jsonl results/wording-timeline.jsonl
"""
import runpy
from pathlib import Path
import line_ends, undoc_check3

undoc_check3.add_wording = line_ends.add_wording                 # everything else is the locked version 3
runpy.run_path(str(Path(__file__).resolve().parent / "wording_score.py"), run_name="__main__")
