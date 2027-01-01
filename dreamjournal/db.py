"""Lokalna baza SQLite. Każde żądanie otwiera krótkie połączenie."""

from __future__ import annotations

import base64
import hashlib
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from Nocturne.dreamjournal import techniques
from Nocturne.dreamjournal import lexicon

ROOT = Path(__file__).resolve().parents[1]
MOODS = (
    "spokojny",
    "relaks",
    "przyjemność",
    "radosny",
    "nostalgiczny",
    "ekstatyczny",
    "dziwny",
    "niepokojący",
    "lękowy",
    "smutny",
)
INTENSITY_MAX = 5
LEGACY_INTENSITY = 3
_SYMBOL_RE = re.compile(r"[^\W\d_](?:[^\W\d_]|[ '\-]){1,48}\Z", re.UNICODE)


def database_path() -> Path:
    raw = os.environ.get("DREAMJOURNAL_DB")
    if raw:
        return Path(raw)
    return ROOT / "data" / "dreams.db"

def media_dir() -> Path:
    return database_path().parent / "media"
