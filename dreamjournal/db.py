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


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalize_symbol(raw: str) -> str:
    cleaned = " ".join(str(raw).strip().split())
    if len(cleaned) < 2:
        raise ValueError("Symbol jest za krótki.")
    if not _SYMBOL_RE.fullmatch(cleaned):
        raise ValueError(f"Symbol „{cleaned[:40]}” może mieć tylko litery, spacje i łączniki.")
    return lexicon.canonical(cleaned)


def derive_title(title: str, body: str) -> str:
    cleaned = title.strip()
    if cleaned:
        return cleaned[:180]
    line = re.sub(r"\s+", " ", body.strip().split("\n", 1)[0])
    if len(line) > 72:
        clipped = line[:72].rsplit(" ", 1)[0]
        line = (clipped or line[:72]).rstrip(".,;:") + "…"
    return line or "Sen bez tytułu"


def excerpt(body: str, limit: int = 220) -> str:
    head, separator, _rest = body.partition("\n\n— z Lucidity —")
    flat = re.sub(r"\s+", " ", head if separator else body).strip()
    if len(flat) <= limit:
        return flat
    clipped = flat[:limit].rsplit(" ", 1)[0]
    return (clipped or flat[:limit]).rstrip() + "…"


@contextmanager
def connect():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 3000")
    connection.execute("PRAGMA journal_mode = WAL")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    with connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS dreams (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                title_fold TEXT NOT NULL,
                body_fold TEXT NOT NULL,
                place TEXT NOT NULL DEFAULT '',
                place_fold TEXT NOT NULL DEFAULT '',
                dream_date TEXT NOT NULL,
                dream_time TEXT NOT NULL DEFAULT '',
                mood TEXT NOT NULL,
                lucid INTEGER NOT NULL DEFAULT 0,
                clarity INTEGER NOT NULL DEFAULT 3,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS symbols (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                name_fold TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                auto_detect INTEGER NOT NULL DEFAULT 1,
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS dream_symbols (
                dream_id INTEGER NOT NULL REFERENCES dreams(id) ON DELETE CASCADE,
                symbol_id INTEGER NOT NULL REFERENCES symbols(id) ON DELETE CASCADE,
                PRIMARY KEY (dream_id, symbol_id)
            );

            CREATE TABLE IF NOT EXISTS dream_techniques (
                dream_id INTEGER NOT NULL REFERENCES dreams(id) ON DELETE CASCADE,
                technique_id TEXT NOT NULL,
                PRIMARY KEY (dream_id, technique_id)
            );

            CREATE INDEX IF NOT EXISTS idx_dreams_date ON dreams(dream_date DESC, id DESC);
            CREATE INDEX IF NOT EXISTS idx_dream_symbols_symbol ON dream_symbols(symbol_id);
            CREATE TABLE IF NOT EXISTS dream_images (
                dream_id INTEGER NOT NULL REFERENCES dreams(id) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                filename TEXT NOT NULL,
                video_filename TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (dream_id, position)
            );

            CREATE INDEX IF NOT EXISTS idx_dream_techniques_tech ON dream_techniques(technique_id);

            CREATE TABLE IF NOT EXISTS dream_emotions (
                dream_id INTEGER NOT NULL REFERENCES dreams(id) ON DELETE CASCADE,
                mood TEXT NOT NULL,
                intensity INTEGER NOT NULL,
                PRIMARY KEY (dream_id, mood)
            );

            CREATE INDEX IF NOT EXISTS idx_dream_emotions_mood ON dream_emotions(mood);
            """
        )
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(dreams)")}
        if "dream_time" not in columns:
            connection.execute("ALTER TABLE dreams ADD COLUMN dream_time TEXT NOT NULL DEFAULT ''")
        image_columns = {row["name"] for row in connection.execute("PRAGMA table_info(dream_images)")}
        if "video_filename" not in image_columns:
            connection.execute(
                "ALTER TABLE dream_images ADD COLUMN video_filename TEXT NOT NULL DEFAULT ''"
            )
        placeholders = ", ".join("?" for _ in MOODS)
        connection.execute(
            f"""
            INSERT INTO dream_emotions (dream_id, mood, intensity)
            SELECT id, mood, ?
            FROM dreams
            WHERE mood IN ({placeholders})
              AND NOT EXISTS (
                  SELECT 1 FROM dream_emotions AS stored WHERE stored.dream_id = dreams.id
              )
            """,
            (LEGACY_INTENSITY, *MOODS),
        )


def _like(token: str) -> str:
    escaped = token.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _symbol_public(row_or_name, note: str = "", auto_detect: bool = True, pinned: bool = False, count: int | None = None) -> dict:
    if isinstance(row_or_name, sqlite3.Row):
        name = row_or_name["name"]
        note = row_or_name["note"]
        auto_detect = bool(row_or_name["auto_detect"])
        pinned = bool(row_or_name["pinned"])
        if "dream_count" in row_or_name.keys():
            count = row_or_name["dream_count"]
    else:
        name = row_or_name
    entry = lexicon.get(name)
    clean_note = (note or "").strip()
    payload = {
        "name": entry.name if entry else name,
        "note": clean_note,
        "meaning": clean_note or (entry.meaning if entry else ""),
        "lexicon_meaning": entry.meaning if entry else "",
        "auto_detect": bool(auto_detect),
        "pinned": bool(pinned),
        "aliases": lexicon.aliases_for(name),
    }
    if count is not None:
        payload["count"] = count
    return payload


def _symbols_for(connection: sqlite3.Connection, dream_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT s.name, s.note, s.auto_detect, s.pinned
        FROM dream_symbols ds
        JOIN symbols s ON s.id = ds.symbol_id
        WHERE ds.dream_id = ?
        ORDER BY s.name COLLATE NOCASE
        """,
        (dream_id,),
    ).fetchall()
    return [_symbol_public(row) for row in rows]


def _technique_ids(connection: sqlite3.Connection, dream_id: int) -> list[str]:
    return [
        row["technique_id"]
        for row in connection.execute(
            "SELECT technique_id FROM dream_techniques WHERE dream_id = ?",
            (dream_id,),
        )
    ]


def _set_techniques(connection: sqlite3.Connection, dream_id: int, technique_ids: list[str]) -> None:
    clean = techniques.normalize(technique_ids)
    connection.execute("DELETE FROM dream_techniques WHERE dream_id = ?", (dream_id,))
    connection.executemany(
        "INSERT INTO dream_techniques (dream_id, technique_id) VALUES (?, ?)",
        [(dream_id, technique_id) for technique_id in clean],
    )


def resolve_emotions(mood: str, emotions: list | None) -> tuple[str, list[tuple[str, int]]]:
    """Zwraca nastrój wiodący i emocje powyżej zera.

    Gdy lista emocji nie przyszła, stary pojedynczy nastrój staje na środku skali.
    Pusta lista znaczy, że żaden suwak nie jest podniesiony.
    """
    if emotions is None:
        if mood not in MOODS:
            raise ValueError("Nieznany nastrój.")
        return mood, [(mood, LEGACY_INTENSITY)]
    levels: dict[str, int] = {}
    for item in emotions:
        if isinstance(item, dict):
            name = str(item.get("mood", "")).strip()
            raw_level = item.get("intensity", 0)
        else:
            name = str(item[0]).strip()
            raw_level = item[1]
        if name not in MOODS:
            raise ValueError("Nieznany nastrój.")
        try:
            level = int(raw_level)
        except (TypeError, ValueError) as exc:
            raise ValueError("Intensywność emocji jest od 0 do 5.") from exc
        if level < 0 or level > INTENSITY_MAX:
            raise ValueError("Intensywność emocji jest od 0 do 5.")
        if level == 0:
            continue
        levels[name] = max(levels.get(name, 0), level)
    stored = [(name, levels[name]) for name in MOODS if name in levels]
    if not stored:
        return "", []
    best = max(level for _, level in stored)
    leading = next(name for name, level in stored if level == best)
    return leading, stored


def _emotions_for(connection: sqlite3.Connection, dream_id: int) -> list[dict]:
    rows = connection.execute(
        """
        SELECT mood, intensity
        FROM dream_emotions
        WHERE dream_id = ? AND intensity > 0
        """,
        (dream_id,),
    ).fetchall()
    order = {name: index for index, name in enumerate(MOODS)}
    items = [
        {"mood": row["mood"], "intensity": int(row["intensity"])}
        for row in rows
        if row["mood"] in order
    ]
    items.sort(key=lambda item: order[item["mood"]])
    return items


def _set_emotions(connection: sqlite3.Connection, dream_id: int, emotions: list[tuple[str, int]]) -> None:
    connection.execute("DELETE FROM dream_emotions WHERE dream_id = ?", (dream_id,))
    connection.executemany(
        "INSERT INTO dream_emotions (dream_id, mood, intensity) VALUES (?, ?, ?)",
        [(dream_id, name, level) for name, level in emotions if level > 0],
    )


_IMAGE_NAME = re.compile(r"^[a-f0-9]{20}\.(?:png|jpe?g|webp|gif)$")
_VIDEO_NAME = re.compile(r"^[a-f0-9]{20}\.mp4$")
_IMAGE_MIME = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
}


def store_image(data_url: str) -> str:
    header, separator, payload = data_url.partition(",")
    if separator != "," or not header.startswith("data:image/") or ";base64" not in header:
        raise ValueError("Obraz snu ma nieobsługiwany format.")
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", payload), validate=True)
    except Exception as exc:
        raise ValueError("Obraz snu jest uszkodzony.") from exc
    if not raw or len(raw) > 8_000_000:
        raise ValueError("Obraz snu jest zbyt duży.")
    kind = header.split(";", 1)[0].removeprefix("data:image/").lower()
    ext = {"jpeg": "jpg", "jpg": "jpg", "png": "png", "webp": "webp", "gif": "gif"}.get(kind)
    if ext is None:
        raise ValueError("Obraz snu ma nieobsługiwany format.")
    name = f"{hashlib.sha256(raw).hexdigest()[:20]}.{ext}"
    if not _IMAGE_NAME.fullmatch(name):
        raise ValueError("Obraz snu ma nieobsługiwany format.")
    folder = media_dir()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    if not path.exists():
        path.write_bytes(raw)
    return name


def attach_image(dream_id: int, data_url: str) -> dict:
    with connect() as connection:
        row = connection.execute("SELECT id FROM dreams WHERE id = ?", (dream_id,)).fetchone()
        if row is None:
            raise LookupError(dream_id)
        count = connection.execute(
            "SELECT COUNT(*) AS total FROM dream_images WHERE dream_id = ?",
            (dream_id,),
        ).fetchone()["total"]
        if count >= 12:
            raise ValueError("Przy tym śnie jest już dwanaście obrazów.")
        position = connection.execute(
            "SELECT COALESCE(MAX(position), -1) + 1 AS next_position FROM dream_images WHERE dream_id = ?",
            (dream_id,),
        ).fetchone()["next_position"]
        connection.execute(
            "INSERT INTO dream_images (dream_id, position, filename) VALUES (?, ?, ?)",
            (dream_id, position, store_image(data_url)),
        )
    return get_dream(dream_id)


def _image_extension(raw: bytes) -> str | None:
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return None


def attach_uploaded_image(dream_id: int, data_url: str) -> dict:
    """Zapisuje plik z komputera. Rozszerzenie bierze z bajtów, nie z nazwy pliku."""
    header, separator, payload = data_url.partition(",")
    if separator != "," or not header.startswith("data:") or ";base64" not in header:
        raise ValueError("Obraz snu ma nieobsługiwany format.")
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", payload), validate=True)
    except Exception as exc:
        raise ValueError("Obraz snu jest uszkodzony.") from exc
    if not raw:
        raise ValueError("Obraz snu jest uszkodzony.")
    if len(raw) > 8_000_000:
        raise ValueError("Obraz snu jest zbyt duży.")
    ext = _image_extension(raw)
    if ext is None:
        raise ValueError("Wgraj plik PNG, JPEG, WEBP albo GIF.")
    mime = "jpeg" if ext == "jpg" else ext
    encoded = base64.b64encode(raw).decode("ascii")
    return attach_image(dream_id, f"data:image/{mime};base64,{encoded}")


def image_mime(path: Path) -> str:
    return _IMAGE_MIME.get(path.suffix.lower().lstrip("."), "image/jpeg")


def image_file(filename: str) -> Path | None:
    if not _IMAGE_NAME.fullmatch(filename):
        return None
    path = media_dir() / filename
    if not path.is_file():
        return None
    return path


def media_file(filename: str) -> Path | None:
    if not (_IMAGE_NAME.fullmatch(filename) or _VIDEO_NAME.fullmatch(filename)):
        return None
    path = media_dir() / filename
    if not path.is_file():
        return None
    return path


def store_video(raw: bytes) -> str:
    if not raw or len(raw) > 40_000_000 or b"ftyp" not in raw[:32]:
        raise ValueError("Film snu ma nieobsługiwany format.")
    name = f"{hashlib.sha256(raw).hexdigest()[:20]}.mp4"
    if not _VIDEO_NAME.fullmatch(name):
        raise ValueError("Film snu ma nieobsługiwany format.")
    folder = media_dir()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    if not path.exists():
        path.write_bytes(raw)
    return name


def attach_video(dream_id: int, image_filename: str, raw: bytes) -> dict:
    previous = ""
    with connect() as connection:
        row = connection.execute(
            "SELECT video_filename FROM dream_images WHERE dream_id = ? AND filename = ?",
            (dream_id, image_filename),
        ).fetchone()
        if row is None:
            raise LookupError(image_filename)
        previous = row["video_filename"] or ""
        name = store_video(raw)
        connection.execute(
            "UPDATE dream_images SET video_filename = ? WHERE dream_id = ? AND filename = ?",
            (name, dream_id, image_filename),
        )
    if previous and previous != name:
        _forget_unreferenced_videos([previous])
    return get_dream(dream_id)


def _images_for(connection: sqlite3.Connection, dream_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT filename, video_filename FROM dream_images WHERE dream_id = ? ORDER BY position, filename",
        (dream_id,),
    ).fetchall()
    images = []
    for row in rows:
        item = {"filename": row["filename"], "url": f"/api/media/{row['filename']}"}
        video_name = row["video_filename"] or ""
        if video_name:
            item["video_url"] = f"/api/media/{video_name}"
        images.append(item)
    return images


def _keep_images(connection: sqlite3.Connection, dream_id: int, filenames: list[str]) -> list[str]:
    rows = connection.execute(
        "SELECT filename, video_filename FROM dream_images WHERE dream_id = ? ORDER BY position, filename",
        (dream_id,),
    ).fetchall()
    owned = {row["filename"]: row["video_filename"] or "" for row in rows}
    kept: list[str] = []
    seen: set[str] = set()
    for name in filenames:
        if not _IMAGE_NAME.fullmatch(name) or name not in owned:
            raise ValueError("Nie ma takiego obrazu przy tym śnie.")
        if name in seen:
            continue
        seen.add(name)
        kept.append(name)
    removed = set(owned) - seen
    connection.execute("DELETE FROM dream_images WHERE dream_id = ?", (dream_id,))
    connection.executemany(
        "INSERT INTO dream_images (dream_id, position, filename, video_filename) VALUES (?, ?, ?, ?)",
        [(dream_id, position, name, owned[name]) for position, name in enumerate(kept)],
    )
    orphans: list[str] = []
    for name in removed:
        still = connection.execute(
            "SELECT 1 FROM dream_images WHERE filename = ? LIMIT 1",
            (name,),
        ).fetchone()
        if still is None:
            orphans.append(name)
        video_name = owned[name]
        if video_name and _video_unreferenced(connection, video_name):
            orphans.append(video_name)
    return orphans


def _video_unreferenced(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM dream_images WHERE video_filename = ? LIMIT 1",
        (name,),
    ).fetchone()
    return row is None


def _forget_unreferenced_videos(names: list[str]) -> None:
    if not names:
        return
    with connect() as connection:
        orphans = [name for name in names if name and _video_unreferenced(connection, name)]
    _forget_image_files(orphans)


def _forget_image_files(names: list[str]) -> None:
    folder = media_dir()
    for name in names:
        if not (_IMAGE_NAME.fullmatch(name) or _VIDEO_NAME.fullmatch(name)):
            continue
        path = folder / name
        try:
            path.unlink(missing_ok=True)
        except OSError:
            continue


def _set_images(connection: sqlite3.Connection, dream_id: int, data_urls: list[str]) -> None:
    for position, data_url in enumerate(data_urls):
        connection.execute(
            "INSERT INTO dream_images (dream_id, position, filename) VALUES (?, ?, ?)",
            (dream_id, position, store_image(data_url)),
        )


def _image_data_urls(connection: sqlite3.Connection, dream_id: int) -> list[str]:
    urls = []
    for row in connection.execute(
        "SELECT filename FROM dream_images WHERE dream_id = ? ORDER BY position, filename",
        (dream_id,),
    ):
        path = image_file(row["filename"])
        if path is None:
            continue
        mime = _IMAGE_MIME[path.suffix.lower().lstrip(".")]
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        urls.append(f"data:{mime};base64,{encoded}")
    return urls


def _dream_dict(
    row: sqlite3.Row,
    symbols: list[dict],
    technique_rows: list[dict],
    images: list[dict],
    emotions: list[dict],
    *,
    full: bool,
) -> dict:
    payload = {
        "id": row["id"],
        "title": row["title"],
        "excerpt": excerpt(row["body"]),
        "dream_date": row["dream_date"],
        "dream_time": row["dream_time"] or "",
        "mood": row["mood"],
        "emotions": emotions,
        "lucid": bool(row["lucid"]),
        "clarity": row["clarity"],
        "place": row["place"],
        "symbols": symbols,
        "techniques": technique_rows,
        "images": images,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
    if full:
        payload["body"] = row["body"]
    return payload


def _upsert_symbol(connection: sqlite3.Connection, name: str, *, pinned: bool = False) -> int:
    canonical = lexicon.canonical(name)
    row = connection.execute(
        "SELECT id FROM symbols WHERE name = ? COLLATE NOCASE",
        (canonical,),
    ).fetchone()
    if row:
        if pinned:
            connection.execute("UPDATE symbols SET pinned = 1 WHERE id = ?", (row["id"],))
        return row["id"]
    cursor = connection.execute(
        """
        INSERT INTO symbols (name, name_fold, pinned, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (canonical, lexicon.fold(canonical), 1 if pinned else 0, now_iso()),
    )
    return int(cursor.lastrowid)


def _prune_symbol(connection: sqlite3.Connection, symbol_id: int) -> None:
    row = connection.execute(
        """
        SELECT note, auto_detect, pinned,
               (SELECT COUNT(*) FROM dream_symbols WHERE symbol_id = symbols.id) AS n
        FROM symbols
        WHERE id = ?
        """,
        (symbol_id,),
    ).fetchone()
    if row and row["n"] == 0 and not row["note"].strip() and row["auto_detect"] and not row["pinned"]:
        connection.execute("DELETE FROM symbols WHERE id = ?", (symbol_id,))


def _set_links(connection: sqlite3.Connection, dream_id: int, names: list[str]) -> None:
    previous = [
        row[0]
        for row in connection.execute(
            "SELECT symbol_id FROM dream_symbols WHERE dream_id = ?",
            (dream_id,),
        )
    ]
    connection.execute("DELETE FROM dream_symbols WHERE dream_id = ?", (dream_id,))
    current: list[int] = []
    for name in names:
        current.append(_upsert_symbol(connection, name))
    for symbol_id in current:
        connection.execute(
            "INSERT OR IGNORE INTO dream_symbols (dream_id, symbol_id) VALUES (?, ?)",
            (dream_id, symbol_id),
        )
    for symbol_id in set(previous) - set(current):
        _prune_symbol(connection, symbol_id)


def _resolved_symbols(connection: sqlite3.Connection, body: str, title: str, place: str, symbols: list[str] | None) -> list[str]:
    if symbols is not None:
        return symbols
    rows = connection.execute("SELECT name, auto_detect FROM symbols").fetchall()
    skip = {row["name"] for row in rows if not row["auto_detect"]}
    extra = {
        row["name"]: (row["name"],)
        for row in rows
        if row["auto_detect"] and lexicon.get(row["name"]) is None
    }
    return lexicon.match_terms(f"{title}\n{place}\n{body}", extra=extra, skip=skip)


def create_dream(
    *,
    title: str,
    body: str,
    dream_date: str,
    dream_time: str = "",
    mood: str,
    lucid: bool,
    clarity: int,
    place: str,
    symbols: list[str] | None,
    techniques: list[str] | None = None,
    emotions: list | None = None,
) -> dict:
    mood, emotions = resolve_emotions(mood, emotions)
    final_title = derive_title(title, body)
    stamp = now_iso()
    with connect() as connection:
        names = _resolved_symbols(connection, body, final_title, place, symbols)
        cursor = connection.execute(
            """
            INSERT INTO dreams (
                title, body, title_fold, body_fold, place, place_fold,
                dream_date, dream_time, mood, lucid, clarity, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                final_title,
                body,
                lexicon.fold(final_title),
                lexicon.fold(body),
                place,
                lexicon.fold(place),
                dream_date,
                dream_time,
                mood,
                1 if lucid else 0,
                clarity,
                stamp,
                stamp,
            ),
        )
        dream_id = int(cursor.lastrowid)
        _set_links(connection, dream_id, names)
        _set_techniques(connection, dream_id, techniques or [])
        _set_emotions(connection, dream_id, emotions)
    dream = get_dream(dream_id)
    if dream is None:
        raise RuntimeError("Nie udało się odczytać zapisanego snu.")
    return dream


def update_dream(
    dream_id: int,
    *,
    title: str,
    body: str,
    dream_date: str,
    dream_time: str = "",
    mood: str,
    lucid: bool,
    clarity: int,
    place: str,
    symbols: list[str] | None,
    techniques: list[str] | None = None,
    emotions: list | None = None,
    image_names: list[str] | None = None,
) -> dict | None:
    mood, emotions = resolve_emotions(mood, emotions)
    final_title = derive_title(title, body)
    with connect() as connection:
        row = connection.execute("SELECT id, created_at FROM dreams WHERE id = ?", (dream_id,)).fetchone()
        if row is None:
            return None
        names = _resolved_symbols(connection, body, final_title, place, symbols)
        connection.execute(
            """
            UPDATE dreams
            SET title = ?, body = ?, title_fold = ?, body_fold = ?, place = ?, place_fold = ?,
                dream_date = ?, dream_time = ?, mood = ?, lucid = ?, clarity = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                final_title,
                body,
                lexicon.fold(final_title),
                lexicon.fold(body),
                place,
                lexicon.fold(place),
                dream_date,
                dream_time,
                mood,
                1 if lucid else 0,
                clarity,
                now_iso(),
                dream_id,
            ),
        )
        _set_links(connection, dream_id, names)
        _set_techniques(connection, dream_id, techniques or [])
        _set_emotions(connection, dream_id, emotions)
        orphans: list[str] = []
        if image_names is not None:
            orphans = _keep_images(connection, dream_id, image_names)
    _forget_image_files(orphans)
    return get_dream(dream_id)


def delete_dream(dream_id: int) -> bool:
    with connect() as connection:
        row = connection.execute("SELECT id FROM dreams WHERE id = ?", (dream_id,)).fetchone()
        if row is None:
            return False
        linked = [
            item[0]
            for item in connection.execute(
                "SELECT symbol_id FROM dream_symbols WHERE dream_id = ?",
                (dream_id,),
            )
        ]
        connection.execute("DELETE FROM dreams WHERE id = ?", (dream_id,))
        for symbol_id in linked:
            _prune_symbol(connection, symbol_id)
    return True


def list_sigil_dreams() -> list[dict]:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT id, title, dream_date, body
            FROM dreams
            ORDER BY dream_date DESC,
                     CASE WHEN dream_time = '' THEN 1 ELSE 0 END,
                     dream_time DESC,
                     id DESC
            """
        ).fetchall()
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "dream_date": row["dream_date"],
            "body": row["body"],
        }
        for row in rows
    ]


def get_dream(dream_id: int) -> dict | None:
    with connect() as connection:
        row = connection.execute("SELECT * FROM dreams WHERE id = ?", (dream_id,)).fetchone()
        if row is None:
            return None
        return _dream_dict(
            row,
            _symbols_for(connection, dream_id),
            techniques.public_many(_technique_ids(connection, dream_id)),
            _images_for(connection, dream_id),
            _emotions_for(connection, dream_id),
            full=True,
        )


def list_dreams(
    *,
    q: str = "",
    symbol_names: list[str] | None = None,
    mood: str = "",
    lucid_only: bool = False,
    date_from: str = "",
    date_to: str = "",
    technique_ids: list[str] | None = None,
) -> list[dict]:
    where: list[str] = []
    params: list[object] = []
    if mood in MOODS:
        where.append(
            """
            EXISTS (
                SELECT 1 FROM dream_emotions AS emotion
                WHERE emotion.dream_id = d.id AND emotion.mood = ? AND emotion.intensity > 0
            )
            """
        )
        params.append(mood)
    if lucid_only:
        where.append("d.lucid = 1")
    for technique_id in technique_ids or []:
        try:
            canonical = techniques.normalize([technique_id])
        except ValueError:
            where.append("0")
            continue
        if not canonical:
            continue
        where.append(
            """
            EXISTS (
                SELECT 1 FROM dream_techniques dt
                WHERE dt.dream_id = d.id AND dt.technique_id = ?
            )
            """
        )
        params.append(canonical[0])
    if _is_date(date_from):
        where.append("d.dream_date >= ?")
        params.append(date_from)
    if _is_date(date_to):
        where.append("d.dream_date <= ?")
        params.append(date_to)
    for name in symbol_names or []:
        try:
            canonical = normalize_symbol(name)
        except ValueError:
            continue
        where.append(
            """
            EXISTS (
                SELECT 1 FROM dream_symbols ds
                JOIN symbols s ON s.id = ds.symbol_id
                WHERE ds.dream_id = d.id AND s.name_fold = ?
            )
            """
        )
        params.append(lexicon.fold(canonical))
    tokens = [lexicon.fold(token) for token in re.findall(r"\w+", q, flags=re.UNICODE)]
    tokens = [token for token in tokens if len(token) > 1][:8]
    for token in tokens:
        pattern = _like(token)
        where.append(
            """
            (
                d.title_fold LIKE ? ESCAPE '\\'
                OR d.body_fold LIKE ? ESCAPE '\\'
                OR d.place_fold LIKE ? ESCAPE '\\'
                OR EXISTS (
                    SELECT 1 FROM dream_symbols ds
                    JOIN symbols s ON s.id = ds.symbol_id
                    WHERE ds.dream_id = d.id AND s.name_fold LIKE ? ESCAPE '\\'
                )
            )
            """
        )
        params.extend((pattern, pattern, pattern, pattern))
    sql = """
        SELECT d.*
        FROM dreams d
        {where}
        ORDER BY d.dream_date DESC, CASE WHEN d.dream_time = '' THEN 1 ELSE 0 END, d.dream_time DESC, d.id DESC
    """.format(where=("WHERE " + " AND ".join(where)) if where else "")
    with connect() as connection:
        rows = connection.execute(sql, params).fetchall()
        return [
            _dream_dict(
                row,
                _symbols_for(connection, row["id"]),
                techniques.public_many(_technique_ids(connection, row["id"])),
                [],
                _emotions_for(connection, row["id"]),
                full=False,
            )
            for row in rows
        ]


def _is_date(value: str) -> bool:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def list_symbols() -> list[dict]:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT * FROM (
                SELECT name, note, auto_detect, pinned,
                       (SELECT COUNT(*) FROM dream_symbols ds WHERE ds.symbol_id = symbols.id) AS dream_count
                FROM symbols
            )
            WHERE dream_count > 0 OR pinned = 1 OR trim(note) != ''
            ORDER BY dream_count DESC, name COLLATE NOCASE
            """
        ).fetchall()
    return [_symbol_public(row) for row in rows]


def update_symbol(name: str, note: str, auto_detect: bool) -> dict:
    canonical = normalize_symbol(name)
    with connect() as connection:
        symbol_id = _upsert_symbol(connection, canonical, pinned=True)
        connection.execute(
            "UPDATE symbols SET note = ?, auto_detect = ?, pinned = 1 WHERE id = ?",
            (note.strip(), 1 if auto_detect else 0, symbol_id),
        )
        row = connection.execute(
            """
            SELECT name, note, auto_detect, pinned,
                   (SELECT COUNT(*) FROM dream_symbols ds WHERE ds.symbol_id = symbols.id) AS dream_count
            FROM symbols WHERE id = ?
            """,
            (symbol_id,),
        ).fetchone()
    return _symbol_public(row)


def delete_symbol(name: str) -> bool:
    return delete_symbols([name]) == 1


def delete_symbols(names: list[str]) -> int:
    deleted = 0
    seen: set[str] = set()
    with connect() as connection:
        for raw in names:
            try:
                canonical = normalize_symbol(raw)
            except ValueError:
                continue
            key = lexicon.fold(canonical)
            if key in seen:
                continue
            seen.add(key)
            row = connection.execute(
                "SELECT id FROM symbols WHERE name = ? COLLATE NOCASE",
                (canonical,),
            ).fetchone()
            if row is None:
                continue
            connection.execute("DELETE FROM symbols WHERE id = ?", (row["id"],))
            deleted += 1
    return deleted


def detect(text: str) -> list[dict]:
    with connect() as connection:
        rows = connection.execute("SELECT name, note, auto_detect, pinned FROM symbols").fetchall()
    skip = {row["name"] for row in rows if not row["auto_detect"]}
    extra = {
        row["name"]: (row["name"],)
        for row in rows
        if row["auto_detect"] and lexicon.get(row["name"]) is None
    }
    notes = {lexicon.fold(row["name"]): row for row in rows}
    found = []
    for name in lexicon.match_terms(text, extra=extra, skip=skip):
        row = notes.get(lexicon.fold(name))
        if row is not None:
            found.append(_symbol_public(row))
        else:
            found.append(_symbol_public(name))
    return found


def suggest(query: str, limit: int = 8) -> list[dict]:
    folded = lexicon.fold(query.strip())
    if not folded:
        return []
    scored: list[tuple[int, str, str]] = []
    seen: set[str] = set()
    for entry in lexicon.ENTRIES:
        haystack = (entry.name, *entry.aliases, entry.meaning)
        if not any(folded in lexicon.fold(item) for item in haystack):
            continue
        if lexicon.fold(entry.name).startswith(folded):
            rank = 0
        elif any(lexicon.fold(alias).startswith(folded) for alias in entry.aliases):
            rank = 1
        else:
            rank = 2
        scored.append((rank, entry.name, entry.meaning))
        seen.add(lexicon.fold(entry.name))
    with connect() as connection:
        rows = connection.execute("SELECT name, note FROM symbols").fetchall()
    for row in rows:
        if lexicon.fold(row["name"]) in seen:
            continue
        if folded in lexicon.fold(row["name"]) or folded in lexicon.fold(row["note"]):
            rank = 0 if lexicon.fold(row["name"]).startswith(folded) else 2
            scored.append((rank, row["name"], row["note"]))
    scored.sort(key=lambda item: (item[0], lexicon.fold(item[1])))
    return [{"name": name, "meaning": meaning} for _, name, meaning in scored[:limit]]


def stats() -> dict:
    today = date.today()
    with connect() as connection:
        total = connection.execute("SELECT COUNT(*) FROM dreams").fetchone()[0]
        this_month = connection.execute(
            "SELECT COUNT(*) FROM dreams WHERE dream_date LIKE ?",
            (today.strftime("%Y-%m") + "%",),
        ).fetchone()[0]
        lucid = connection.execute("SELECT COUNT(*) FROM dreams WHERE lucid = 1").fetchone()[0]
        average = connection.execute("SELECT AVG(clarity) FROM dreams").fetchone()[0]
        mood_counts = {mood: 0 for mood in MOODS}
        for row in connection.execute(
            """
            SELECT mood, COUNT(*) AS n
            FROM dream_emotions
            WHERE intensity > 0
            GROUP BY mood
            """
        ):
            if row["mood"] in mood_counts:
                mood_counts[row["mood"]] = row["n"]
        technique_counts = {
            row["technique_id"]: row["n"]
            for row in connection.execute(
                "SELECT technique_id, COUNT(*) AS n FROM dream_techniques GROUP BY technique_id"
            )
        }
        top_rows = connection.execute(
            """
            SELECT s.name, s.note, s.auto_detect, s.pinned, COUNT(*) AS dream_count
            FROM dream_symbols ds
            JOIN symbols s ON s.id = ds.symbol_id
            GROUP BY s.id
            ORDER BY dream_count DESC, s.name COLLATE NOCASE
            LIMIT 8
            """
        ).fetchall()
        per_day = {
            row[0]: row[1]
            for row in connection.execute("SELECT dream_date, COUNT(*) FROM dreams GROUP BY dream_date")
        }
        last = connection.execute(
            "SELECT dream_date FROM dreams ORDER BY dream_date DESC LIMIT 1"
        ).fetchone()
    start = today - timedelta(days=today.weekday() + 16 * 7)
    nights = []
    cursor = start
    while cursor <= today:
        iso = cursor.isoformat()
        nights.append({"date": iso, "count": per_day.get(iso, 0)})
        cursor += timedelta(days=1)
    return {
        "total": total,
        "this_month": this_month,
        "lucid": lucid,
        "streak": _streak(set(per_day), today),
        "avg_clarity": round(average, 1) if average is not None else None,
        "last_dream_date": last["dream_date"] if last else None,
        "moods": [{"mood": mood, "count": mood_counts[mood]} for mood in MOODS],
        "top_symbols": [_symbol_public(row) for row in top_rows],
        "techniques": [
            {
                "id": item.id,
                "code": item.code,
                "name": item.name,
                "count": technique_counts[item.id],
            }
            for item in sorted(
                (item for item in techniques.CATALOG if technique_counts.get(item.id)),
                key=lambda item: (-technique_counts[item.id], item.code),
            )
        ],
        "nights": nights,
    }


def _streak(days: set[str], today: date) -> int:
    if not days:
        return 0
    cursor = today if today.isoformat() in days else today - timedelta(days=1)
    if cursor.isoformat() not in days:
        return 0
    count = 0
    while cursor.isoformat() in days:
        count += 1
        cursor -= timedelta(days=1)
    return count


def export_data() -> dict:
    with connect() as connection:
        dreams = []
        for row in connection.execute("SELECT * FROM dreams ORDER BY dream_date, id"):
            dreams.append(
                {
                    "title": row["title"],
                    "body": row["body"],
                    "dream_date": row["dream_date"],
                    "dream_time": row["dream_time"] or "",
                    "mood": row["mood"],
                    "emotions": _emotions_for(connection, row["id"]),
                    "lucid": bool(row["lucid"]),
                    "clarity": row["clarity"],
                    "place": row["place"],
                    "symbols": [item["name"] for item in _symbols_for(connection, row["id"])],
                    "techniques": [
                        item["id"]
                        for item in techniques.public_many(_technique_ids(connection, row["id"]))
                    ],
                    "images": _image_data_urls(connection, row["id"]),
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                }
            )
        notes = [
            {
                "name": row["name"],
                "note": row["note"],
                "auto_detect": bool(row["auto_detect"]),
            }
            for row in connection.execute(
                """
                SELECT * FROM (
                    SELECT name, note, auto_detect, pinned,
                           (SELECT COUNT(*) FROM dream_symbols ds WHERE ds.symbol_id = symbols.id) AS dream_count
                    FROM symbols
                )
                WHERE pinned = 1 OR trim(note) != '' OR auto_detect = 0
                ORDER BY name COLLATE NOCASE
                """
            )
        ]
    return {
        "app": "nokturn",
        "version": 1,
        "exported_at": now_iso(),
        "dreams": dreams,
        "symbol_notes": notes,
    }


def import_data(dreams: list[dict], symbol_notes: list[dict]) -> dict:
    imported = 0
    skipped = 0
    with connect() as connection:
        existing = {
            (row["dream_date"], row["title"], row["body"])
            for row in connection.execute("SELECT dream_date, title, body FROM dreams")
        }
        for dream in dreams:
            final_title = derive_title(dream.get("title", ""), dream["body"])
            signature = (dream["dream_date"], final_title, dream["body"])
            if signature in existing:
                skipped += 1
                continue
            stamp = now_iso()
            leading, stored = resolve_emotions(dream.get("mood") or "", dream.get("emotions", None))
            cursor = connection.execute(
                """
                INSERT INTO dreams (
                    title, body, title_fold, body_fold, place, place_fold,
                    dream_date, dream_time, mood, lucid, clarity, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    final_title,
                    dream["body"],
                    lexicon.fold(final_title),
                    lexicon.fold(dream["body"]),
                    dream.get("place", ""),
                    lexicon.fold(dream.get("place", "")),
                    dream["dream_date"],
                    dream.get("dream_time") or "",
                    leading,
                    1 if dream.get("lucid") else 0,
                    dream.get("clarity", 3),
                    stamp,
                    stamp,
                ),
            )
            names = dream.get("symbols")
            if names is None:
                names = _resolved_symbols(connection, dream["body"], final_title, dream.get("place", ""), None)
            else:
                names = [normalize_symbol(name) for name in names]
            dream_id = int(cursor.lastrowid)
            _set_links(connection, dream_id, names)
            _set_techniques(connection, dream_id, dream.get("techniques") or [])
            _set_emotions(connection, dream_id, stored)
            _set_images(connection, dream_id, dream.get("images") or [])
            existing.add((dream["dream_date"], final_title, dream["body"]))
            imported += 1
        for item in symbol_notes:
            canonical = normalize_symbol(item["name"])
            symbol_id = _upsert_symbol(connection, canonical, pinned=True)
            connection.execute(
                "UPDATE symbols SET note = ?, auto_detect = ?, pinned = 1 WHERE id = ?",
                (item.get("note", "").strip(), 1 if item.get("auto_detect", True) else 0, symbol_id),
            )
    return {"imported": imported, "skipped": skipped}
