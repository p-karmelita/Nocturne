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


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Nokturn — dziennik snów")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    try:
        import uvicorn
        from dreamjournal.server import app
    except ImportError:
        raise SystemExit(
            "Zainstaluj zależności:\n"
            "  .\\.venv\\Scripts\\python -m pip install -r requirements.txt"
        ) from None

    port = args.port or _free_port()
    url = f"http://{args.host}:{port}"
    if not args.no_browser and args.host in {"127.0.0.1", "localhost"}:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    from dreamjournal import db as journal_db

    print(f"Nokturn działa na {url}")
    print(f"Dziennik zostaje na tym komputerze, w pliku {journal_db.database_path()}")
    print("Zatrzymaj serwer skrótem Ctrl+C.")
    uvicorn.run(app, host=args.host, port=port, log_level="info")


if __name__ == "__main__":
    main(sys.argv[1:])
