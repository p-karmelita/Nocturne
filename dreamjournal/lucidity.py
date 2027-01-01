"""Import dziennika wyeksportowanego z aplikacji Lucidity jako HTML.

Format sprawdzony na eksporcie z polskim interfejsem: każdy sen jest w
``div.dream``, a obok treści są data, poziom świadomości, nastrój, notatki,
wyzwalacz, oznaczenia, motywy, emocje, interpretacja i obrazy.
"""

from __future__ import annotations

import re
from datetime import date
from html.parser import HTMLParser

from Nocturne.dreamjournal import lexicon
from Nocturne.dreamjournal.db import MOODS, normalize_symbol, resolve_emotions
from Nocturne.dreamjournal.techniques import normalize as normalize_techniques

MARKER = "— z Lucidity —"

_MONTHS = {
    "stycznia": 1,
    "lutego": 2,
    "marca": 3,
    "kwietnia": 4,
    "maja": 5,
    "czerwca": 6,
    "lipca": 7,
    "sierpnia": 8,
    "września": 9,
    "października": 10,
    "listopada": 11,
    "grudnia": 12,
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

_FIELDS = {
    "notatki": "notes",
    "notes": "notes",
    "poziom świadomości": "level",
    "lucidity level": "level",
    "awareness": "level",
    "wyzwalacz": "trigger",
    "trigger": "trigger",
    "nastrój": "mood",
    "mood": "mood",
    "motywy": "motifs",
    "themes": "motifs",
    "motifs": "motifs",
    "emocje": "emotions",
    "emotions": "emotions",
    "interpretacja": "interpretation",
    "interpretation": "interpretation",
}

_FLAGS = {
    "powracający sen": "Powracający sen",
    "fałszywe przebudzenie": "Fałszywe przebudzenie",
    "paraliż senny": "Paraliż senny",
    "koszmar": "Koszmar",
    "recurring dream": "Powracający sen",
    "false awakening": "Fałszywe przebudzenie",
    "sleep paralysis": "Paraliż senny",
    "nightmare": "Koszmar",
}

_MOOD_WORDS = {
    "cudowny": "ekstatyczny",
    "wonderful": "ekstatyczny",
    "lekko przyjemny": "spokojny",
    "slightly pleasant": "spokojny",
    "przyjemny": "radosny",
    "pleasant": "radosny",
    "lekko nieprzyjemny": "niepokojący",
    "slightly unpleasant": "niepokojący",
    "nieprzyjemny": "lękowy",
    "unpleasant": "lękowy",
    "neutralny": "dziwny",
    "neutral": "dziwny",
}

_EMOTION_MOOD = {
    "radość": "radosny",
    "joy": "radosny",
    "strach": "lękowy",
    "fear": "lękowy",
    "smutek": "smutny",
    "sadness": "smutny",
    "złość": "niepokojący",
    "anger": "niepokojący",
    "wstręt": "niepokojący",
    "disgust": "niepokojący",
    "zaskoczenie": "dziwny",
    "surprise": "dziwny",
    "oczekiwanie": "spokojny",
    "anticipation": "spokojny",
    "zaufanie": "spokojny",
    "trust": "spokojny",
    "relaks": "relaks",
    "relax": "relaks",
    "relaxation": "relaks",
    "przyjemność": "przyjemność",
    "pleasure": "przyjemność",
}

_TECHNIQUE_PATTERNS = (
    (r"\bdcim\b", "dcim"),
    (r"metod\w*\s+pośredni\w*|indirect\s+method", "dcim"),
    (r"\bvoid\b", "void"),
    (r"\bdeild\b", "deild"),
    (r"\bssild\b", "ssild"),
    (r"\bmild\b", "mild"),
    (r"\bfac\b", "fac"),
    (r"\bwild\b", "wild"),
    (r"świadom\w*\s+przejś\w*\s+progu|próg\s+jawy", "prog"),
    (r"\bwbtb\b", "wbtb"),
    (r"\bfild\b", "fild"),
    (r"\bdild\b", "dild"),
    (r"\bvild\b", "vild"),
    (r"\bcanwild\b", "canwild"),
    (r"\bsat\b", "sat"),
    (r"\bcat\b", "cat"),
    (r"test\w*\s+rzeczywistości|reality\s+checks?", "testy"),
    (r"\bmilam\b|joga\s+snu", "milam"),
)

_FIELD_RE = re.compile(r"^([^:]{2,40}):\s*(.*)$", re.S)
_DATE_RE = re.compile(r"^(\d{1,2})\s+([^\d]+?)\s+(\d{4})$")
_SCORE_RE = re.compile(r"^(.*?)\s*\((-?\d+)\)\s*$")
_EMOTION_RE = re.compile(r"^(.+?):\s*(-?\d+)\s*$")


def parse_export(html: str) -> list[dict]:
    if 'class="dream"' not in html and "class='dream'" not in html:
        raise ValueError("To nie jest eksport HTML z Lucidity.")
    parser = _LucidityParser()
    parser.feed(html)
    parser.close()
    if not parser.dreams:
        raise ValueError("W pliku Lucidity nie ma żadnego snu.")
    return [_to_nokturn(dream) for dream in parser.dreams]


class _LucidityParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.dreams: list[dict] = []
        self._dream: dict | None = None
        self._capture: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key: value or "" for key, value in attrs}
        if tag == "div" and "dream" in attributes.get("class", "").split():
            self._flush()
            self._dream = _blank_dream()
            return
        if self._dream is None:
            return
        if tag in {"h2", "p", "li"}:
            self._capture = tag
            self._buf = []
        elif tag == "br" and self._capture:
            self._buf.append("\n")
        elif tag == "img":
            src = attributes.get("src", "").strip()
            if src.startswith("data:image/"):
                self._dream["images"].append(src)
            elif src:
                self._dream["remote_images"].append(src)

    def handle_endtag(self, tag: str) -> None:
        if self._dream is None or self._capture != tag:
            return
        text = _clean("".join(self._buf))
        self._capture = None
        self._buf = []
        if not text:
            return
        if tag == "h2" and not self._dream["title"]:
            self._dream["title"] = text
        elif tag == "li" and self._dream["last_field"] == "emotions":
            self._dream["emotion_items"].append(text)
        elif tag == "p":
            self._consume_paragraph(text)

    def handle_data(self, data: str) -> None:
        if self._capture is not None:
            self._buf.append(data)

    def close(self) -> None:
        super().close()
        self._flush()

    def _consume_paragraph(self, text: str) -> None:
        assert self._dream is not None
        parsed = _parse_date(text)
        if parsed and not self._dream["dream_date"] and not self._dream["paragraphs"]:
            self._dream["dream_date"] = parsed
            return
        flags = _parse_flags(text)
        if flags:
            self._dream["flags"].extend(flags)
            return
        field = _FIELD_RE.match(text)
        if field:
            kind = _FIELDS.get(field.group(1).strip().casefold())
            if kind:
                self._dream["last_field"] = kind
                value = field.group(2).strip()
                if kind == "emotions":
                    return
                self._dream[kind] = value
                return
        self._dream["paragraphs"].append(text)

    def _flush(self) -> None:
        if self._dream is None:
            return
        if self._dream["title"] or self._dream["paragraphs"] or self._dream["dream_date"]:
            self.dreams.append(self._dream)
        self._dream = None
        self._capture = None


def _blank_dream() -> dict:
    return {
        "title": "",
        "dream_date": "",
        "paragraphs": [],
        "notes": "",
        "level": "",
        "trigger": "",
        "mood": "",
        "motifs": "",
        "interpretation": "",
        "emotion_items": [],
        "flags": [],
        "images": [],
        "remote_images": [],
        "last_field": "",
    }


def _clean(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _parse_date(value: str) -> str:
    match = _DATE_RE.fullmatch(value.strip())
    if not match:
        return ""
    month = _MONTHS.get(match.group(2).strip().casefold())
    if month is None:
        return ""
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return ""


def _parse_flags(value: str) -> list[str]:
    parts = [part.strip() for part in value.split(",")]
    if not parts or any(not part for part in parts):
        return []
    names = []
    for part in parts:
        canonical = _FLAGS.get(part.casefold())
        if canonical is None:
            return []
        names.append(canonical)
    return names


def _to_nokturn(dream: dict) -> dict:
    narrative = "\n\n".join(dream["paragraphs"]).strip()
    title = dream["title"]
    label = title or "ten sen"
    if not dream["dream_date"]:
        raise ValueError(f"W śnie „{label}” brakuje daty, którą Nokturn rozumie.")
    if not narrative:
        raise ValueError(f"Sen „{label}” nie ma treści.")
    level = _level(dream["level"])
    emotions = _emotions(dream["emotion_items"])
    flags = list(dict.fromkeys(dream["flags"]))
    sliders = _slider_emotions(dream["mood"], emotions)
    if sliders:
        mood, stored = resolve_emotions("", sliders)
    else:
        mood = _mood(dream["mood"], emotions, flags)
        stored = None
    motifs = _split_list(dream["motifs"])
    techniques = _techniques(dream["notes"], dream["trigger"])
    lines = []
    if dream["notes"]:
        lines.append(f"Notatki: {dream['notes']}")
    if dream["level"]:
        lines.append(f"Poziom świadomości: {dream['level'].strip()}")
    if dream["trigger"]:
        lines.append(f"Wyzwalacz: {dream['trigger']}")
    if flags:
        lines.append("Oznaczenia: " + ", ".join(flags))
    if dream["mood"]:
        lines.append(f"Nastrój: {dream['mood']}")
    if motifs:
        lines.append("Motywy: " + ", ".join(motifs))
    if emotions:
        lines.append("Emocje: " + ", ".join(f"{name} {score}" for name, score in emotions))
    if dream["remote_images"]:
        lines.append("Obrazy: " + ", ".join(dream["remote_images"]))
    if dream["interpretation"]:
        lines.append("Interpretacja:\n" + dream["interpretation"])
    body = narrative
    if lines:
        body = f"{narrative}\n\n{MARKER}\n" + "\n".join(lines)
    payload = {
        "title": title,
        "body": body,
        "dream_date": dream["dream_date"],
        "dream_time": "",
        "mood": mood,
        "lucid": level >= 1,
        "clarity": 3,
        "place": "",
        "symbols": _symbols(narrative, motifs, flags),
        "techniques": techniques,
        "images": dream["images"],
    }
    if stored is not None:
        payload["emotions"] = [{"mood": name, "intensity": strength} for name, strength in stored]
    return payload


def _level(value: str) -> int:
    text = value.strip()
    if not re.fullmatch(r"-?\d+", text):
        return 0
    return int(text)


def _split_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _scale_intensity(score: int) -> int:
    if score <= 0:
        return 0
    return min(5, (min(score, 100) + 19) // 20)


def _label_emotion(label: str) -> tuple[str, int] | None:
    text = label.strip()
    if not text:
        return None
    score_match = _SCORE_RE.fullmatch(text)
    word = score_match.group(1).strip().casefold() if score_match else text.casefold()
    mood = ""
    for key in sorted(_MOOD_WORDS, key=len, reverse=True):
        if word == key:
            mood = _MOOD_WORDS[key]
            break
    if not mood and score_match:
        score = int(score_match.group(2))
        if score >= 70:
            mood = "ekstatyczny"
        elif score >= 40:
            mood = "radosny"
        elif score >= 15:
            mood = "spokojny"
        elif score >= -10:
            mood = "dziwny"
        elif score >= -35:
            mood = "niepokojący"
        else:
            mood = "lękowy"
        return mood, _scale_intensity(abs(score)) or 1
    if not mood:
        return None
    if score_match:
        level = _scale_intensity(int(score_match.group(2))) or 3
    else:
        level = 3
    return mood, level


def _slider_emotions(label: str, emotions: list[tuple[str, int]]) -> list[tuple[str, int]]:
    scores: dict[str, int] = {}
    for name, score in emotions:
        mood = _EMOTION_MOOD.get(name.casefold())
        if not mood:
            continue
        level = _scale_intensity(score)
        if level:
            scores[mood] = max(scores.get(mood, 0), level)
    labeled = _label_emotion(label)
    if labeled:
        mood, level = labeled
        scores[mood] = max(scores.get(mood, 0), level)
    return [(mood, scores[mood]) for mood in MOODS if mood in scores]


def _emotions(items: list[str]) -> list[tuple[str, int]]:
    parsed = []
    for item in items:
        match = _EMOTION_RE.fullmatch(item.strip())
        if not match:
            continue
        parsed.append((match.group(1).strip(), int(match.group(2))))
    return parsed


def _mood(label: str, emotions: list[tuple[str, int]], flags: list[str]) -> str:
    score_match = _SCORE_RE.fullmatch(label.strip()) if label else None
    word = score_match.group(1).strip().casefold() if score_match else label.strip().casefold()
    for key in sorted(_MOOD_WORDS, key=len, reverse=True):
        if word == key:
            return _MOOD_WORDS[key]
    if score_match:
        score = int(score_match.group(2))
        if score >= 70:
            return "ekstatyczny"
        if score >= 40:
            return "radosny"
        if score >= 15:
            return "spokojny"
        if score >= -10:
            return "dziwny"
        if score >= -35:
            return "niepokojący"
        return "lękowy"
    best_name = ""
    best_score = -1
    for name, score in emotions:
        if score > best_score:
            best_name = name.casefold()
            best_score = score
    if best_score > 0:
        if best_name in {"radość", "joy"} and best_score >= 70:
            return "ekstatyczny"
        return _EMOTION_MOOD.get(best_name, "dziwny")
    if "Koszmar" in flags:
        return "lękowy"
    return "dziwny"


def _techniques(notes: str, trigger: str) -> list[str]:
    blob = f"{notes}\n{trigger}"
    found = [technique_id for pattern, technique_id in _TECHNIQUE_PATTERNS if re.search(pattern, blob, re.IGNORECASE)]
    return normalize_techniques(found)


def _symbols(narrative: str, motifs: list[str], flags: list[str]) -> list[str]:
    names = list(lexicon.match_terms(narrative))
    for raw in [*motifs, *flags]:
        try:
            names.append(normalize_symbol(raw))
        except ValueError:
            continue
    unique: list[str] = []
    seen: set[str] = set()
    for name in names:
        key = lexicon.fold(name)
        if key in seen:
            continue
        seen.add(key)
        unique.append(name)
    return unique
