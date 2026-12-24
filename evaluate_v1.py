"""The first result again: score saved answers with version 1 of the checks, as they were locked before the test.

python evaluate_v1.py results/test.jsonl
"""
import runpy, sys
from pathlib import Path
import undoc_check_v1

sys.modules["undoc_check"] = undoc_check_v1                     # evaluate.py is the same file for both versions
runpy.run_path(str(Path(__file__).resolve().parent / "evaluate.py"), run_name="__main__")
