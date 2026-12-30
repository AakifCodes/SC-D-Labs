"""Production / PyInstaller entry point for Smart University Timetable Generator.

Starts the FastAPI server (serving both REST API and built React frontend),
initializes SQLite in a persistent writable user-data directory, and opens
the default web browser automatically.
"""
from __future__ import annotations

import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

# Ensure app package resolves cleanly in both dev and frozen PyInstaller modes
if not getattr(sys, "frozen", False):
    backend_dir = Path(__file__).resolve().parent
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

from app.core.config import get_settings, get_user_data_dir
from app.main import app


def _find_available_port(preferred: int, host: str = "127.0.0.1") -> int:
    for port in (preferred, *range(preferred + 1, preferred + 20)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex((host, port)) != 0:
                return port
    return preferred


def _open_browser_when_ready(url: str) -> None:
    time.sleep(1.2)
    try:
        webbrowser.open(url)
    except Exception:
        pass


def main() -> None:
    settings = get_settings()
    host = settings.app_host or "127.0.0.1"
    port = _find_available_port(settings.app_port, host)
    url = f"http://{host}:{port}"

    print("=" * 64)
    print(f"  {settings.app_name} v{settings.app_version}")
    print(f"  Web Interface : {url}")
    print(f"  Data Directory: {get_user_data_dir()}")
    print("  Press Ctrl+C in this window to stop the server.")
    print("=" * 64)

    if settings.open_browser:
        threading.Thread(target=_open_browser_when_ready, args=(url,), daemon=True).start()
    try:
        uvicorn.run(app, host=host, port=port, log_level="warning")
    except KeyboardInterrupt:
        print("\nShutting down Smart University Timetable Generator...")
    except Exception as exc:
        print(f"\n[ERROR] Failed to start server: {exc}")
        if getattr(sys, "frozen", False):
            input("Press Enter to exit...")
        raise


if __name__ == "__main__":
    main()
