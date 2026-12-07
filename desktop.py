"""Desktop launcher: runs the same FastAPI app inside a native window.

How it works: start the web server on a free local port in a background
thread, then open a native window (Edge WebView2 on Windows) pointed at it.
Close the window and the server stops. No browser, no terminal needed.

Run from source:   python desktop.py
Build the .exe:    see build_desktop.ps1
"""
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

from app.main import app  # noqa: E402  (must come after load_dotenv)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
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
