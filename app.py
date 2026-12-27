"""Undoc: drop in RBI circulars, let Patram read them, and see which answers can be trusted.

python app.py                                 the page. Paste the link from kaggle/undoc-model.ipynb into it, and Patram reads on Kaggle
python app.py --open                          the same, and opens it in the browser
python app.py --all --open                    every saved answer of Patram from results/, no GPU needed: the page as it was after all our tests
python app.py results/practice.jsonl          start with some saved results, no GPU needed (also several files, and results/wording-*.jsonl)
python app.py --patram                        with Patram on this computer (needs a GPU and HF_TOKEN)
python app.py --no-wording                    Patram reads the circulars, but does not copy the new wordings (version 3)

After a circular is read, Patram also answers five more questions about it (version 4, more_fields.py): department, Act, deadline, who is exempt, changed numbers.
"What must my bank do?" lists the circulars for one type of bank or company, with their dates and a calendar file (my_bank.py, my_bank_list.py). Patram reads nothing new for it.
"""
import csv, importlib.util, io, json, os, re, secrets, sys, threading, time, webbrowser, zipfile
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
import pypdfium2 as pdfium
import undoc_check, undoc_check_v1
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool
from bridge import Far, LinkLost, keep_running, load_patram, read_pdf, run
from damage import DAMAGE
from evaluate import CONDITIONS, HERE, Judge, evaluation, read_raw, stem
from every_change import add_lines
from more_fields import read_more
from more_score import LABELS4, judged as judge_more, keys as more_keys
from my_bank import KINDS
from my_bank_list import calendar, listing
from new_circulars import lists
from newest import with_both_keys
from quoted_names import add_wording, missing_page, read_on
from read_circular import PDF, page_count, pdf_pages
from review import look_up, merge, name_of, settled, shown, tally, tidy
from strict import strict
from timeline import changed_words, timelines
from undoc_check import ACCEPT, FIELDS, REVIEW, flat
from undoc_check3 import same
from wording import orders_of, read_wording
from wording_score import Wordings, count

def ident(name): return stem(name) if name.lower().endswith(".pdf") else re.sub(r"[^a-z0-9]", "", name.lower())   # old results have the RBI number, not a file name
LIMIT_MB, LABELS = 60, dict(rbi_number="RBI number", reference_number="Reference number", issue_date="Issue date", subject="Title", applies_to="Who must follow it",
                            amends="Changes this document", replaces="Replaces this document", start_date="Starts on")

def recount(r, raw, rows):
    """The score of the rule changes, counted as in new_circulars.py: the same right change listed twice is no mistake, and a change that is not in the list at all is one. r["lost"] has their names."""
    if not r["change_score"]: return r
    (said, gone), (verdicts, lost), _ = lists(r, raw, rows); changes, missed = [dict(c, ok=v != "wrong", again=v == "again") for c, v in zip(r["changes"], verdicts)], [k for k in rows if k["change_no"] != "0"]
    for c in (c for c, v in zip(changes, verdicts) if v == "right"): hit = next(k for k in missed if lists(dict(changes=[c]), (), [k])[1][0] == ["right"]); missed = [k for k in missed if k is not hit]          # every line is one change
    return dict(r, changes=changes, lost=[w["name"] for w in lost], change_score=dict(r["change_score"], alone_wrong=said.count("wrong") + len(gone), wrong=sum(c["status"] == ACCEPT and not c["ok"] for c in changes) + len(lost),
                                                                                      review=sum(c["status"] == REVIEW for c in changes), missed=[f"{k['where']} {k['action']}" for k in missed]))
def strictly(r):
    """The result with the strict switch on (strict.py), and the score that belongs to it: no rule change and no new text is accepted without a person."""
    s, n = strict(r), r.get("wording_score")
    if r["change_score"]: s["change_score"] = dict(r["change_score"], right=0, wrong=len(r["lost"]), review=len(r["changes"]))
    if n: s["wording_score"] = dict(n, right=0, wrong=0, review=n["total"] - n["missed"])
    return s
def copied_from(line, copied):
    """The page of a sentence that stands only in Patram's copies of the pages: [first, last]."""
    return next(([a["page"]] * 2 for a in copied if a["prompt"] == "page" and flat(line) in flat(a["answer"])), None)

def first_judge():
    """The same judge with version 1 of the checks, which gave the first result on the 28 test circulars. The page shows both scores."""
    spec = importlib.util.spec_from_file_location("evaluate_first", HERE / "evaluate.py"); first = importlib.util.module_from_spec(spec); sys.modules["undoc_check"] = undoc_check_v1
    try: spec.loader.exec_module(first)
    finally: sys.modules["undoc_check"] = undoc_check
    return first.Judge()

@lru_cache(maxsize=80)
def picture(path, name, variant, page):
    """One page as Patram saw it: the same size, and for a bad copy the same damage."""
    with PDF:
        pdf = pdfium.PdfDocument(path)
        try: im = pdf[page - 1].render(scale=150 / 72).to_pil().convert("RGB")
        finally: pdf.close()
    if variant in DAMAGE: im = DAMAGE[variant](im, stem(name), page)
    b = io.BytesIO(); im.save(b, "JPEG", quality=80); return b.getvalue()

class Desk:
    """All circulars of this session. One worker reads them one by one, whether or not the page is open."""
    def __init__(self, folder, copy=True):
        self.copy = copy
        self.folder = Path(folder); (self.folder / "pdf").mkdir(parents=True, exist_ok=True); self.raw_file, self.word_file, self.review_file, self.link_file = (self.folder / n for n in ("raw_answers.jsonl", "wording.jsonl", "reviews.jsonl", "link.txt"))
        self.strict_file = self.folder / "strict.txt"; self.strict = self.strict_file.exists() and self.strict_file.read_text(encoding="utf-8").strip() == "on"
        self.judge, self.first, self.lock, self.docs, self.raw, self.rev, self.said = with_both_keys(Judge), first_judge(), threading.RLock(), {}, {}, 0, {}
        self.ask, self.far, self.patram, self.note, self.step, self.pace, self.boot = None, None, "absent", "", "", [], secrets.token_hex(4)
        self.words, self.gave_up, self.whole, self.copying, self.right_words = {}, set(), set(), None, with_both_keys(Wordings)        # version 3: Patram's copies of the new wordings
        self.more_file, self.more, self.more_skip, self.asking, self.more_key = self.folder / "more.jsonl", {}, set(), None, more_keys()     # version 4: five more answers
        if self.more_file.exists(): self.open_more(self.more_file.read_text(encoding="utf-8").splitlines())
        if self.word_file.exists(): self.open_wordings(self.word_file.read_text(encoding="utf-8").splitlines())
        if self.raw_file.exists(): self.open_results(self.raw_file.read_text(encoding="utf-8").splitlines())
        if self.review_file.exists():
            try: self.open_reviews(self.review_file.read_text(encoding="utf-8").splitlines())
            except (ValueError, KeyError, TypeError): print("The saved reviews could not be read, so the page starts without them.")
        for path in sorted((self.folder / "pdf").glob("*.pdf")): self.add(path.name, path.read_bytes())      # PDFs from before: ready for the stress test, or still to be read
        threading.Thread(target=self._work, daemon=True).start(); threading.Thread(target=self._watch, daemon=True).start()

    # ---------- Patram on Kaggle ----------
    def connect(self, address):
        """Links this page to Patram on Kaggle. Returns "" or what is wrong, in words the page can show."""
        try: far = Far(address); patram, note = far.hello()
        except (ValueError, LinkLost) as e: return str(e)
        with self.lock:
            if self.far: self.far.replaced = True                              # stop trying the old link
            self.far, self.patram, self.note = far, patram, note
        self.link_file.write_text(address.strip(), encoding="utf-8"); return ""
    def _watch(self):
        """Every few seconds: is Patram on Kaggle loading, ready or gone? If it answers again, reading goes on by itself."""
        missed = 9
        if self.link_file.exists():                                            # the link from last time: that notebook may still be running
            try: self.far, self.patram, self.note = Far(self.link_file.read_text(encoding="utf-8")), "lost", "Trying the link from last time."
            except ValueError: pass
        while True:
            far = self.far
            if not far: time.sleep(1); continue
            try: (patram, note), missed = far.hello(), 0
            except (ValueError, LinkLost) as e: patram, note, missed = "lost", str(e), missed + 1
            if self.far is far and (missed == 0 or missed > 3): self.patram, self.note = patram, note
            time.sleep(4)
    def loading(self):
        """For how many minutes has Patram been loading? Counted from the moment the link was pasted, also after a restart of this page."""
        return int(time.time() - self.link_file.stat().st_mtime) // 60 if self.far and self.patram == "loading" and self.link_file.exists() else 0

    # ---------- adding files ----------
    def _touch(self, d): self.rev += 1; d["rev"] = self.rev
    def _put(self, name, variant, **more):
        k = f"{variant}/{ident(name)}"; d = self.docs.setdefault(k, dict(id=k, file=name, variant=variant, order=len(self.docs))); d.update(more); self._touch(d); return d
    def add(self, name, data, dropped=False):
        """A PDF, a ZIP of PDFs, or saved results. Returns what happened, in words the page can show.
        dropped: a person added it on the page, so the stress test may read it again."""
        name = re.sub(r"[^\w .()-]", "_", Path(name.replace("\\", "/")).name)[-120:]; low = name.lower()
        if low.endswith(".zip"):
            try: z = zipfile.ZipFile(io.BytesIO(data)); inside = [i for i in z.infolist() if not i.is_dir() and not Path(i.filename).name.startswith((".", "_")) and "__MACOSX" not in i.filename]
            except zipfile.BadZipFile: return [f"{name} is damaged. Make the ZIP again and drop it here."]
            saved = [i for i in inside if i.filename.lower().endswith("raw_answers.jsonl")]; pdfs = [i for i in inside if i.filename.lower().endswith(".pdf")]
            more = [i for n in ("wording.jsonl", "reviews.jsonl", "more.jsonl") for i in inside if i.filename.lower().endswith(n) and i.file_size]
            if saved: return self.add("raw_answers.jsonl", z.read(saved[0])) + [m for i in more for m in self.add(i.filename.rsplit("/", 1)[-1], z.read(i))]
            if not pdfs: return [f"{name} has no PDFs in it."]
            if sum(i.file_size for i in pdfs) > 400e6: return [f"{name} is too big. Split it into smaller ZIPs."]
            return [m for i in pdfs for m in self.add(i.filename, z.read(i), dropped)]
        if low.endswith(".jsonl"):
            try:
                lines = data.decode("utf-8").splitlines(); first = json.loads(next((l for l in lines if l.strip()), "{}"))
                if isinstance(first, dict) and "shown" in first: return [f"Opened {self.open_reviews(lines)} answers checked by a person."]
                if isinstance(first, dict) and "reading" in first: return [f"Opened the new wordings of {self.open_wordings(lines)} circulars."]
                if isinstance(first, dict) and first.get("prompt") in ("more", "act_again", "limits_again"): return [f"Opened the five more answers of {self.open_more(lines)} circulars."]
                n = self.open_results(lines)
            except (ValueError, KeyError, TypeError): return [f"{name} is not a results file from Undoc."]
            return [f"Opened saved results for {n} circulars."]                # the page counts these separately
        if not low.endswith(".pdf"): return [f"{name} was skipped. Undoc reads PDF files."]
        if not data[:1024].lstrip().startswith(b"%PDF"): return [f"{name} is not a real PDF. Download it again from the RBI site."]
        with self.lock:
            old = self.docs.get(f"clean/{ident(name)}")
            if old and old["status"] != "failed" and old.get("path"):
                if dropped and not old.get("dropped"): old["dropped"] = True; self._touch(old)          # a person added it: the stress test may read it again
                return [f"{name} is already here."]
        path = self.folder / "pdf" / (stem(name) + ".pdf"); path.write_bytes(data)
        try: pages = page_count(path)
        except Exception: return [f"{name} could not be opened. It may be damaged or locked with a password."]
        with self.lock:
            old = self.docs.get(f"clean/{ident(name)}")
            if old and old["status"] == "done" and old["result"]:                # its saved answers are here: keep the PDF only for the stress test
                old["path"] = str(path); old["dropped"] = old.get("dropped") or dropped; self._touch(old); return [f"{name} was read before, so it is not read again. It is ready for the stress test."]
            d = self._put(name, "clean", status="waiting", pages=pages, path=str(path), result=None); d["dropped"] = d.get("dropped") or dropped
        return []
    def count(self): return sum(d["variant"] == "clean" and d["status"] in ("waiting", "reading", "done") for d in list(self.docs.values()))
    def again(self, variant):
        """Read every circular that a person added on the page once more, as a damaged copy. Circulars only opened from saved results are left as they are."""
        with self.lock:
            todo = [d for d in list(self.docs.values()) if d["variant"] == "clean" and d.get("path") and d.get("dropped") and f"{variant}/{ident(d['file'])}" not in self.docs]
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
                d = self._put(name, variant, pages=max(a.get("pages", a["page"]) for a in raw), status="done"); self.raw[d["id"]] = raw; d.update(self._judged(name, raw, self.words.get(d["id"], ()))); d["seconds"] = round(sum(a.get("seconds", 0) for a in raw)); self._touch(d)
        self._save(); return len({name for name, _ in groups})

    def open_wordings(self, lines):
        """Patram's copies of new wordings, saved earlier."""
        groups = read_raw(lines)
        with self.lock:
            for (name, variant), a in groups.items():
                k = f"{variant}/{ident(name)}"; self.words[k] = a; self.whole.discard(k); d = self.docs.get(k)
                if d and d["status"] == "done": d.update(self._judged(d["file"], self.raw[k], a)); self._touch(d)
            self._save_words()
        return len(groups)
    def open_more(self, lines):
        """Patram's answers to the five more questions, saved earlier (version 4)."""
        groups = read_raw(lines)
        with self.lock:
            for (name, variant), a in groups.items():
                k = f"clean/{ident(name)}"; self.more[k] = a; d = self.docs.get(k)
                if d and d["status"] == "done": d.update(self._judged(d["file"], self.raw[k], self.words.get(k, ()))); self._touch(d)
            self._save_more()
        return len(groups)
    def _judged(self, name, raw, copied=()):
        """The verdicts of version 2, the new wordings next to the rule changes (version 3), and an extra line for every change that is not in the list (version 2.1).
        Next to them the result of the fair test: "first" with version 1 for the 28 test circulars, "fair" with version 2 for the new ones on the capital rule. The later checks were written after those tests."""
        two = look_up(self.judge(name, raw), raw); key = self.judge.key_for(name, two["number"]); rows = self.judge.changes.get(key["rbi_number"], []) if key else []
        r = look_up(add_lines(add_wording(two, raw, copied), raw, copied), raw)
        for c in r["changes"][len(two["changes"]):]: c.update(extra=True, wordings=[], page=c["page"] or copied_from(c["quote"], copied))
        r = recount(r, raw, rows)
        if copied and key: r, missing = self.right_words(key, r); r["wording_score"] = dict(count(r, missing))
        for w in (w for c in r["changes"] for w in c["wordings"]):                     # what Patram left out or added when it was asked for the new text itself
            if w["status"] == ACCEPT and w["alone"] and not same(w["alone"], w["text"]): w["against"] = changed_words(w["alone"], w["text"])
        extra = self.more.get(f"clean/{ident(name)}") if all(a.get("variant", "clean") == "clean" for a in raw) else None      # version 4, only for the clean pages that Patram read
        r["more"] = judge_more(extra, two, self.more_key.get(key["rbi_number"] if key else two["number"])) if extra else []
        return dict(result=r, first=self.first(name, raw) if r["group"] == "test" else None, fair=recount(two, raw, rows) if r["group"] == "timeline" else None)
    def _result(self, d):
        """The verdicts that count now. The strict switch changes them, but never what Patram said."""
        return strictly(d["result"]) if self.strict and d["result"] else d["result"]
    def switch(self, on):
        """The strict switch: the answers that were wrong most often always go to a person. It is still on after a restart."""
        with self.lock:
            self.strict = bool(on); self.strict_file.write_text("on" if on else "off", encoding="utf-8")
            for d in self.docs.values(): self._touch(d)
    def path_of(self, d):
        """The PDF of a circular. A bad copy has the same PDF as the clean one."""
        path = d.get("path") or self.docs.get(f"clean/{ident(d['file'])}", {}).get("path"); return path if path and Path(path).exists() else None

    # ---------- a person settles what Undoc sent to review ----------
    def open_reviews(self, lines):
        """A person's answers, saved earlier. Each one belongs to one circular, one page condition and exactly what the person saw."""
        got = [json.loads(l) for l in lines if l.strip()]; got = [dict(p, id=f"{p['variant']}/{ident(p['file'])}", answer=tidy(p["item"], p["answer"])) for p in got]
        with self.lock:
            for p in got:
                k = p.pop("id"); self.said[k] = [q for q in self.said.get(k, []) if (q["item"], q["shown"]) != (p["item"], p["shown"])] + [p]
                if k in self.docs: self._touch(self.docs[k])
            self._save_reviews()
        return len(got)
    def review(self, ask):
        """A person confirms or corrects one answer that Undoc sent to review, or takes that back. Returns "" when it is saved, else what is wrong, in words the page can show."""
        with self.lock:
            d = self.docs.get(str(ask.get("id"))); r = self._result(d) if d and d.get("result") else None
            x = next((x for x in r["fields"] + r["changes"] if x["status"] == REVIEW and name_of(x) == ask.get("item") and shown(x) == ask.get("shown")), None) if r else None
            if not x: return "This answer has changed since the page showed it. Reload the page and try again."
            mine = [p for p in self.said.get(d["id"], []) if (p["item"], p["shown"]) != (name_of(x), shown(x))]
            if not ask.get("undo"):
                try: mine.append(dict(file=d["file"], variant=d["variant"], item=name_of(x), shown=shown(x), answer=tidy(name_of(x), ask.get("answer")), at=time.strftime("%Y-%m-%d %H:%M")))
                except ValueError as e: return str(e)
            self.said[d["id"]] = mine; self._touch(d); self._save_reviews()
        return ""
    def _save_reviews(self):
        with self.lock:
            part = self.review_file.with_suffix(".part"); part.write_text(self._reviews(), encoding="utf-8"); part.replace(self.review_file)
    def _reviews(self): return "".join(json.dumps(p, ensure_ascii=False) + "\n" for k in sorted(self.said) for p in self.said[k])
    def _merged(self, d):
        """The result as the page shows it: Undoc's verdicts, and a person's answers next to them."""
        r = self._result(d); key = self.judge.key_for(d["file"], r["number"])
        return merge(r, self.said.get(d["id"], []), key, self.judge.changes.get(key["rbi_number"], []) if key else [])

    # ---------- reading ----------
    def _work(self):
        while True:
            with self.lock: d = next((d for d in sorted(self.docs.values(), key=lambda d: d["order"]) if d["status"] == "waiting"), None) if self.ask or self.far and self.patram == "ready" else None
            if not d:
                if not self._ask_more() and not self._copy_wording(): time.sleep(0.5)          # nothing to read: Patram answers the five more questions, then copies new wordings
                continue
            with self.lock: d["status"] = "reading"; self._touch(d)
            t = time.time()
            try:
                what, say, far = (d["path"], stem(d["file"]), d["variant"]), lambda m: setattr(self, "step", m), self.far
                raw = [dict(a, file=d["file"], variant=d["variant"]) for a in (far.read(*what, say) if far else read_pdf(*what, self.ask, say))]
                if all(a["answer"].startswith("ERROR") for a in raw): raise RuntimeError(raw[0]["answer"])
                judged = self._judged(d["file"], raw)
                with self.lock: self.raw[d["id"]] = raw; d.update(judged, status="done", seconds=round(time.time() - t)); self.pace.append((time.time() - t) / max(d["pages"], 1)); self._touch(d)
                self._save()
            except LinkLost as e:                                              # it waits in the queue until Kaggle answers again
                with self.lock:
                    d["status"] = "waiting"; self._touch(d)
                    if self.far is far: self.patram, self.note = "lost", str(e)
            except Exception as e:
                with self.lock: d.update(status="failed", error=f"{type(e).__name__}: {e}"[:300]); self._touch(d)
            self.step = ""
    def _copy_wording(self):
        """Version 3: for the next circular that changes rules, Patram copies the pages with the new wordings twice. False when there is nothing to do."""
        far = self.far; ask = (self.ask or (far.ask if far and self.patram == "ready" and far.asks else None)) if self.copy else None; d, orders = None, []
        with self.lock:
            for x in sorted(self.docs.values(), key=lambda d: d["order"]) if ask else []:
                if x["variant"] != "clean" or x["status"] != "done" or x["id"] in self.whole or x["id"] in self.gave_up or not x.get("path"): continue
                orders = orders_of(self.raw[x["id"]], [c for c in x["result"]["changes"] if not c.get("extra")]); old = self.words.get(x["id"])
                if orders and (not old or missing_page(orders, old)): d = x; break
                self.words.setdefault(x["id"], []); self.whole.add(x["id"])    # it orders no new wording, or every page with a new wording is copied
        if not d: return False
        self.copying = d["id"]
        try:
            pages, say = pdf_pages(d["path"]), lambda m: setattr(self, "step", m); old = self.words.get(d["id"]) or read_wording(pages, orders, ask, say)
            got = [dict(a, file=d["file"], variant="clean") for a in old + read_on(pages, orders, ask, old, say)]
            if all(a["answer"].startswith("ERROR") for a in got): raise RuntimeError(got[0]["answer"])
            with self.lock: self.words[d["id"]] = got; self.whole.add(d["id"]); d.update(self._judged(d["file"], self.raw[d["id"]], got)); self._touch(d); self._save_words()
        except LinkLost as e:                                                  # it goes on when Kaggle answers again
            with self.lock:
                if self.far is far: self.patram, self.note = "lost", str(e)
        except Exception as e: self.gave_up.add(d["id"]); print(f"The new wording in {d['file']} was not copied. {type(e).__name__}: {str(e)[:300]}")
        self.copying, self.step = None, ""; return True
    def _ask_more(self):
        """Version 4: Patram answers five more questions about the next circular that was read. False when there is nothing to do."""
        far = self.far; ask = self.ask or (far.ask if far and self.patram == "ready" and far.asks else None); d = None
        with self.lock:
            d = next((x for x in sorted(self.docs.values(), key=lambda d: d["order"]) if ask and x["variant"] == "clean" and x["status"] == "done" and x.get("path") and x["id"] not in self.more and x["id"] not in self.more_skip), None)
        if not d: return False
        self.asking = d["id"]
        try:
            got = [dict(a, file=d["file"], variant="clean") for a in read_more(pdf_pages(d["path"]), ask, lambda m: setattr(self, "step", m))]
            if all(a["answer"].startswith("ERROR") for a in got): raise RuntimeError(got[0]["answer"])
            with self.lock: self.more[d["id"]] = got; d.update(self._judged(d["file"], self.raw[d["id"]], self.words.get(d["id"], ()))); self._touch(d); self._save_more()
        except LinkLost as e:                                                  # it goes on when Kaggle answers again
            with self.lock:
                if self.far is far: self.patram, self.note = "lost", str(e)
        except Exception as e: self.more_skip.add(d["id"]); print(f"The five more answers about {d['file']} were not read. {type(e).__name__}: {str(e)[:300]}")
        self.asking, self.step = None, ""; return True
    def _save_more(self):
        with self.lock: text = self._mores()
        part = self.more_file.with_suffix(".part"); part.write_text(text, encoding="utf-8"); part.replace(self.more_file)
    def _mores(self): return "".join(json.dumps(a, ensure_ascii=False) + "\n" for lines in self.more.values() for a in lines)
    def _save_words(self):
        with self.lock: text = self._wordings()
        part = self.word_file.with_suffix(".part"); part.write_text(text, encoding="utf-8"); part.replace(self.word_file)
    def _wordings(self): return "".join(json.dumps(a, ensure_ascii=False) + "\n" for lines in self.words.values() for a in lines)
    def _save(self):
        with self.lock: text = "".join(json.dumps(a, ensure_ascii=False) + "\n" for raw in self.raw.values() for a in raw)
        part = self.raw_file.with_suffix(".part"); part.write_text(text, encoding="utf-8"); part.replace(self.raw_file)

    # ---------- showing ----------
    def state(self, since, boot):
        with self.lock:
            docs = list(self.docs.values()); fresh = boot != self.boot; done = [d for d in docs if d["status"] == "done"]; now = next((d for d in docs if d["status"] == "reading"), None) or self.docs.get(self.copying) or self.docs.get(self.asking)
            left = sum(d["pages"] for d in docs if d["status"] in ("waiting", "reading")); pace = sum(self.pace[-8:]) / len(self.pace[-8:]) if self.pace else 0
            merged = {d["id"]: dict(self._merged(d), variant=d["variant"]) for d in done}
            show = lambda d: dict({k: d.get(k) for k in ("id", "file", "variant", "order", "status", "pages", "seconds", "error", "rev")}, result=merged.get(d["id"]), pdf=bool(d.get("path")), dropped=bool(d.get("dropped")))
            return dict(boot=self.boot, rev=self.rev, patram=self.patram, loading=self.loading(), far=bool(self.far), note=self.note, ids=[d["id"] for d in docs], docs=[show(d) for d in docs if fresh or d["rev"] > since],
                        now=dict(id=now["id"], file=now["file"], step=self.step) if now else None, waiting=sum(d["status"] == "waiting" for d in docs), left=round(left * pace),
                        can_repeat=any(d.get("path") and d["variant"] == "clean" for d in docs), labels=LABELS, conditions=CONDITIONS, evaluation=evaluation([dict(self._result(d), variant=d["variant"]) for d in done]),
                        reviews=tally(merged.values()), first=evaluation([dict(d["first"], variant=d["variant"]) for d in done if d.get("first")]), fair=evaluation([dict(d["fair"], variant=d["variant"]) for d in done if d.get("fair")]), strict=self.strict, pictures=True, labels4=LABELS4)
    def timeline(self, day):
        with self.lock: done = [dict(settled(self._merged(d)), id=d["id"]) for d in sorted(self.docs.values(), key=lambda d: d["order"]) if d["status"] == "done" and d["variant"] == "clean"]
        return timelines(done, day, self.strict)                            # made with a person's answers where Undoc asked for one
    def my_bank(self, kind, day):
        """What must my bank do? The circulars for one type of bank or company, in order of their dates. Made with a person's answers where Undoc asked for one."""
        with self.lock: done = [dict(settled(self._merged(d)), id=d["id"]) for d in sorted(self.docs.values(), key=lambda d: d["order"]) if d["status"] == "done" and d["variant"] == "clean"]
        return listing(done, kind, day)
    def export(self):
        """Everything in one ZIP: raw answers, every verdict, every rule change, the scores, and what a person decided (reviews.jsonl, and the person_ columns)."""
        def sheet(head, rows): f = io.StringIO(); w = csv.writer(f); w.writerow(head); w.writerows(rows); return "\ufeff" + f.getvalue()
        yes = lambda v: "" if v is None else "right" if v else "wrong"
        with self.lock:
            done = [dict(self._merged(d), file=d["file"], variant=d["variant"]) for d in self.docs.values() if d["status"] == "done"]
            raw = "".join(json.dumps(a, ensure_ascii=False) + "\n" for r in self.raw.values() for a in r); reviews, copied, asked = self._reviews(), self._wordings(), self._mores()
        person = lambda x: x.get("person") or dict(kind="", answer=None, ok=None)
        said = lambda x: "" if not person(x)["kind"] else person(x)["answer"] or "not stated"
        place = lambda c, k: (person(c)["answer"] or {}).get(k, "")
        score = evaluation(done)
        for v, t in tally(done).items(): score[v].update(person=t, strict=self.strict)
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("raw_answers.jsonl", raw)
            if reviews: z.writestr("reviews.jsonl", reviews)
            if copied:
                z.writestr("wording.jsonl", copied)
                z.writestr("wording.csv", sheet(["file", "rbi_number", "where", "action", "undoc_status", "reason", "order", "new_wording", "right", "patram_alone_right"],
                           [[d["file"], d["number"], w["where"], c["action"], w["status"] if c["status"] != REVIEW else REVIEW, w["reason"], w["order"], w["text"], yes(w.get("ok")), yes(w.get("alone_ok"))] for d in done for c in d["changes"] for w in c.get("wordings", [])]))
            z.writestr("answers.csv", sheet(["file", "condition", "rbi_number", "question", "undoc_status", "undoc_answer", "reason", "proof", "undoc_right", "patram_alone", "patram_right", "person", "person_answer", "person_right"],
                       [[d["file"], CONDITIONS[d["variant"]], d["number"], LABELS[x["field"]], x["status"], x["value"], x["reason"], x["quote"], yes(x["ok"]), x["alone"], yes(x["alone_ok"]), person(x)["kind"], said(x), yes(person(x)["ok"])] for d in done for x in d["fields"]]))
            z.writestr("changes.csv", sheet(["file", "condition", "rbi_number", "where", "action", "undoc_status", "reason", "proof", "right", "person", "person_where", "person_action", "person_right"],
                       [[d["file"], CONDITIONS[d["variant"]], d["number"], c["where"], c["action"], c["status"], c["reason"], c["quote"], yes(c["ok"]), person(c)["kind"], place(c, "where"), place(c, "action"), yes(person(c)["ok"])] for d in done for c in d["changes"]]))
            if asked:
                z.writestr("more.jsonl", asked)
                z.writestr("more.csv", sheet(["file", "rbi_number", "question", "undoc_status", "undoc_answer", "reason", "proof", "undoc_right", "patram_alone", "patram_right"],
                           [[d["file"], d["number"], LABELS4[x["field"]], x["status"], x["value"], x["reason"], x["quote"], yes(x["ok"]), x["alone"], yes(x["alone_ok"])] for d in done if d["variant"] == "clean" for x in d.get("more", [])]))
            z.writestr("evaluation.json", json.dumps(score, indent=1))
        return b.getvalue()

def make_app(desk):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    @app.get("/")
    def page(): return FileResponse(HERE / "page.html", media_type="text/html", headers={"Cache-Control": "no-store"})
    @app.get("/state")
    def state(since: int = 0, boot: str = ""): return JSONResponse(desk.state(since, boot), headers={"Cache-Control": "no-store"})
    @app.get("/timeline")
    def timeline(day: str): return JSONResponse(desk.timeline(day) if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else [], headers={"Cache-Control": "no-store"})
    @app.get("/bank")
    def bank(kind: str = "", day: str = ""): return JSONResponse(desk.my_bank(kind, day) if kind in KINDS and re.fullmatch(r"\d{4}-\d\d-\d\d", day) else {}, headers={"Cache-Control": "no-store"})
    @app.get("/bank.ics")
    def bank_calendar(kind: str = "", day: str = ""):
        if kind not in KINDS or not re.fullmatch(r"\d{4}-\d\d-\d\d", day): return Response(status_code=404)
        return Response(calendar(desk.my_bank(kind, day), time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())), media_type="text/calendar; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="rbi-dates-{kind}.ics"', "Cache-Control": "no-store"})
    @app.post("/upload")
    async def upload(request: Request, name: str):
        data = await request.body()
        if len(data) > LIMIT_MB * 1e6: return dict(added=0, messages=[f"{name} is over {LIMIT_MB} MB. Split it into smaller files."])
        before = desk.count(); messages = await run_in_threadpool(desk.add, name, data, True)
        return dict(added=0 if messages and messages[0].startswith("Opened") else desk.count() - before, messages=messages)
    @app.post("/again")
    def again(variant: str): return dict(added=desk.again(variant) if variant in DAMAGE else 0)
    @app.post("/strict")
    def strict_switch(on: bool): desk.switch(on); return dict(strict=desk.strict)
    @app.post("/stop")
    def stop(): desk.stop(); return dict(ok=True)
    @app.post("/connect")
    async def connect(request: Request):
        origin, body = request.headers.get("origin"), await request.body()
        if origin and urlsplit(origin).netloc != request.headers.get("host"): return Response(status_code=403)              # only this page may choose where the PDFs go
        return dict(message=await run_in_threadpool(desk.connect, body[:2000].decode("utf-8", "replace")))
    @app.post("/review")
    async def review(request: Request):
        body = await request.body()
        try: ask = json.loads(body) if len(body) < 20000 else None
        except ValueError: ask = None
        return dict(message=await run_in_threadpool(desk.review, ask) if isinstance(ask, dict) else "This answer could not be read. Try again.")
    @app.get("/pdf")
    def pdf(id: str):
        d = desk.docs.get(id); path = desk.path_of(d) if d else None
        if not path: return Response("This PDF is not on the computer that runs the page.", status_code=404, media_type="text/plain")
        return FileResponse(path, media_type="application/pdf", headers={"Cache-Control": "no-store"})
    @app.get("/picture")
    def page_picture(id: str, page: int = 1):
        variant, _, name = id.partition("/"); d = desk.docs.get(id) or desk.docs.get(f"clean/{name}"); path = desk.path_of(d) if d else None        # a bad copy can be looked at before Patram reads it
        if not path or not 1 <= page <= d["pages"]: return Response(status_code=404)
        return Response(picture(path, d["file"], variant, page), media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})
    @app.get("/undoc-results.zip")
    def results(): return Response(desk.export(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="undoc-results.zip"', "Cache-Control": "no-store"})
    return app

def load_saved(desk):
    """Every saved answer of Patram in results/: first the readings, then the five more answers and the copied new texts.
    Then the PDFs in circulars/, so that the page shows their pages. They were read before, so they are not read again."""
    files = sorted((HERE / "results").glob("*.jsonl"), key=lambda f: (f.name.startswith(("more-", "wording-")), f.name))
    said = [m for f in files for m in desk.add("raw_answers.jsonl", f.read_bytes())]
    pdfs = sorted((HERE / "circulars").glob("*.PDF")) + sorted((HERE / "circulars").glob("*.pdf"))
    for f in dict.fromkeys(pdfs): desk.add(f.name, f.read_bytes())
    return said + ([f"Opened the PDFs of {len(set(pdfs))} circulars, so their pages can be seen."] if pdfs else [])

def start(folder="undoc-session", port=7860, copy=True):
    """Starts the page in the background and returns the desk."""
    desk = Desk(folder, copy); desk.page = make_app(desk); run(desk.page, port); return desk

if __name__ == "__main__":
    desk = start(HERE / "undoc-session", copy="--no-wording" not in sys.argv); print("Undoc is running. Open http://127.0.0.1:7860\nClose this window to stop it.", flush=True)
    if "--all" in sys.argv: print(*load_saved(desk), sep="\n", flush=True)
    for path in [a for a in sys.argv[1:] if not a.startswith("--")]:
        file = next((f for f in (Path(path), HERE / path) if f.is_file()), None)          # also when the page is started from another folder
        if not file: print(f"{path} was not found. Run this inside the undoc-patram folder, the one with app.py in it.", flush=True); continue
        print(*desk.add(file.name if path.lower().endswith((".zip", ".pdf")) else "raw_answers.jsonl", file.read_bytes(), True), sep="\n", flush=True)
    if "--open" in sys.argv: webbrowser.open("http://127.0.0.1:7860")
    if "--patram" in sys.argv: load_patram(desk, os.environ["HF_TOKEN"])
    while True: time.sleep(60)
