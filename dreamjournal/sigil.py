"""Sigil z liter snu.

Z zapisu bierze się pierwszą literę co trzeciego zdania. Z trzech, czterech
albo pięciu kolejnych snów składa się jeden ciąg. Litery, które już wystąpiły,
odpadają, a z pozostałych powstaje znak złożony z ich kresek.
"""

from __future__ import annotations

import html
import math
import re

MARKER = "\n\n— z Lucidity —"
_ABBREVIATIONS = {"np", "itd", "itp", "dr", "mgr", "tzn", "tj", "ul", "sw", "św", "ok", "godz", "inz", "inż"}

# Kreski litery w polu 0–10 na 0–14. Zero jest na dole.
_GLYPHS: dict[str, list[list[tuple[float, float]]]] = {
    "A": [[(1, 1), (5, 13), (9, 1)], [(2.6, 6), (7.4, 6)]],
    "Ą": [[(1, 2), (5, 13), (9, 2)], [(2.6, 6.5), (7.4, 6.5)], [(7, 2), (10, 0)]],
    "B": [[(2, 1), (2, 13), (6.5, 13), (8.5, 10.5), (6.5, 7.5), (2, 7.5)], [(2, 7.5), (7, 7.5), (9, 4.5), (7, 1), (2, 1)]],
    "C": [[(8.5, 11.5), (5, 13), (2, 9), (2, 5), (5, 1), (8.5, 2.5)]],
    "Ć": [[(8.5, 10.5), (5, 12), (2, 8.5), (2, 4.5), (5, 1), (8.5, 2.5)], [(4, 14), (6.5, 12.5)]],
    "D": [[(2, 1), (2, 13), (6, 13), (9, 9), (9, 5), (6, 1), (2, 1)]],
    "E": [[(8, 13), (2, 13), (2, 1), (8, 1)], [(2, 7), (7, 7)]],
    "Ę": [[(8, 12), (2, 12), (2, 2), (8, 2)], [(2, 7), (7, 7)], [(6.5, 2), (9.5, 0)]],
    "F": [[(2, 1), (2, 13), (8, 13)], [(2, 7), (7, 7)]],
    "G": [[(8, 11), (5, 13), (2, 9), (2, 4), (5, 1), (8, 3), (8, 6), (5.5, 6)]],
    "H": [[(2, 1), (2, 13)], [(8, 1), (8, 13)], [(2, 7), (8, 7)]],
    "I": [[(5, 1), (5, 13)], [(3, 13), (7, 13)], [(3, 1), (7, 1)]],
    "J": [[(6, 13), (6, 4), (4, 1), (2, 3)]],
    "K": [[(2, 1), (2, 13)], [(8, 13), (2, 7), (8.5, 1)]],
    "L": [[(2, 13), (2, 1), (8, 1)]],
    "Ł": [[(2, 13), (2, 1), (8, 1)], [(0.5, 8), (4.5, 5)]],
    "M": [[(1, 1), (1, 13), (5, 7), (9, 13), (9, 1)]],
    "N": [[(2, 1), (2, 13), (8, 1), (8, 13)]],
    "Ń": [[(2, 1), (2, 12), (8, 1), (8, 12)], [(3.5, 14), (6.5, 12.5)]],
    "O": [[(5, 13), (2, 10), (2, 4), (5, 1), (8, 4), (8, 10), (5, 13)]],
    "Ó": [[(5, 12), (2, 9.5), (2, 3.5), (5, 1), (8, 3.5), (8, 9.5), (5, 12)], [(3.2, 14), (6.8, 12.2)]],
    "P": [[(2, 1), (2, 13), (7, 13), (9, 10.5), (7, 7.5), (2, 7.5)]],
    "R": [[(2, 1), (2, 13), (7, 13), (9, 10.5), (7, 7.5), (2, 7.5)], [(5.5, 7.5), (9, 1)]],
    "S": [[(8, 11), (5, 13), (2.5, 11), (7.5, 3), (5, 1), (2, 3)]],
    "Ś": [[(8, 10), (5, 12), (2.5, 10), (7.5, 3), (5, 1), (2, 3)], [(3.5, 14), (6.5, 12.4)]],
    "T": [[(1, 13), (9, 13)], [(5, 13), (5, 1)]],
    "U": [[(2, 13), (2, 4), (5, 1), (8, 4), (8, 13)]],
    "W": [[(1, 13), (3, 1), (5, 8), (7, 1), (9, 13)]],
    "Y": [[(1, 13), (5, 7), (9, 13)], [(5, 7), (5, 1)]],
    "Z": [[(2, 13), (8, 13), (2, 1), (8, 1)]],
    "Ź": [[(2, 12), (8, 12), (2, 1), (8, 1)], [(3.5, 14), (6.5, 12.4)]],
    "Ż": [[(2, 12), (8, 12), (2, 1), (8, 1)], [(5, 14), (5, 13)]],
}


def narrative(body: str) -> str:
    head, separator, _rest = str(body).partition(MARKER)
    return head if separator else str(body)


def sentences(text: str) -> list[str]:
    rough = re.split(r"[.!?…]+|\n+", narrative(text))
    found: list[str] = []
    for part in rough:
        piece = part.strip(" \t\"„”«»'()[]")
        if not piece:
            continue
        token = re.sub(r"[.!?…]+$", "", found[-1]).split()[-1].casefold() if found else ""
        if token in _ABBREVIATIONS:
            found[-1] = f"{found[-1]} {piece}"
        else:
            found.append(piece)
    return found


def first_letter(sentence: str) -> str:
    for char in sentence:
        if char.isalpha():
            return char.upper()
    return ""


def letters_from_text(text: str) -> list[dict]:
    picked = []
    for index, sentence in enumerate(sentences(text), start=1):
        if index % 3:
            continue
        letter = first_letter(sentence)
        if not letter:
            continue
        picked.append({"index": index, "letter": letter, "excerpt": sentence[:90]})
    return picked


def unique_letters(raw: str) -> str:
    seen: set[str] = set()
    kept: list[str] = []
    for char in raw.upper():
        if not char.isalpha() or char in seen:
            continue
        seen.add(char)
        kept.append(char)
    return "".join(kept)


def compose(dreams: list[dict]) -> dict:
    """dreams are already the chosen batch, oldest first."""
    picks = []
    for dream in dreams:
        for pick in letters_from_text(dream.get("body") or ""):
            picks.append(
                {
                    "dream_id": dream.get("id"),
                    "title": dream.get("title") or "",
                    "dream_date": dream.get("dream_date") or "",
                    "sentence": pick["index"],
                    "letter": pick["letter"],
                    "excerpt": pick["excerpt"],
                }
            )
    raw = "".join(item["letter"] for item in picks)
    letters = unique_letters(raw)
    return {"raw": raw, "letters": letters, "picks": picks, "svg": sigil_svg(letters)}


def sigil_svg(letters: str) -> str:
    glyphs = [char for char in letters.upper() if char in _GLYPHS or char.isalpha()]
    glyphs = glyphs[:18]
    if not glyphs:
        return ""
    size = 640
    center = size / 2
    count = len(glyphs)
    radius = 0 if count == 1 else min(168, 46 + count * 16)
    scale = 7.2 if count > 8 else 9.4
    ink = []
    anchors: list[tuple[float, float]] = []
    for index, letter in enumerate(glyphs):
        theta = (-math.pi / 2) + (index / count) * math.tau
        origin_x = center + math.cos(theta) * radius
        origin_y = center + math.sin(theta) * radius
        rotation = math.degrees(theta + math.pi / 2) * 0.35
        drawn = _place(letter, origin_x, origin_y, scale, rotation)
        ink.extend(drawn)
        if drawn:
            anchors.append(drawn[0][0])
    connector = ""
    if len(anchors) > 1:
        connector = f'<path d="{_smooth(anchors)}" fill="none" stroke="#1c140f" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>'
    strokes = "".join(
        f'<path d="{_polyline(points)}" fill="none" stroke="#24180f" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
        for points in ink
    )
    title = html.escape(f"Sigil {''.join(glyphs)}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        f'<rect width="{size}" height="{size}" rx="48" fill="#f6efe4"/>'
        f"{connector}{strokes}</svg>"
    )


def _place(letter: str, origin_x: float, origin_y: float, scale: float, rotation: float) -> list[list[tuple[float, float]]]:
    strokes = _GLYPHS.get(letter) or [[(5, 2), (5, 12)]]
    radians = math.radians(rotation)
    placed = []
    for stroke in strokes:
        points = []
        for x_value, y_value in stroke:
            local_x = (x_value - 5) * scale
            local_y = (7 - y_value) * scale
            turned_x = local_x * math.cos(radians) - local_y * math.sin(radians)
            turned_y = local_x * math.sin(radians) + local_y * math.cos(radians)
            points.append((origin_x + turned_x, origin_y + turned_y))
        placed.append(points)
    return placed


def _polyline(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    head = f"M {points[0][0]:.1f} {points[0][1]:.1f}"
    tail = " ".join(f"L {x_value:.1f} {y_value:.1f}" for x_value, y_value in points[1:])
    return f"{head} {tail}".strip()


def _smooth(points: list[tuple[float, float]]) -> str:
    if len(points) < 2:
        return ""
    parts = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for start, end in zip(points, points[1:]):
        control_x = (start[0] + end[0]) / 2 + (end[1] - start[1]) * 0.18
        control_y = (start[1] + end[1]) / 2 - (end[0] - start[0]) * 0.18
        parts.append(f"Q {control_x:.1f} {control_y:.1f} {end[0]:.1f} {end[1]:.1f}")
    return " ".join(parts)
