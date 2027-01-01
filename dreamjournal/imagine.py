"""Grok Imagine: atrament sigila z samych liter albo obraz z opisu snu."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "grok-imagine-image-2.0"
ENDPOINT = "https://api.grok.com/v1/images/generations"
EDIT_ENDPOINT = "https://api.grok.com/v1/images/edits"
VIDEO_MODEL = "grok-imagine-video-1.5"
VIDEO_ENDPOINT = "https://api.grok.com/v1/videos/generations"
VIDEO_DURATION = 15
# Grok Imagine przyjmuje najwyżej pięć zdjęć wzorcowych w jednym żądaniu.
REFERENCE_LIMIT = 5
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class ImagineUnavailable(RuntimeError):
    pass


class ImagineFailed(RuntimeError):
    pass


def load_local_env(path: Path | None = None) -> None:
    """Uzupełnia brakujące zmienne z lokalnego .env. Istniejące środowisko zostaje."""
    env_path = path or _ENV_FILE
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        piece = line.strip()
        if not piece or piece.startswith("#") or "=" not in piece:
            continue
        name, value = piece.split("=", 1)
        name = name.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        if name and not os.environ.get(name, "").strip():
            os.environ[name] = value


def configured() -> bool:
    return bool(os.environ.get("XAI_API_KEY", "").strip())


load_local_env()


def _require_key() -> str:
    key = os.environ.get("XAI_API_KEY", "").strip()
    if not key:
        raise ImagineUnavailable(
            "Brak klucza XAI_API_KEY. Grok Imagine czyta go z pliku .env przy starcie Nokturnu."
        )
    return key


def dream_account(body: str) -> str:
    text = str(body or "")
    marker = "— z Lucidity —"
    if marker in text:
        text = text.split(marker, 1)[0]
    account = " ".join(text.split())
    if len(account) > 4000:
        account = account[:4000].rsplit(" ", 1)[0]
    return account


def mood_phrase(mood: str, emotions: list | None = None) -> str:
    parts: list[str] = []
    for item in emotions or []:
        if isinstance(item, dict):
            name = str(item.get("mood", "")).strip()
            raw_level = item.get("intensity", 0)
        else:
            name = str(item[0]).strip()
            raw_level = item[1]
        try:
            level = int(raw_level)
        except (TypeError, ValueError):
            continue
        if name and level > 0:
            parts.append(f"{name} {level}")
    if parts:
        return ", ".join(parts)
    return (mood or "").strip()


def dreamer_dir() -> Path:
    return _ENV_FILE.parent / "data" / "dreamer"


def dreamer_image_path() -> Path:
    return _ENV_FILE.parent / "data" / "dreamer.png"


def _read_reference(path: Path) -> tuple[bytes, str] | None:
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if not raw or len(raw) > 8_000_000:
        return None
    if raw.startswith(b"\x89PNG"):
        return raw, "image/png"
    if raw[:3] == b"\xff\xd8\xff":
        return raw, "image/jpeg"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return raw, "image/webp"
    return None


def dreamer_references() -> list[tuple[bytes, str]]:
    """Sesja z katalogu data/dreamer, a gdy go nie ma — pojedynczy plik dreamer.png."""
    folder = dreamer_dir()
    paths = sorted(path for path in folder.iterdir() if path.is_file()) if folder.is_dir() else []
    if not paths:
        paths = [dreamer_image_path()]
    found: list[tuple[bytes, str]] = []
    for path in paths:
        item = _read_reference(path)
        if item is None:
            continue
        found.append(item)
        if len(found) == REFERENCE_LIMIT:
            break
    return found


def dream_prompt(title: str, place: str, mood: str, body: str, *, references: int = 0) -> str:
    account = dream_account(body)
    lines = [
        "A single photorealistic photograph of a scene from a remembered dream.",
        "Shoot it as a real camera would: natural light, real materials, photographic depth of field, true skin and surfaces.",
        "The events may be impossible, but the image must look like a photograph, not a painting.",
        "No oil paint, no watercolor, no brushstrokes, no canvas texture, no illustration, no concept art.",
        "No written words, no captions, no watermark, no border.",
        "The account is told by one dreamer. First person means that dreamer: English I, me, my, and Polish ja, mnie, mi, mój, moja, moje, sobie.",
        "Put the camera outside the dreamer so their face is visible in the scene.",
        "Do not shoot from inside their eyes, and do not leave them out of the frame.",
        "A person the account describes as someone else is a different person. Do not give them the dreamer's face, age, or build.",
        "If the account clearly says the dreamer is not in the scene, follow the account and leave the dreamer out.",
    ]
    if references > 1:
        lines.extend([
            "The reference photos are one professional session of the dreamer.",
            "Use every photo for that same person's face, age, hair, build, and for the finish of a real portrait.",
            "Treat the photos only as identity. Build a new scene with a new place, new clothes, a new pose, and a new camera angle.",
            "Do not copy a reference background, framing, or crop.",
        ])
    elif references == 1:
        lines.extend([
            "The reference photo shows the dreamer and no one else.",
            "Keep that person's face, age, hair, and build recognizable.",
            "Treat the photo only as identity. Build a new scene with a new place, new clothes, a new pose, and a new camera angle.",
            "Do not copy the reference background, framing, or crop.",
        ])
    if title.strip():
        lines.append(f"Title: {title.strip()}")
    if place.strip():
        lines.append(f"Place: {place.strip()}")
    if mood.strip():
        lines.append(f"Mood: {mood.strip()}")
    lines.append("Account:")
    lines.append(account)
    return "\n".join(lines)


def render_sigil(letters: str) -> tuple[bytes, str]:
    clean = "".join(char for char in letters.upper() if char.isalpha())
    if not clean:
        raise ImagineFailed("Nie ma liter do narysowania.")
    spaced = " ".join(clean)
    prompt = (
        "One hand-drawn chaos-magick sigil centered on warm off-white paper. "
        "Black ink only, a single abstract monogram. "
        f"Overlap and connect these letters in this exact order, as pen strokes rather than printed type: {spaced}. "
        "The letters should be recognizable as the bones of the glyph but fused into one mark. "
        "No words, no extra symbols, no people, no scenery, no border, no color besides black ink and the paper."
    )
    return _generate(prompt, aspect_ratio="1:1")


def render_dream(title: str, place: str, mood: str, body: str) -> tuple[bytes, str]:
    if not dream_account(body):
        raise ImagineFailed("W tym śnie nie ma jeszcze opisu do zdjęcia.")
    references = dreamer_references()
    prompt = dream_prompt(title, place, mood, body, references=len(references))
    if not references:
        return _generate(prompt, aspect_ratio="3:2")
    return _edit(prompt, references, aspect_ratio="3:2")


def video_prompt(title: str, place: str, mood: str, body: str) -> str:
    account = dream_account(body)
    lines = [
        "Animate this still as a remembered dream continuing.",
        "Keep the same place, figures and light. Motion should be slow and readable.",
        "Keep the dreamer visible as the same person already in the still.",
        "Do not switch to a view through the dreamer's eyes.",
        "Preserve the photographic look of the still. Do not turn it into a painting, illustration, or brushwork.",
        "No written words, no captions, no watermark.",
        "Soundtrack: a quiet ambient bed only, soft and low, like distant room tone or faint weather.",
        "No speech, no narrator, no voiceover, no dialogue, no whispering, no singing.",
        "Do not read the account aloud. Quotation marks in it are not lines to speak.",
    ]
    if title.strip():
        lines.append(f"Title: {title.strip()}")
    if place.strip():
        lines.append(f"Place: {place.strip()}")
    if mood.strip():
        lines.append(f"Mood: {mood.strip()}")
    lines.append("Visual account, never spoken:")
    lines.append(account)
    return "\n".join(lines)


def animate_dream(image: bytes, mime: str, title: str, place: str, mood: str, body: str) -> bytes:
    if not image:
        raise ImagineFailed("Nie ma obrazu do ożywienia.")
    if not dream_account(body):
        raise ImagineFailed("W tym śnie nie ma jeszcze opisu do ożywienia.")
    encoded = base64.b64encode(image).decode("ascii")
    request_id = _start_video(
        video_prompt(title, place, mood, body),
        f"data:{mime};base64,{encoded}",
    )
    return _download_video(_wait_video(request_id))


def _generate(prompt: str, *, aspect_ratio: str) -> tuple[bytes, str]:
    return _image_request(ENDPOINT, {
        "model": MODEL,
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "resolution": "1k",
        "quality": "low",
        "response_format": "b64_json",
        "n": 1,
    })


def _edit(prompt: str, images: list[tuple[bytes, str]], *, aspect_ratio: str) -> tuple[bytes, str]:
    encoded = [
        {"url": f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}", "type": "image_url"}
        for raw, mime in images
    ]
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "resolution": "1k",
        "quality": "medium",
        "response_format": "b64_json",
        "n": 1,
    }
    if len(encoded) == 1:
        payload["image"] = encoded[0]
    else:
        payload["images"] = encoded
    return _image_request(EDIT_ENDPOINT, payload)


def _image_request(url: str, payload: dict) -> tuple[bytes, str]:
    key = _require_key()
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:180]
        raise ImagineFailed(f"Grok Imagine nie narysował obrazu ({exc.code}). {detail}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ImagineFailed("Nie udało się połączyć z Grok Imagine.") from exc
    item = (body.get("data") or [{}])[0]
    encoded = item.get("b64_json")
    if encoded:
        try:
            raw = base64.b64decode(encoded)
        except Exception as exc:
            raise ImagineFailed("Odpowiedź Grok Imagine jest uszkodzona.") from exc
    elif item.get("url"):
        try:
            with urllib.request.urlopen(item["url"], timeout=60) as response:
                raw = response.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            raise ImagineFailed("Nie udało się pobrać obrazu.") from exc
    else:
        raise ImagineFailed("Grok Imagine nie zwrócił obrazu.")
    if not raw or len(raw) > 8_000_000:
        raise ImagineFailed("Obraz ma nieobsługiwany rozmiar.")
    if raw.startswith(b"\x89PNG"):
        return raw, "png"
    return raw, "jpeg"


def _video_json(url: str, payload: dict | None = None, *, timeout: int = 60) -> dict:
    key = _require_key()
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Authorization": f"Bearer {key}"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        url,
        data=data,
        headers=headers,
        method="POST" if payload is not None else "GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:180]
        raise ImagineFailed(f"Grok Imagine nie nakręcił filmu ({exc.code}). {detail}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ImagineFailed("Nie udało się połączyć z Grok Imagine.") from exc
    if not isinstance(body, dict):
        raise ImagineFailed("Odpowiedź Grok Imagine jest uszkodzona.")
    return body


def _start_video(prompt: str, data_url: str) -> str:
    body = _video_json(
        VIDEO_ENDPOINT,
        {
            "model": VIDEO_MODEL,
            "prompt": prompt,
            "image": {"url": data_url},
            "duration": VIDEO_DURATION,
            "resolution": "480p",
        },
        timeout=120,
    )
    request_id = str(body.get("request_id") or "").strip()
    if not request_id:
        raise ImagineFailed("Grok Imagine nie przyjął filmu.")
    return request_id


def _wait_video(request_id: str) -> str:
    deadline = time.monotonic() + 300
    while True:
        body = _video_json(f"https://api.grok.com/v1/videos/{request_id}", timeout=30)
        status = str(body.get("status") or "").lower()
        if status == "done":
            video = body.get("video") if isinstance(body.get("video"), dict) else {}
            link = str(video.get("url") or "").strip()
            if not link:
                raise ImagineFailed("Grok Imagine nie zwrócił filmu.")
            return link
        if status in {"failed", "expired", "cancelled", "canceled"}:
            raise ImagineFailed("Grok Imagine nie nakręcił filmu.")
        if time.monotonic() >= deadline:
            raise ImagineFailed("Kręcenie filmu trwało zbyt długo.")
        time.sleep(3)


def _download_video(url: str) -> bytes:
    request = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            raw = response.read(40_000_001)
    except (urllib.error.URLError, TimeoutError) as exc:
        raise ImagineFailed("Nie udało się pobrać filmu.") from exc
    if not raw or len(raw) > 40_000_000 or b"ftyp" not in raw[:32]:
        raise ImagineFailed("Film z Grok Imagine ma nieobsługiwany format.")
    return raw
