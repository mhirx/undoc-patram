"""The link between the page and Patram on Kaggle, tested with the stand-in instead of Patram. Needs requirements.txt, but no GPU.

python tests/test_bridge.py
"""
import sys, tempfile
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import requests
from PIL import Image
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

def test_browser_permissions():
    origin = "https://mhirx.github.io"
    url = f"http://127.0.0.1:{PORT}"
    for path, method in (("/hello", "GET"), ("/docs", "POST")):
        headers = {"Origin": origin, "Access-Control-Request-Method": method,
                   "Access-Control-Request-Headers": "content-type,x-undoc-key"}
        response = requests.options(url + path, headers=headers, timeout=5)
        assert response.status_code == 200 and response.headers["access-control-allow-origin"] == origin
        headers["Origin"] = "https://example.org"
        assert requests.options(url + path, headers=headers, timeout=5).status_code == 400
    assert requests.get(url + "/hello", headers={"Origin": origin}, timeout=5).status_code == 403
    response = requests.get(url + "/hello", headers={"Origin": origin, "X-Undoc-Key": reader.key}, timeout=5)
    assert response.status_code == 200 and response.headers["access-control-allow-origin"] == origin

def test_loading_then_ready():
    assert far.hello() == ("loading", ""); reader.ask, reader.patram = ask, "ready"; assert far.hello() == ("ready", "")

def test_loading_for_a_long_time():
    """The page counts the minutes since the link was pasted, so it can say when Patram should have been ready."""
    import app, os, time
    desk = app.Desk(tempfile.mkdtemp(prefix="undoc-slow-")); reader.patram, before = "loading", reader.patram
    try:
        assert desk.connect(LINK) == "" and desk.state(0, "")["loading"] == 0; old = time.time() - 23 * 60 - 5; os.utime(desk.link_file, (old, old)); assert desk.state(0, "")["loading"] == 23
        reader.patram = "ready"; assert desk.connect(LINK) == "" and desk.state(0, "")["loading"] == 0
    finally: reader.patram = before; desk.far.replaced = True

def test_same_answers_as_without_the_link():
    plain = lambda raw: [{k: v for k, v in a.items() if k != "seconds"} for a in raw]
    for path, variant in ((PDFS[1], "clean"), (PDFS[2], "photo")): assert plain(far.read(path, path.stem.lower(), variant, lambda m: None)) == plain(read_pdf(path, path.stem.lower(), variant, standin.ask, lambda m: None))

def test_sent_twice_read_once():
    n = len(asked); far.read(PDFS[1], PDFS[1].stem.lower(), "clean", lambda m: None); assert len(asked) == n

def test_browser_followups():
    # Use the same PDF as the desktop test. The browser needs a separate job with the extra answers.
    path = PDFS[1]
    job = far._send("POST", "docs", 0, params=dict(name=path.stem.lower(), variant="clean", browser="true"), data=path.read_bytes())
    raw = far._fetch(lambda: job, lambda step: None)
    assert raw["primary"] and raw["more"] and isinstance(raw["words"], list)
    assert any(a["prompt"] == "more" for a in raw["more"])

def test_cancel_browser_upload():
    import threading, time
    path = PDFS[1]
    def send(id):
        params = dict(name="cancel-test", variant="clean", browser="true", upload_id=id)
        return far._send("POST", "docs", 0, params=params, data=path.read_bytes())["id"]
    def cancel(id): return far._send("POST", f"docs/{id}/cancel", 0)["status"]
    def state(id): return far._send("GET", f"docs/{id}", 0)
    early, running, queued = "a"*24, "b"*24, "c"*24
    assert requests.post(f"http://127.0.0.1:{PORT}/docs/{early}/cancel", timeout=5).status_code == 403
    assert cancel(early) == "cancelled" and state(send(early))["status"] == "cancelled"
    started, release, calls = threading.Event(), threading.Event(), []
    def slow(*args):
        calls.append(1)
        started.set()
        release.wait(10)
        return "{}"
    old, reader.ask = reader.ask, slow
    try:
        assert send(running) == running and started.wait(5)
        assert state(send(queued))["status"] == "waiting"
        assert cancel(queued) == cancel(running) == cancel(running) == "cancelled"
        release.set()
        for _ in range(100):
            if not (reader.folder / f"{running}.pdf").exists(): break
            time.sleep(.05)
        assert len(calls) == 1
        for id in (early, running, queued):
            assert not (reader.folder / f"{id}.pdf").exists()
            assert state(id)["status"] == "cancelled" and state(id)["raw"] is None
        assert far.hello() == ("ready", "")
    finally:
        release.set()
        reader.ask = old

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

def test_one_question_about_one_picture():
    """Patram gets exactly the picture and the question that the page sent. The same question again is not asked twice."""
    seen, before = [], reader.ask; reader.ask = lambda im, prompt, limit: seen.append((im.size, im.getpixel((3, 4)), prompt, limit)) or "Paragraph 49 – ₹200 crore"
    im = Image.new("RGB", (40, 30), "white"); im.putpixel((3, 4), (1, 2, 3))
    try: assert far.asks and [far.ask(im, "What is ₹200?", 50) for _ in range(2)] == ["Paragraph 49 – ₹200 crore"] * 2 and seen == [((40, 30), (1, 2, 3), "What is ₹200?", 50)]
    finally: reader.ask = before
    assert "could not use" in fails(RuntimeError, lambda: far._send("POST", "ask", 0, data=b"hello")) and requests.post(f"http://127.0.0.1:{PORT}/ask", data=b"{}", timeout=5).status_code == 403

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
