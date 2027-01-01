"""HTTP API i strona Nokturnu."""

from __future__ import annotations

import base64
import json
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from Nocturne.dreamjournal import imagine, plan, techniques
from Nocturne.dreamjournal import db, lexicon, lucidity, sigil

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"


class EmotionIn(BaseModel):
    mood: str
    intensity: int

    @field_validator("mood")
    @classmethod
    def _mood(cls, value: str) -> str:
        value = value.strip()
        if value not in db.MOODS:
            raise ValueError("Nieznany nastrój.")
        return value

    @field_validator("intensity")
    @classmethod
    def _intensity(cls, value: int) -> int:
        if value < 0 or value > db.INTENSITY_MAX:
            raise ValueError("Intensywność emocji jest od 0 do 5.")
        return value


class DreamIn(BaseModel):
    title: str = ""
    body: str
    dream_date: str
    dream_time: str = ""
    mood: str = "dziwny"
    emotions: list[EmotionIn] | None = None
    lucid: bool = False
    clarity: int = 3
    place: str = ""
    symbols: list[str] | None = None
    techniques: list[str] = Field(default_factory=list)
    images: list[str] = Field(default_factory=list)
    image_names: list[str] | None = None

    @field_validator("title", "body", "place", "mood", "dream_date", "dream_time")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()

    @field_validator("title")
    @classmethod
    def _title(cls, value: str) -> str:
        if len(value) > 180:
            raise ValueError("Tytuł jest zbyt długi.")
        return value

    @field_validator("body")
    @classmethod
    def _body(cls, value: str) -> str:
        if not value:
            raise ValueError("Treść snu jest pusta.")
        if len(value) > 20000:
            raise ValueError("Sen jest zbyt długi.")
        return value

    @field_validator("place")
    @classmethod
    def _place(cls, value: str) -> str:
        if len(value) > 120:
            raise ValueError("Miejsce jest zbyt długie.")
        return value

    @field_validator("dream_date")
    @classmethod
    def _date(cls, value: str) -> str:
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValueError("Data powinna mieć format RRRR-MM-DD.") from exc
        if parsed.year < 1900 or parsed.year > 2100:
            raise ValueError("Data jest poza obsługiwanym zakresem.")
        return value

    @field_validator("dream_time")
    @classmethod
    def _time(cls, value: str) -> str:
        if not value:
            return ""
        if len(value) == 8 and value[5] == ":":
            value = value[:5]
        if len(value) != 5 or value[2] != ":":
            raise ValueError("Godzina powinna mieć format GG:MM.")
        hour, minute = value.split(":", 1)
        if not (hour.isdigit() and minute.isdigit()):
            raise ValueError("Godzina powinna mieć format GG:MM.")
        if int(hour) > 23 or int(minute) > 59:
            raise ValueError("Godzina powinna mieć format GG:MM.")
        return f"{int(hour):02d}:{int(minute):02d}"

    @field_validator("mood")
    @classmethod
    def _mood(cls, value: str) -> str:
        if value and value not in db.MOODS:
            raise ValueError("Nieznany nastrój.")
        return value

    @field_validator("emotions")
    @classmethod
    def _emotions(cls, value: list[EmotionIn] | None) -> list[EmotionIn] | None:
        if value is not None and len(value) > len(db.MOODS):
            raise ValueError("Zbyt wiele emocji naraz.")
        return value

    @field_validator("clarity")
    @classmethod
    def _clarity(cls, value: int) -> int:
        if value < 1 or value > 5:
            raise ValueError("Wyrazistość musi być od 1 do 5.")
        return value

    @field_validator("symbols")
    @classmethod
    def _symbols(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(value) > 40:
            raise ValueError("Zbyt wiele symboli naraz.")
        return value

    @field_validator("techniques")
    @classmethod
    def _techniques(cls, value: list[str]) -> list[str]:
        if len(value) > 12:
            raise ValueError("Zbyt wiele technik naraz.")
        return value

    @field_validator("images")
    @classmethod
    def _images(cls, value: list[str]) -> list[str]:
        if len(value) > 12:
            raise ValueError("Zbyt wiele obrazów przy jednym śnie.")
        for item in value:
            if not item.startswith("data:image/") or len(item) > 12_000_000:
                raise ValueError("Obraz snu ma nieobsługiwany format.")
        return value

    @field_validator("image_names")
    @classmethod
    def _image_names(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(value) > 12:
            raise ValueError("Zbyt wiele obrazów przy jednym śnie.")
        return value


class DreamImageIn(BaseModel):
    image: str

    @field_validator("image")
    @classmethod
    def _image(cls, value: str) -> str:
        value = value.strip()
        if ";base64," not in value or not value.startswith("data:"):
            raise ValueError("Obraz snu ma nieobsługiwany format.")
        if len(value) > 12_000_000:
            raise ValueError("Obraz snu jest zbyt duży.")
        return value


class SymbolIn(BaseModel):
    note: str = ""
    auto_detect: bool = True

    @field_validator("note")
    @classmethod
    def _note(cls, value: str) -> str:
        value = value.strip()
        if len(value) > 500:
            raise ValueError("Notatka jest zbyt długa.")
        return value


class SymbolDeleteIn(BaseModel):
    names: list[str]

    @field_validator("names")
    @classmethod
    def _names(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("Wybierz choć jeden symbol.")
        if len(value) > 500:
            raise ValueError("Za dużo symboli naraz.")
        return value


class DetectIn(BaseModel):
    text: str = ""

    @field_validator("text")
    @classmethod
    def _text(cls, value: str) -> str:
        if len(value) > 20000:
            raise ValueError("Tekst jest zbyt długi.")
        return value


class SymbolNoteIn(BaseModel):
    name: str
    note: str = ""
    auto_detect: bool = True


class SigilIn(BaseModel):
    count: int = 3
    group: int = 0

    @field_validator("count")
    @classmethod
    def _count(cls, value: int) -> int:
        if value not in {3, 4, 5}:
            raise ValueError("Sigil składa się z 3, 4 albo 5 snów.")
        return value

    @field_validator("group")
    @classmethod
    def _group(cls, value: int) -> int:
        if value < 0 or value > 500:
            raise ValueError("Nie ma takiej grupy snów.")
        return value


class ImportIn(BaseModel):
    dreams: list[DreamIn] = Field(default_factory=list)
    symbol_notes: list[SymbolNoteIn] = Field(default_factory=list)


@asynccontextmanager
async def _lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="Nokturn",
    description="Lokalny dziennik snów i symboli.",
    version="1.0.0",
    lifespan=_lifespan,
)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: object, exc: RequestValidationError) -> JSONResponse:
    message = "Sprawdź pola formularza."
    errors = exc.errors()
    if errors:
        raw = str(errors[0].get("msg", ""))
        prefix = "Value error, "
        if raw.startswith(prefix):
            message = raw[len(prefix):]
        elif errors[0].get("type") == "missing":
            message = "Brakuje wymaganych pól."
    return JSONResponse({"detail": message}, status_code=422)


@app.middleware("http")
async def _fresh_files(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


def _symbols_or_422(values: list[str] | None) -> list[str] | None:
    if values is None:
        return None
    result: list[str] = []
    seen: set[str] = set()
    try:
        for value in values:
            name = db.normalize_symbol(value)
            key = lexicon.fold(name)
            if key not in seen:
                seen.add(key)
                result.append(name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return result


def _techniques_or_422(values: list[str]) -> list[str]:
    try:
        return techniques.normalize(values)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _write_payload(payload: DreamIn) -> dict:
    return {
        "title": payload.title,
        "body": payload.body,
        "dream_date": payload.dream_date,
        "dream_time": payload.dream_time,
        "mood": payload.mood,
        "emotions": None if payload.emotions is None else [(item.mood, item.intensity) for item in payload.emotions],
        "lucid": payload.lucid,
        "clarity": payload.clarity,
        "place": payload.place,
        "symbols": _symbols_or_422(payload.symbols),
        "techniques": _techniques_or_422(payload.techniques),
    }


@app.get("/")
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/dreams")
def get_dreams(
    q: str = "",
    symbol: list[str] = Query(default_factory=list),
    mood: str = "",
    lucid: str = "",
    date_from: str = "",
    date_to: str = "",
    technique: list[str] = Query(default_factory=list),
) -> dict:
    return {
        "dreams": db.list_dreams(
            q=q,
            symbol_names=symbol,
            mood=mood,
            lucid_only=lucid == "1",
            date_from=date_from,
            date_to=date_to,
            technique_ids=technique,
        )
    }


@app.post("/api/dreams", status_code=201)
def post_dream(payload: DreamIn) -> dict:
    try:
        return db.create_dream(**_write_payload(payload))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/dreams/{dream_id}")
def get_dream(dream_id: int) -> dict:
    dream = db.get_dream(dream_id)
    if dream is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.")
    return dream


@app.put("/api/dreams/{dream_id}")
def put_dream(dream_id: int, payload: DreamIn) -> dict:
    try:
        dream = db.update_dream(
            dream_id,
            image_names=payload.image_names,
            **_write_payload(payload),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if dream is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.")
    return dream


@app.delete("/api/dreams/{dream_id}", status_code=204)
def remove_dream(dream_id: int) -> Response:
    if not db.delete_dream(dream_id):
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.")
    return Response(status_code=204)


@app.post("/api/dreams/{dream_id}/imagine")
def post_dream_imagine(dream_id: int) -> dict:
    dream = db.get_dream(dream_id)
    if dream is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.")
    if len(dream["images"]) >= 12:
        raise HTTPException(status_code=422, detail="Przy tym śnie jest już dwanaście obrazów.")
    if not imagine.dream_account(dream["body"]):
        raise HTTPException(status_code=422, detail="W tym śnie nie ma jeszcze opisu do zdjęcia.")
    try:
        phrase = imagine.mood_phrase(dream["mood"], dream.get("emotions"))
        raw, kind = imagine.render_dream(dream["title"], dream["place"], phrase, dream["body"])
    except imagine.ImagineUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except imagine.ImagineFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    mime = "png" if kind == "png" else "jpeg"
    data_url = f"data:image/{mime};base64,{base64.b64encode(raw).decode('ascii')}"
    try:
        return db.attach_image(dream_id, data_url)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/dreams/{dream_id}/images")
def post_dream_image(dream_id: int, payload: DreamImageIn) -> dict:
    dream = db.get_dream(dream_id)
    if dream is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.")
    if len(dream["images"]) >= 12:
        raise HTTPException(status_code=422, detail="Przy tym śnie jest już dwanaście obrazów.")
    try:
        return db.attach_uploaded_image(dream_id, payload.image)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/dreams/{dream_id}/images/{filename}/video")
def post_dream_video(dream_id: int, filename: str) -> dict:
    dream = db.get_dream(dream_id)
    if dream is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego snu.")
    if not any(item["filename"] == filename for item in dream["images"]):
        raise HTTPException(status_code=404, detail="Nie ma takiego obrazu przy tym śnie.")
    path = db.image_file(filename)
    if path is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego obrazu.")
    if not imagine.dream_account(dream["body"]):
        raise HTTPException(status_code=422, detail="W tym śnie nie ma jeszcze opisu do ożywienia.")
    mime = db.image_mime(path)
    try:
        phrase = imagine.mood_phrase(dream["mood"], dream.get("emotions"))
        raw = imagine.animate_dream(
            path.read_bytes(),
            mime,
            dream["title"],
            dream["place"],
            phrase,
            dream["body"],
        )
        return db.attach_video(dream_id, filename, raw)
    except imagine.ImagineUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except imagine.ImagineFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Nie ma takiego obrazu przy tym śnie.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/detect")
def post_detect(payload: DetectIn) -> dict:
    return {"symbols": db.detect(payload.text)}


@app.get("/api/suggest")
def get_suggest(q: str = "") -> dict:
    return {"suggestions": db.suggest(q)}


@app.get("/api/symbols")
def get_symbols() -> dict:
    return {"symbols": db.list_symbols()}


@app.put("/api/symbols/{name}")
def put_symbol(name: str, payload: SymbolIn) -> dict:
    try:
        return db.update_symbol(name, payload.note, payload.auto_detect)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete("/api/symbols/{name}", status_code=204)
def remove_symbol(name: str) -> Response:
    if not db.delete_symbol(name):
        raise HTTPException(status_code=404, detail="Nie ma takiego symbolu.")
    return Response(status_code=204)


@app.post("/api/symbols/delete")
def remove_symbols(payload: SymbolDeleteIn) -> dict:
    deleted = db.delete_symbols(payload.names)
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Nie ma takich symboli.")
    return {"deleted": deleted}


@app.get("/api/techniques")
def get_techniques() -> dict:
    return techniques.catalog_payload()


@app.get("/api/plan")
def get_plan(
    time: str = "23:30",
    technique: list[str] = Query(default_factory=list),
) -> dict:
    try:
        return plan.compose(time, technique)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/lexicon")
def get_lexicon() -> dict:
    return {
        "entries": [{"name": entry.name, "meaning": entry.meaning} for entry in lexicon.ENTRIES]
    }


def _sigil_payload(count: int, group: int) -> dict:
    dreams = db.list_sigil_dreams()
    if not dreams:
        group = 0
        groups = 0
    else:
        groups = (len(dreams) + count - 1) // count
        if group >= groups:
            group = groups - 1
    start = group * count
    batch = list(reversed(dreams[start:start + count]))
    built = sigil.compose(batch)
    return {
        "count": count,
        "group": group,
        "groups": groups,
        "dreams": [
            {"id": dream["id"], "title": dream["title"], "dream_date": dream["dream_date"]}
            for dream in batch
        ],
        "raw": built["raw"],
        "letters": built["letters"],
        "picks": built["picks"],
        "svg": built["svg"],
        "imagine": imagine.configured(),
    }


@app.get("/api/sigil")
def get_sigil(count: int = 3, group: int = 0) -> dict:
    if count not in {3, 4, 5}:
        raise HTTPException(status_code=422, detail="Sigil składa się z 3, 4 albo 5 snów.")
    if group < 0:
        raise HTTPException(status_code=422, detail="Nie ma takiej grupy snów.")
    return _sigil_payload(count, group)


@app.post("/api/sigil/imagine")
def post_sigil_imagine(payload: SigilIn) -> dict:
    built = _sigil_payload(payload.count, payload.group)
    if not built["letters"]:
        raise HTTPException(status_code=422, detail="Z tych snów nie składa się jeszcze sigil.")
    try:
        raw, kind = imagine.render_sigil(built["letters"])
    except imagine.ImagineUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except imagine.ImagineFailed as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    mime = "png" if kind == "png" else "jpeg"
    filename = db.store_image(f"data:image/{mime};base64,{base64.b64encode(raw).decode('ascii')}")
    return {"url": f"/api/media/{filename}", "letters": built["letters"]}


@app.get("/api/stats")
def get_stats() -> dict:
    return db.stats()


@app.get("/api/export")
def get_export() -> Response:
    body = json.dumps(db.export_data(), ensure_ascii=False, indent=2)
    return Response(
        content=body,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="nokturn-dziennik.json"'},
    )


@app.post("/api/import/lucidity")
async def post_lucidity_import(request: Request) -> dict:
    raw = await request.body()
    if len(raw) > 80 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Plik Lucidity jest zbyt duży.")
    if not raw.strip():
        raise HTTPException(status_code=422, detail="Plik Lucidity jest pusty.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1250")
    try:
        dreams = lucidity.parse_export(text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if len(dreams) > 2000:
        raise HTTPException(status_code=422, detail="Import może mieć najwyżej 2000 snów naraz.")
    try:
        return db.import_data(dreams, [])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/media/{filename}")
def get_media(filename: str) -> FileResponse:
    path = db.media_file(filename)
    if path is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego pliku.")
    return FileResponse(path)


@app.post("/api/import")
def post_import(payload: ImportIn) -> dict:
    if len(payload.dreams) > 500:
        raise HTTPException(status_code=422, detail="Import może mieć najwyżej 500 snów naraz.")
    try:
        dreams = []
        for dream in payload.dreams:
            item = dream.model_dump()
            item["symbols"] = _symbols_or_422(dream.symbols)
            item["techniques"] = _techniques_or_422(dream.techniques)
            item["images"] = dream.images
            item["title"] = db.derive_title(dream.title, dream.body)
            dreams.append(item)
        notes = [
            {
                "name": db.normalize_symbol(note.name),
                "note": note.note.strip(),
                "auto_detect": note.auto_detect,
            }
            for note in payload.symbol_notes
        ]
        return db.import_data(dreams, notes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
