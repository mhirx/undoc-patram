"""A temporary public https address for the page running on this machine. Anyone who has the address can open the page."""
import re, subprocess, sys, threading, time
from pathlib import Path
import requests

TOOL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"

def works(url, wait=90):
    """Wait until the address answers, so nobody opens it too early."""
    end = time.time() + wait
    while time.time() < end:
        try:
            if requests.get(url + "state", timeout=10).status_code == 200: return True
        except requests.RequestException: pass
        time.sleep(3)
    return False

def cloudflare(port, folder="/tmp"):
    """Cloudflare's free quick tunnel. No account needed."""
    tool = Path(folder) / "cloudflared"
    if not tool.exists():
        r = requests.get(TOOL, timeout=180); r.raise_for_status(); tool.write_bytes(r.content); tool.chmod(0o755)
    p = subprocess.Popen([str(tool), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    found, log = [], []
    def listen():
        for line in p.stdout:
            log.append(line.strip()); m = re.search(r"https://[a-z0-9]+-[a-z0-9-]+\.trycloudflare\.com", line)
            if m and not found: found.append(m.group(0) + "/")
    threading.Thread(target=listen, daemon=True).start(); end = time.time() + 45
    while not found and time.time() < end and p.poll() is None: time.sleep(0.5)
    if found and works(found[0]): return found[0]
    p.kill(); raise RuntimeError("Cloudflare gave no working address. " + " ".join(log[-2:])[:300])

def gradio_share(page):
    """Second way: a small Gradio app with a share link that also serves this page."""
    try: import gradio as gr
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gradio==5.49.1", "huggingface_hub>=0.34,<1.0"], check=True); import gradio as gr
    from starlette.routing import Mount
    with gr.Blocks(title="Undoc") as demo: gr.HTML('<a href="undoc/">Open Undoc</a>')
    app, local, share = demo.launch(share=True, prevent_thread_lock=True, quiet=True, show_error=True)
    app.router.routes.insert(0, Mount("/undoc", app=page)); url = (share or "").rstrip("/") + "/undoc/"
    if share and works(url): return url
    raise RuntimeError("Gradio gave no working address either.")

def public_link(port, page):
    for name, way in (("Cloudflare", lambda: cloudflare(port)), ("Gradio", lambda: gradio_share(page))):
        try: return way()
        except Exception as e: print(f"{name} did not work: {str(e)[:300]}")
    raise RuntimeError("No public link could be made. Check that Internet is on in the right-hand panel, then run this cell again.")
