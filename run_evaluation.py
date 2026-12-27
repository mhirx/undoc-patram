"""Runs every evaluation on Patram's saved answers and prints the results. No GPU, nothing to install.

python run_evaluation.py              every test in the README, in its order
python run_evaluation.py benchmark    the same, with the public RBI dataset cloned into the folder "benchmark" (see README).
                                      Its scorer needs pydantic: pip install -r requirements.txt

Each test is one of the scripts below, so each one can also be run on its own. Every check, score and answer key that they use
was locked before its test (LOCKED.md), and tests/test_checks.py fails if a locked file changes.
"""
import os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = [
    ("The trade-off: accuracy among accepted answers against the share sent to a person", ["tradeoff.py"]),
    ("The first test: 28 circulars, version 1 of the checks", ["evaluate_v1.py", "results/test.jsonl"]),
    ("Stress test: the same 28 as a phone photo, an old fax and with an office stamp", ["evaluate_v1.py", "results/test.jsonl", "results/stress.jsonl"]),
    ("The fair test of version 2: 12 new circulars on the capital rule", ["new_circulars.py", "results/timeline.jsonl"]),
    ("Version 2, version 2.1 and the strict checks on every saved test", ["versions.py"]),
    ("The 12 newest circulars: one fair test of every locked check", ["fresh.py", "results/fresh.jsonl", "results/more-fresh.jsonl"]),
    ("New texts, word for word: versions 3, 3.1 and 3.2", ["new_texts.py"]),
    ("Five more answers (version 4)", ["more_score.py", "results/more-test.jsonl", "results/test.jsonl", "results/timeline.jsonl", "results/december.jsonl"]),
    ("What must my bank do?", ["my_bank_score.py", "results/test.jsonl", "results/timeline.jsonl", "results/more-test.jsonl"]),
    ("Which version applies today? 448 days of the capital rule", ["timeline_score.py", "results/timeline.jsonl", "results/test.jsonl"]),
    ("Is 'Patram alone' fair? Three ways to pick one answer", ["baselines.py", "results/test.jsonl", "results/stress.jsonl"]),
    ("Practice: the 9 circulars the checks were built with (not a test)", ["evaluate.py", "results/practice.jsonl"]),
]

def run(title, args):
    print(f"\n{'=' * 100}\n{title}\n$ python {' '.join(args)}\n{'=' * 100}", flush=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")                      # the same letters on every computer, also when the output goes to a file
    t = time.time(); r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    print(r.stdout.rstrip() or "(no output)")
    if r.returncode: print(f"FAILED with exit code {r.returncode}\n{r.stderr[-1500:]}")
    return r.returncode == 0, time.time() - t

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tests = list(TESTS)
    if "benchmark" in sys.argv[1:]: tests.insert(2, ("The public RBI dataset: 28 circulars with answers written by someone else", ["benchmark.py", "benchmark"]))
    start, results = time.time(), [run(title, args) for title, args in tests]
    failed = [title for (title, _), (ok, _) in zip(tests, results) if not ok]
    print(f"\n{'=' * 100}\n{len(tests) - len(failed)} of {len(tests)} evaluations ran in {time.time() - start:.0f} seconds." + (f" Failed: {'; '.join(failed)}" if failed else ""))
    if "benchmark" not in sys.argv[1:]: print("The public RBI dataset is not included. To add it, clone it as shown in the README, install requirements.txt, and run: python run_evaluation.py benchmark")
    sys.exit(1 if failed else 0)
