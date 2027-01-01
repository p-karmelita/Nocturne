"""Nokturn — lokalny dziennik snów.

Uruchomienie:
    .\\.venv\\Scripts\\python main.py
"""

from __future__ import annotations

import argparse
import socket
import sys
import threading
import webbrowser


def _free_port() -> int:
    for port in range(8741, 8761):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise SystemExit("Nie znalazłem wolnego portu dla Nokturnu.")
