"""Put the current code into both notebooks. Run this after changing any file, or Kaggle will run the old code.

python kaggle/pack.py
"""
import base64, io, json, re, textwrap, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; NOTEBOOKS = {
    # Patram on Kaggle for both the hosted browser page and the local Python app
    "undoc-model.ipynb": "bridge.py link.py prompts.py patram.py read_circular.py undoc_check.py damage.py more_fields.py wording.py undoc_check3.py quoted_names.py line_ends.py",
    # Patram and the page on Kaggle
    "undoc-page.ipynb": "app.py bridge.py link.py page.html prompts.py patram.py read_circular.py review.py undoc_check.py undoc_check_v1.py evaluate.py timeline.py damage.py wording.py undoc_check3.py line_ends.py quoted_names.py wording_score.py newest.py new_circulars.py every_change.py strict.py more_fields.py undoc_check4.py more_score.py my_bank.py my_bank_list.py archive.csv rbi-circulars-answer-key.csv rbi-changes-answer-key.csv rbi-wording-answer-key.csv newest-circulars-answer-key.csv newest-changes-answer-key.csv newest-wording-answer-key.csv more-answer-key.csv"}

for name, files in NOTEBOOKS.items():
    buffer = io.BytesIO(); files = files.split(); path = ROOT / "kaggle" / name
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files: z.writestr(zipfile.ZipInfo(f, (2026, 12, 24, 0, 0, 0)), (ROOT / f).read_bytes(), zipfile.ZIP_DEFLATED)
    packed = "\n".join(textwrap.wrap(base64.b64encode(buffer.getvalue()).decode(), 160)); nb = json.loads(path.read_text(encoding="utf-8")); done = 0
    for cell in nb["cells"]:
        source = "".join(cell["source"])
        if 'FILES = """' in source: cell["source"] = re.sub(r'FILES = """.*?"""', lambda m: f'FILES = """\n{packed}\n"""', source, flags=re.S).splitlines(keepends=True); done += 1
    assert done == 1, f"{name} has no place for the files."
    path.write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + "\n").encode()); print(f"Packed {len(files)} files into {name}")
