"""The link between the page and Patram: Patram runs on Kaggle. Undoc runs in the browser or on your computer.

On Kaggle (kaggle/undoc-model.ipynb), Reader reads one PDF after the other and keeps the answers until the page has fetched them.
The hosted browser client requests the follow-up answers in the same job.
On your computer, Far sends a PDF and asks every 2 seconds how far it is. No request takes long, so a short break in the connection does no harm.
The page can also send one picture with one question (Far.ask). Version 3 uses that to copy the exact new wording of a rule.
The link holds a secret key. Without it, nobody can use Patram.
"""
import base64, hashlib, io, json, re, secrets, tempfile, threading, time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import requests, uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from damage import DAMAGE
from read_circular import pdf_pages, read_circular

HERE, LIMIT_MB = Path(__file__).parent, 60
READING = ("prompts.py", "read_circular.py", "damage.py", "undoc_check.py")            # these decide what Patram sees and what it is asked
def prints(): return {f: hashlib.sha256((HERE / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in READING}
def read_pdf(path, name, variant, ask, say):
    """Patram's raw answers for one circular, read as it is or as a bad copy. The name decides the damage, so the same page always gets the same damage."""
    pages = pdf_pages(path)
    if variant in DAMAGE: pages = [DAMAGE[variant](p, name, i) for i, p in enumerate(pages, 1)]
    return read_circular(pages, ask, say)
def run(page, port):
    """Starts a web page or the reader in the background."""
    server = uvicorn.Server(uvicorn.Config(page, host="127.0.0.1", port=port, log_level="error")); threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):
        if server.started: return
        time.sleep(0.1)
    raise RuntimeError(f"Port {port} is in use or did not start. Stop the other program that uses it, or restart, and run again.")

# ---------- on Kaggle ----------
class ReadCancelled(Exception):
    """The user cancelled this document between model calls."""

class Reader:
    """One worker, because Patram can only read one page at a time."""
    def __init__(self):
        self.key, self.docs, self.lock, self.ask, self.patram, self.note = secrets.token_urlsafe(16), {}, threading.Lock(), None, "loading", ""
        self.folder = Path(tempfile.mkdtemp(prefix="undoc-")); threading.Thread(target=self._work, daemon=True).start()
    def add(self, name, variant, data, browser=False, upload_id=None):
        """The same PDF sent twice is read once, so the page can send it again when it got no reply."""
        # Browser clients choose an ID before upload, so a cancellation can arrive before the PDF.
        if upload_id is not None and (not browser or not re.fullmatch("[a-f0-9]{24}", upload_id)):
            raise ValueError("Invalid browser upload ID")
        id = upload_id or hashlib.sha256(f"{name}|{variant}|{browser}|".encode() + data).hexdigest()[:24]
        with self.lock:
            if id not in self.docs or self.docs[id]["status"] == "failed":
                (self.folder / f"{id}.pdf").write_bytes(data); self.docs[id] = dict(id=id, name=name, variant=variant, browser=browser, status="waiting", step="waiting", raw=None, error="")
        return id
    def cancel_upload(self, id):
        with self.lock:
            d = self.docs.get(id)
            if d is None:
                # Remember the cancellation if the upload request is still in transit.
                self.docs[id] = dict(id=id, browser=True, status="cancelled", step="", raw=None, error="")
                return "cancelled"
            if not d.get("browser"): return "unknown"
            if d["status"] in ("reading", "waiting"):
                if d["status"] == "waiting": (self.folder / f"{id}.pdf").unlink(missing_ok=True)
                d.update(status="cancelled", step="", raw=None)
            return d["status"]

    def question(self, prompt, limit, data):
        """One question about one picture. The same question sent twice is asked once."""
        id = hashlib.sha256(f"{limit}|{prompt}|".encode() + data).hexdigest()[:24]
        with self.lock:
            if id not in self.docs or self.docs[id]["status"] == "failed":
                (self.folder / f"{id}.pdf").write_bytes(data); self.docs[id] = dict(id=id, name="question", variant="clean", question=(prompt, limit), status="waiting", step="waiting", raw=None, error="")
        return id
    def _work(self):
        while True:
            with self.lock:
                d = next((doc for doc in self.docs.values() if doc["status"] == "waiting"), None) if self.ask else None
                if d: d["status"] = "reading"
            if not d: time.sleep(0.2); continue
            path = self.folder / f"{d['id']}.pdf"
            def step(message):
                with self.lock:
                    if d["status"] == "cancelled": raise ReadCancelled()
                    d["step"] = message
            def ask(*args):
                if d["status"] == "cancelled": raise ReadCancelled()
                return self.ask(*args)
            try:
                if d.get("question"): raw = ask(Image.open(io.BytesIO(path.read_bytes())).convert("RGB"), *d["question"])
                elif d.get("browser") and d["variant"] == "clean":
                    raw = browser_read(path, ask, step)
                else: raw = read_pdf(path, d["name"], d["variant"], ask, step)
                with self.lock:
                    if d["status"] != "cancelled": d.update(raw=raw, status="done")
            except ReadCancelled:
                pass
            except Exception as e:
                with self.lock:
                    if d["status"] != "cancelled": d.update(status="failed", error=f"{type(e).__name__}: {e}"[:300])
            finally:
                path.unlink(missing_ok=True)

def make_reader_app(reader):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=["https://mhirx.github.io"],
                       allow_methods=["GET", "POST"], allow_headers=["X-Undoc-Key", "Content-Type"])
    def check(request):
        if not secrets.compare_digest(request.headers.get("X-Undoc-Key", "").encode(), reader.key.encode()): raise HTTPException(403)
    @app.get("/", response_class=PlainTextResponse)
    def hint(): return "This is Patram for Undoc. Do not open this link: copy all of it and paste it into the Undoc browser or desktop app."
    @app.get("/state")
    def state(): return dict(ok=True)                                                  # link.py asks this to see whether the address works
    @app.get("/hello")
    def hello(request: Request): check(request); return dict(patram=reader.patram, note=reader.note, prints=prints(), asks=True, cancel_upload=True)
    @app.post("/docs")
    async def add(request: Request, name: str, variant: str, browser: bool = False, upload_id: str = None):
        check(request); data = await request.body()
        if len(data) > LIMIT_MB * 1e6 or not data[:1024].lstrip().startswith(b"%PDF") or variant not in {"clean", *DAMAGE}: raise HTTPException(400)
        try: return dict(id=reader.add(name[:200], variant, data, browser, upload_id))
        except ValueError: raise HTTPException(400) from None
    @app.post("/docs/{id}/cancel")
    def cancel(request: Request, id: str):
        check(request)
        if not re.fullmatch("[a-f0-9]{24}", id): raise HTTPException(400)
        return dict(status=reader.cancel_upload(id))
    @app.post("/ask")
    async def question(request: Request):
        check(request); body = await request.body()
        try:
            if len(body) > LIMIT_MB * 1e6: raise ValueError
            q = json.loads(body); data = base64.b64decode(q["picture"], validate=True); prompt, limit = str(q["prompt"]), int(q["limit"]); Image.open(io.BytesIO(data)).verify()
            if not 0 < len(prompt) < 8000 or not 0 < limit <= 4000: raise ValueError
        except Exception: raise HTTPException(400)
        return dict(id=reader.question(prompt, limit, data))
    @app.get("/docs/{id}")
    def look(request: Request, id: str): check(request); d = reader.docs.get(id); return {k: d[k] for k in ("status", "step", "raw", "error")} if d else dict(status="unknown")
    return app

def serve(port=7870):
    """Starts the Kaggle side. Its address and its key together are the link for the page."""
    reader = Reader(); reader.page = make_reader_app(reader); run(reader.page, port); return reader

def load_patram(desk, token):
    """For a page or a reader on the same computer as Patram."""
    desk.patram, desk.note = "loading", ""
    try: import patram; patram.load(token); desk.ask, desk.patram = patram.ask, "ready"
    except BaseException as e: desk.patram, desk.note = "failed", "Loading was stopped." if isinstance(e, KeyboardInterrupt) else f"{type(e).__name__}: {str(e)[:300]}"; raise

def keep_running(desk):
    """Keeps the Kaggle session busy, so it does not stop while Patram is reading. Shows one line per finished circular."""
    shown, last = 0, time.time()
    while True:
        jobs = [d for d in list(desk.docs.values()) if d["status"] != "cancelled"]
        done = sum(d["status"] in ("done", "failed") for d in jobs); total = len(jobs)
        if done != shown or time.time() - last > 240: print(time.strftime("%H:%M"), f"{done} of {total} read" if total else "waiting for your files", flush=True); shown, last = done, time.time()
        time.sleep(5)

# ---------- on your computer ----------
class LinkLost(Exception): """Patram on Kaggle does not answer."""

class Far:
    """Patram behind the link from Kaggle."""
    def __init__(self, link):
        self.replaced = self.asks = False; u = urlsplit(link.strip()); self.key = parse_qs(u.query).get("key", [""])[0]; self.base = f"{u.scheme}://{u.netloc}{u.path.rstrip('/')}/"
        if not (u.scheme == "https" or u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost")) or not u.netloc or not self.key:
            raise ValueError("This is not the link from Kaggle. Copy all of it, also the part after key=.")
    def _send(self, how, what, wait, **more):
        """One short request. If the connection is broken, it tries again for as long as wait says (in seconds)."""
        end = time.time() + wait
        while True:
            try:
                r = requests.request(how, self.base + what, headers={"X-Undoc-Key": self.key}, timeout=(10, 300 if how == "POST" else 20), **more)
                if r.status_code == 200: return r.json()
                if r.status_code == 403: raise LinkLost("Kaggle does not accept the key in this link. Copy the newest link.")
                if r.status_code == 400: raise RuntimeError("Kaggle could not use this PDF or picture.")
            except (requests.RequestException, ValueError): pass
            if self.replaced or time.time() >= end: raise LinkLost("Kaggle does not answer. Is the notebook still running?")
            time.sleep(3)
    def hello(self):
        """Is Patram loading, ready or failed? ValueError: the notebook has other questions or reading steps than this page."""
        r = self._send("GET", "hello", 0)
        if r["prints"] != prints(): raise ValueError("The notebook on Kaggle is another version than this page. Import the newest undoc-model.ipynb and run it again.")
        self.asks = bool(r.get("asks")); return r["patram"], r["note"]                   # an older notebook reads circulars, but takes no single questions
    def _fetch(self, send, say):
        """Sends one job and waits for its answer. After a break it goes on where it was, because Kaggle keeps the answers."""
        id = None
        while True:
            r = self._send("GET", f"docs/{id}", 90) if id else dict(status="unknown")
            if r["status"] == "unknown": id = send()["id"]; continue
            if r["status"] == "done": return r["raw"]
            if r["status"] == "failed": raise RuntimeError(r["error"])
            say(r["step"]); time.sleep(2)
    def read(self, path, name, variant, say):
        """Sends one PDF and waits for its answers."""
        data = Path(path).read_bytes(); return self._fetch(lambda: self._send("POST", "docs", 90, params=dict(name=name, variant=variant), data=data), say)
    def ask(self, picture, prompt, limit=1024):
        """Asks Patram one question about one picture: the same as patram.ask, but over the link."""
        b = io.BytesIO(); picture.save(b, "PNG"); body = json.dumps(dict(prompt=prompt, limit=limit, picture=base64.b64encode(b.getvalue()).decode())).encode()
        return self._fetch(lambda: self._send("POST", "ask", 90, data=body), lambda m: None)

def browser_read(path, ask, say):
    # Select additional Patram prompts for a browser client. Return raw model responses only.
    from more_fields import read_more
    from wording import orders_of, read_wording
    from quoted_names import read_on
    from undoc_check import check_changes, read_json
    pages = pdf_pages(path)
    raw = read_circular(pages, ask, say)
    def answers(prompt):
        return [read_json(a["answer"]) for a in raw if a["prompt"] == prompt]
    changes = [dict(status=s, where=w, action=a, quote=q)
               for s, w, a, _, q in check_changes(answers("changes"), answers("changes_across"))]
    orders = orders_of(raw, changes)
    extra = read_more(pages, ask, say)
    words = read_wording(pages, orders, ask, say) if orders else []
    if words: words.extend(read_on(pages, orders, ask, words, say))
    return dict(primary=raw, more=extra, words=words)
