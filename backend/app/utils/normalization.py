from __future__ import annotations

import re
import unicodedata
from typing import Any

from .constants import DETAIL_LEVELS


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.lower().replace("’", "'")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def compact(value: Any) -> str:
    return normalize_text(value).replace(" ", "")


LEVEL_ALIASES = {
    "6eme": "6ème",
    "5eme": "5ème",
    "4eme": "4ème",
    "3eme": "3ème",
    "1ercycle": "1er CYCLE",
    "1ercycles": "1er CYCLE",
    "2ndcycle": "2nd CYCLE",
    "2ndcycles": "2nd CYCLE",
    "2ndea": "2ndeA",
    "2nde a": "2ndeA",
    "2ndec": "2ndeC",
    "2nde c": "2ndeC",
    "1erea1": "1èreA1",
    "1ere a1": "1èreA1",
    "1erea2": "1èreA2",
    "1ere a2": "1èreA2",
    "1erec": "1èreC",
    "1ere c": "1èreC",
    "1ered": "1èreD",
    "1ere d": "1èreD",
    "tlea1": "TleA1",
    "tle a1": "TleA1",
    "tlea2": "TleA2",
    "tle a2": "TleA2",
    "tlec": "TleC",
    "tle c": "TleC",
    "tled": "TleD",
    "tle d": "TleD",
}
for level in DETAIL_LEVELS:
    LEVEL_ALIASES[compact(level)] = level
    LEVEL_ALIASES[normalize_text(level)] = level
LEVEL_ALIASES["1er cycle"] = "1er CYCLE"
LEVEL_ALIASES["2nd cycle"] = "2nd CYCLE"


def normalize_level(value: Any) -> str:
    text = normalize_text(value)
    if not text:
        return ""
    return LEVEL_ALIASES.get(compact(text), LEVEL_ALIASES.get(text, str(value).strip()))


def normalize_establishment(value: Any) -> str:
    return normalize_text(value)


def normalize_status(value: Any) -> str:
    text = normalize_text(value)
    if text.startswith("priv"):
        return "PRIVÉ"
    if text.startswith("publ"):
        return "PUBLIC"
    return str(value).strip().upper() if value is not None else ""


def parse_school_year(value: Any) -> str | None:
    if value is None:
        return None
    match = re.search(r"(20\d{2})\s*[-–/]\s*(20\d{2})", str(value))
    if not match:
        return None
    return f"{match.group(1)}-{match.group(2)}"


def parse_trimester(value: Any) -> int | None:
    if value is None:
        return None
    text = normalize_text(value)
    match = re.search(r"\b(\d)\s*(?:er|eme|e)?\s*trimestre\b", text)
    if match:
        return int(match.group(1))
    match = re.search(r"\btrimestre\s*(\d)\b", text)
    if match:
        return int(match.group(1))
    return None


def as_number(value: Any) -> float | int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    text = str(value).strip().replace("%", "").replace(" ", "")
    if not text or text.startswith("="):
        return None
    text = text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return int(number) if number.is_integer() else number


def ratio(numerator: float | int | None, denominator: float | int | None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def sum_present(values: list[float | int | None]) -> float | int | None:
    present = [value for value in values if value is not None]
    if not present:
        return None
    return sum(present)


def add_present(left: float | int | None, right: float | int | None) -> float | int | None:
    if left is None or right is None:
        return None
    return left + right


def subtract_present(left: float | int | None, right: float | int | None) -> float | int | None:
    if left is None or right is None:
        return None
    return left - right
