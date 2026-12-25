"""The link between the page and Patram on Kaggle, tested with the stand-in instead of Patram. Needs requirements.txt, but no GPU.

python tests/test_bridge.py
"""
import sys, tempfile
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import requests
import bridge, standin
from bridge import Far, LinkLost, read_pdf
PORT, asked = 7871, []

def ask(*question): asked.append(1); return standin.ask(*question)
def fails(kind, what):
    try: what()
    except kind as e: return str(e)
    raise AssertionError(f"no {kind.__name__}")
folder = Path(tempfile.mkdtemp(prefix="undoc-link-")); standin.make_pdfs(folder); PDFS = sorted(folder.glob("practice/*"))
reader = bridge.serve(PORT); LINK = f"http://127.0.0.1:{PORT}/?key={reader.key}"; far = Far(LINK)

def test_only_the_right_link():
    assert "not the link" in fails(ValueError, lambda: Far("hello")) and "not the link" in fails(ValueError, lambda: Far(f"http://127.0.0.1:{PORT}/")) and fails(ValueError, lambda: Far("http://example.com/?key=x"))
    assert "does not accept the key" in fails(LinkLost, Far(LINK + "x").hello) and "does not answer" in fails(LinkLost, Far("http://127.0.0.1:9/?key=x").hello)
    for path in ("hello", "docs/abc"): assert requests.get(f"http://127.0.0.1:{PORT}/{path}", timeout=5).status_code == 403          # nothing without the key
    assert requests.post(f"http://127.0.0.1:{PORT}/docs?name=a&variant=clean", data=b"%PDF", timeout=5).status_code == 403

def test_loading_then_ready():
    assert far.hello() == ("loading", ""); reader.ask, reader.patram = ask, "ready"; assert far.hello() == ("ready", "")

def test_same_answers_as_without_the_link():
    plain = lambda raw: [{k: v for k, v in a.items() if k != "seconds"} for a in raw]
    for path, variant in ((PDFS[1], "clean"), (PDFS[2], "photo")): assert plain(far.read(path, path.stem.lower(), variant, lambda m: None)) == plain(read_pdf(path, path.stem.lower(), variant, standin.ask, lambda m: None))

def test_sent_twice_read_once():
    n = len(asked); far.read(PDFS[1], PDFS[1].stem.lower(), "clean", lambda m: None); assert len(asked) == n

def test_a_break_does_no_harm():
    """Every second request fails. The answers still arrive, and nothing is read twice."""
    real, calls, n = requests.request, [], len(asked)
    def shaky(*a, **k):
        calls.append(1)
        if len(calls) % 2: raise requests.ConnectionError("no connection")
        return real(*a, **k)
    requests.request = shaky
    try: raw = far.read(PDFS[3], PDFS[3].stem.lower(), "clean", lambda m: None)
    finally: requests.request = real
    assert raw and len(asked) - n == len(raw)

def test_other_version_is_refused():
    real, bridge.prints = bridge.prints, lambda: {"prompts.py": "something else"}
    try: r = requests.get(f"http://127.0.0.1:{PORT}/hello", headers={"X-Undoc-Key": reader.key}, timeout=5).json()
    finally: bridge.prints = real
    send, far._send = far._send, lambda *a, **k: r
    try: assert "another version" in fails(ValueError, far.hello)
    finally: far._send = send

def test_not_a_pdf():
    assert "could not use this PDF" in fails(RuntimeError, lambda: far._send("POST", "docs", 0, params=dict(name="a", variant="clean"), data=b"hello"))

if __name__ == "__main__":
    for name, test in [(n, f) for n, f in globals().items() if n.startswith("test_")]: test(); print("ok ", name)
