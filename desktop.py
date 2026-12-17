"""Desktop launcher: runs the same FastAPI app inside a native window.

How it works: start the web server on a free local port in a background
thread, then open a native window (Edge WebView2 on Windows) pointed at it.
Close the window and the server stops. No browser, no terminal needed.

Run from source:   python desktop.py
Build the .exe:    see build_desktop.ps1
"""
import os
import secrets
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

import uvicorn
import webview
from dotenv import load_dotenv

# Look for .env next to the .exe (when packaged) or next to this file (from source).
base_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
load_dotenv(base_dir / ".env")

# Keep the research pairing token between launches, so the extension link stays valid.
# In AppData, not next to the exe: rebuilding the exe wipes its folder and would change the token.
token_file = Path(os.getenv("LOCALAPPDATA", base_dir)) / "Clausewise" / "research_token.txt"
token_file.parent.mkdir(parents=True, exist_ok=True)
if not os.getenv("RESEARCH_TOKEN"):
    if not token_file.exists():
        token_file.write_text(secrets.token_urlsafe(12))
    os.environ["RESEARCH_TOKEN"] = token_file.read_text().strip()

from app.main import app  # noqa: E402  (must come after load_dotenv)


PREFERRED_PORT = 47615  # fixed, so the extension link stays the same; falls back if taken


def free_port() -> int:
    for port in (PREFERRED_PORT, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
            return s.getsockname()[1]


def main():
    port = free_port()
    # log_config=None: a windowed .exe has no console, so default logging would crash.
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None,
                            http="h11", ws="none", loop="asyncio")
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True).start()

    url = f"http://127.0.0.1:{port}"
    for _ in range(100):  # wait up to ~10 s for the server to answer
        try:
            urllib.request.urlopen(url + "/health", timeout=1)
            break
        except OSError:
            time.sleep(0.1)

    webview.create_window("Clausewise", url, width=1000, height=860, min_size=(700, 600))
    # Packaged .exe: data files are unpacked under sys._MEIPASS. From source: next to this file.
    icon = Path(getattr(sys, "_MEIPASS", base_dir)) / "assets" / "icon.ico"
    webview.start(icon=str(icon))
    server.should_exit = True


if __name__ == "__main__":
    main()
