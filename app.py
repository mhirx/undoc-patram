"""Undoc: drop in RBI circulars, let Patram read them, and see which answers can be trusted.

python app.py                                 the page only: open saved results, no GPU needed
python app.py --patram                        with Patram (needs a GPU and HF_TOKEN)
python app.py results/practice.jsonl          start with saved results
"""
import csv, io, json, os, re, secrets, sys, threading, time, zipfile
from pathlib import Path
import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool
from damage import DAMAGE
from evaluate import CONDITIONS, HERE, Judge, evaluation, read_raw, stem
from read_circular import page_count, pdf_pages, read_circular
from timeline import timelines
from undoc_check import FIELDS

def ident(name): return stem(name) if name.lower().endswith(".pdf") else re.sub(r"[^a-z0-9]", "", name.lower())   # old results have the RBI number, not a file name
LIMIT_MB, LABELS = 60, dict(rbi_number="RBI number", reference_number="Reference number", issue_date="Issue date", subject="Title", applies_to="Who must follow it",
                            amends="Changes this document", replaces="Replaces this document", start_date="Starts on")

class Desk:
    """All circulars of this session. One worker reads them one by one, whether or not the page is open."""
    def __init__(self, folder):
        self.folder = Path(folder); (self.folder / "pdf").mkdir(parents=True, exist_ok=True); self.raw_file = self.folder / "raw_answers.jsonl"
        self.judge, self.lock, self.docs, self.raw, self.rev = Judge(), threading.RLock(), {}, {}, 0
        self.ask, self.patram, self.note, self.step, self.pace, self.boot = None, "absent", "", "", [], secrets.token_hex(4)
        if self.raw_file.exists(): self.open_results(self.raw_file.read_text(encoding="utf-8").splitlines())
        threading.Thread(target=self._work, daemon=True).start()

    # ---------- adding files ----------
    def _touch(self, d): self.rev += 1; d["rev"] = self.rev
    def _put(self, name, variant, **more):
        k = f"{variant}/{ident(name)}"; d = self.docs.setdefault(k, dict(id=k, file=name, variant=variant, order=len(self.docs))); d.update(more); self._touch(d); return d
    def add(self, name, data):
        """A PDF, a ZIP of PDFs, or saved results. Returns what happened, in words the page can show."""
        name = re.sub(r"[^\w .()-]", "_", Path(name.replace("\\", "/")).name)[-120:]; low = name.lower()
        if low.endswith(".zip"):
            try: z = zipfile.ZipFile(io.BytesIO(data)); inside = [i for i in z.infolist() if not i.is_dir() and not Path(i.filename).name.startswith((".", "_")) and "__MACOSX" not in i.filename]
            except zipfile.BadZipFile: return [f"{name} is damaged. Make the ZIP again and drop it here."]
            saved = [i for i in inside if i.filename.lower().endswith("raw_answers.jsonl")]; pdfs = [i for i in inside if i.filename.lower().endswith(".pdf")]
            if saved: return self.add("raw_answers.jsonl", z.read(saved[0]))
            if not pdfs: return [f"{name} has no PDFs in it."]
            if sum(i.file_size for i in pdfs) > 400e6: return [f"{name} is too big. Split it into smaller ZIPs."]
            return [m for i in pdfs for m in self.add(i.filename, z.read(i))]
        if low.endswith(".jsonl"):
            try: n = self.open_results(data.decode("utf-8").splitlines())
            except (ValueError, KeyError): return [f"{name} is not a results file from Undoc."]
            return [f"Opened saved results for {n} circulars."]                # the page counts these separately
        if not low.endswith(".pdf"): return [f"{name} was skipped. Undoc reads PDF files."]
        if not data[:1024].lstrip().startswith(b"%PDF"): return [f"{name} is not a real PDF. Download it again from the RBI site."]
        with self.lock:
            old = self.docs.get(f"clean/{ident(name)}")
            if old and old["status"] != "failed" and (old["result"] or old.get("path")): return [f"{name} is already here."]
        path = self.folder / "pdf" / (stem(name) + ".pdf"); path.write_bytes(data)
        try: pages = page_count(path)
        except Exception: return [f"{name} could not be opened. It may be damaged or locked with a password."]
        with self.lock: self._put(name, "clean", status="waiting", pages=pages, path=str(path), result=None)
        return []
    def count(self): return sum(d["variant"] == "clean" and d["status"] in ("waiting", "reading", "done") for d in list(self.docs.values()))
    def again(self, variant):
        """Read every clean circular once more, as a damaged copy."""
        with self.lock:
            todo = [d for d in list(self.docs.values()) if d["variant"] == "clean" and d.get("path") and f"{variant}/{ident(d['file'])}" not in self.docs]
            for d in todo: self._put(d["file"], variant, status="waiting", pages=d["pages"], path=d["path"], result=None)
        return len(todo)
    def stop(self):
        with self.lock:
            for k in [k for k, d in self.docs.items() if d["status"] == "waiting"]: self.docs.pop(k)
            self.rev += 1
    def open_results(self, lines):
        groups = read_raw(lines)
        with self.lock:
            for (name, variant), raw in groups.items():
                d = self._put(name, variant, pages=max(a.get("pages", a["page"]) for a in raw), status="done"); self.raw[d["id"]] = raw; d["result"] = self.judge(name, raw); d["seconds"] = round(sum(a.get("seconds", 0) for a in raw)); self._touch(d)
        self._save(); return len({name for name, _ in groups})

    # ---------- reading ----------
    def _work(self):
        while True:
            with self.lock: d = next((d for d in sorted(self.docs.values(), key=lambda d: d["order"]) if d["status"] == "waiting"), None) if self.ask else None
            if not d: time.sleep(0.5); continue
            with self.lock: d["status"] = "reading"; self._touch(d)
            t = time.time()
            try:
                pages = pdf_pages(d["path"])
                if d["variant"] in DAMAGE: pages = [DAMAGE[d["variant"]](p, stem(d["file"]), i) for i, p in enumerate(pages, 1)]
                raw = [dict(a, file=d["file"], variant=d["variant"]) for a in read_circular(pages, self.ask, lambda m: setattr(self, "step", m))]
                if all(a["answer"].startswith("ERROR") for a in raw): raise RuntimeError(raw[0]["answer"])
                result = self.judge(d["file"], raw)
                with self.lock: self.raw[d["id"]] = raw; d.update(status="done", result=result, seconds=round(time.time() - t)); self.pace.append((time.time() - t) / len(pages)); self._touch(d)
                self._save()
            except Exception as e:
                with self.lock: d.update(status="failed", error=f"{type(e).__name__}: {e}"[:300]); self._touch(d)
            self.step = ""
    def _save(self):
        with self.lock: text = "".join(json.dumps(a, ensure_ascii=False) + "\n" for raw in self.raw.values() for a in raw)
        part = self.raw_file.with_suffix(".part"); part.write_text(text, encoding="utf-8"); part.replace(self.raw_file)

    # ---------- showing ----------
    def state(self, since, boot):
        with self.lock:
            docs = list(self.docs.values()); fresh = boot != self.boot; done = [d for d in docs if d["status"] == "done"]; now = next((d for d in docs if d["status"] == "reading"), None)
            left = sum(d["pages"] for d in docs if d["status"] in ("waiting", "reading")); pace = sum(self.pace[-8:]) / len(self.pace[-8:]) if self.pace else 0
            show = lambda d: {k: d.get(k) for k in ("id", "file", "variant", "order", "status", "pages", "seconds", "error", "result")}
            return dict(boot=self.boot, rev=self.rev, patram=self.patram, note=self.note, ids=[d["id"] for d in docs], docs=[show(d) for d in docs if fresh or d["rev"] > since],
                        now=dict(id=now["id"], file=now["file"], step=self.step) if now else None, waiting=sum(d["status"] == "waiting" for d in docs), left=round(left * pace),
                        can_repeat=any(d.get("path") and d["variant"] == "clean" for d in docs), labels=LABELS, conditions=CONDITIONS, evaluation=evaluation([dict(d["result"], variant=d["variant"]) for d in done]))
    def timeline(self, day):
        with self.lock: done = [dict(d["result"], id=d["id"]) for d in sorted(self.docs.values(), key=lambda d: d["order"]) if d["status"] == "done" and d["variant"] == "clean"]
        return timelines(done, day)
    def export(self):
        """Everything in one ZIP: raw answers, every verdict, every rule change and the scores."""
        def sheet(head, rows): f = io.StringIO(); w = csv.writer(f); w.writerow(head); w.writerows(rows); return "\ufeff" + f.getvalue()
        yes = lambda v: "" if v is None else "right" if v else "wrong"
        with self.lock: done = [d for d in self.docs.values() if d["status"] == "done"]; raw = "".join(json.dumps(a, ensure_ascii=False) + "\n" for r in self.raw.values() for a in r)
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("raw_answers.jsonl", raw)
            z.writestr("answers.csv", sheet(["file", "condition", "rbi_number", "question", "undoc_status", "undoc_answer", "reason", "proof", "undoc_right", "patram_alone", "patram_right"],
                       [[d["file"], CONDITIONS[d["variant"]], d["result"]["number"], LABELS[x["field"]], x["status"], x["value"], x["reason"], x["quote"], yes(x["ok"]), x["alone"], yes(x["alone_ok"])] for d in done for x in d["result"]["fields"]]))
            z.writestr("changes.csv", sheet(["file", "condition", "rbi_number", "where", "action", "undoc_status", "reason", "proof", "right"],
                       [[d["file"], CONDITIONS[d["variant"]], d["result"]["number"], c["where"], c["action"], c["status"], c["reason"], c["quote"], yes(c["ok"])] for d in done for c in d["result"]["changes"]]))
            z.writestr("evaluation.json", json.dumps(evaluation([dict(d["result"], variant=d["variant"]) for d in done]), indent=1))
        return b.getvalue()

def make_app(desk):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    @app.get("/")
    def page(): return FileResponse(HERE / "page.html", media_type="text/html", headers={"Cache-Control": "no-store"})
    @app.get("/state")
    def state(since: int = 0, boot: str = ""): return JSONResponse(desk.state(since, boot), headers={"Cache-Control": "no-store"})
    @app.get("/timeline")
    def timeline(day: str): return JSONResponse(desk.timeline(day) if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else [], headers={"Cache-Control": "no-store"})
    @app.post("/upload")
    async def upload(request: Request, name: str):
        data = await request.body()
        if len(data) > LIMIT_MB * 1e6: return dict(added=0, messages=[f"{name} is over {LIMIT_MB} MB. Split it into smaller files."])
        before = desk.count(); messages = await run_in_threadpool(desk.add, name, data)
        return dict(added=0 if messages and messages[0].startswith("Opened") else desk.count() - before, messages=messages)
    @app.post("/again")
    def again(variant: str): return dict(added=desk.again(variant) if variant in DAMAGE else 0)
    @app.post("/stop")
    def stop(): desk.stop(); return dict(ok=True)
    @app.get("/undoc-results.zip")
    def results(): return Response(desk.export(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="undoc-results.zip"', "Cache-Control": "no-store"})
    return app

def start(folder="undoc-session", port=7860):
    """Starts the page in the background and returns the desk."""
    desk = Desk(folder); desk.page = make_app(desk); server = uvicorn.Server(uvicorn.Config(desk.page, host="127.0.0.1", port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):
        if server.started: return desk
        time.sleep(0.1)
    raise RuntimeError(f"The page did not start on port {port}. Restart the session and run again.")

def load_patram(desk, token):
    desk.patram = "loading"
    try: import patram; patram.load(token); desk.ask, desk.patram = patram.ask, "ready"
    except Exception as e: desk.patram, desk.note = "failed", f"{type(e).__name__}: {str(e)[:300]}"; raise

def keep_running(desk):
    """Keeps the Kaggle session busy, so it does not stop while Patram is reading. Shows one line per finished circular."""
    shown, last = 0, time.time()
    while True:
        done = sum(d["status"] in ("done", "failed") for d in list(desk.docs.values())); total = len(desk.docs)
        if done != shown or time.time() - last > 240: print(time.strftime("%H:%M"), f"{done} of {total} read" if total else "waiting for your files", flush=True); shown, last = done, time.time()
        time.sleep(5)

if __name__ == "__main__":
    desk = start(); print("Open http://127.0.0.1:7860")
    for path in [a for a in sys.argv[1:] if not a.startswith("--")]: print(*desk.add(Path(path).name if path.endswith((".zip", ".pdf")) else "raw_answers.jsonl", Path(path).read_bytes()))
    if "--patram" in sys.argv: load_patram(desk, os.environ["HF_TOKEN"])
    while True: time.sleep(60)
