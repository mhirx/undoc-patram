"""Put the current code into undoc-page.ipynb. Run this after changing any file, or Kaggle will run the old code.

python kaggle/pack.py
"""
import base64, io, json, re, textwrap, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; NOTEBOOK = ROOT / "kaggle/undoc-page.ipynb"
FILES = "app.py link.py page.html prompts.py patram.py read_circular.py undoc_check.py evaluate.py timeline.py damage.py archive.csv rbi-circulars-answer-key.csv rbi-changes-answer-key.csv".split()

buffer = io.BytesIO()
with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in FILES: z.writestr(zipfile.ZipInfo(f, (2026, 12, 24, 0, 0, 0)), (ROOT / f).read_bytes().replace(b"\r\n", b"\n"), zipfile.ZIP_DEFLATED)
packed = "\n".join(textwrap.wrap(base64.b64encode(buffer.getvalue()).decode(), 160)); nb = json.loads(NOTEBOOK.read_text(encoding="utf-8")); done = 0
for cell in nb["cells"]:
    source = "".join(cell["source"])
    if 'FILES = """' in source: cell["source"] = re.sub(r'FILES = """.*?"""', lambda m: f'FILES = """\n{packed}\n"""', source, flags=re.S).splitlines(keepends=True); done += 1
assert done == 1, "The notebook has no place for the files."
NOTEBOOK.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"); print(f"Packed {len(FILES)} files into {NOTEBOOK.name}")
