from __future__ import annotations

from typing import Any

from openpyxl.utils import get_column_letter

from ..utils.constants import CANONICAL_DISCIPLINES
from ..utils.normalization import normalize_text


def merged_value(ws, row: int, column: int, merged: dict[tuple[int, int], Any] | None = None) -> Any:
    if merged is not None and (row, column) in merged:
        return merged[(row, column)]
    value = ws.cell(row, column).value
    if value is not None:
        return value
    for cell_range in ws.merged_cells.ranges:
        if (
            cell_range.min_row <= row <= cell_range.max_row
            and cell_range.min_col <= column <= cell_range.max_col
        ):
            return ws.cell(cell_range.min_row, cell_range.min_col).value
    return None


def build_merged_map(ws) -> dict[tuple[int, int], Any]:
    result: dict[tuple[int, int], Any] = {}
    for cell_range in ws.merged_cells.ranges:
        value = ws.cell(cell_range.min_row, cell_range.min_col).value
        for row in range(cell_range.min_row, cell_range.max_row + 1):
            for column in range(cell_range.min_col, cell_range.max_col + 1):
                result[(row, column)] = value
    return result


def _rendement_group(group: Any) -> str | None:
    text = normalize_text(group)
    if not text:
        return None
    if "effectif total inscrit" in text or ("inscrit" in text and "effectif" in text):
        return "inscrit"
    if "non classe" in text:
        return "unranked"
    if "effectif classe" in text or text == "classe":
        return "ranked"
    if "mgt1" in text or "mgt" in text or "moyenne generale" in text:
        if "8 50" in text:
            if "10" in text:
                return "band850"
            return "below850"
        return "mgt10"
    return None


def _rendement_field(group: str, subheader: Any) -> str | None:
    raw = str(subheader or "")
    text = normalize_text(subheader)
    if not text or "%" in raw or "pourcent" in text:
        return None
    if "total" in text:
        suffix = "total"
    elif "fille" in text:
        suffix = "girls"
    elif "garcon" in text:
        suffix = "boys"
    else:
        return None
    prefixes = {
        "inscrit": "enrolled",
        "ranked": "ranked",
        "unranked": "unranked",
        "mgt10": "mgt10",
        "band850": "band850",
        "below850": "below850",
    }
    return f"{prefixes[group]}_{suffix}"


def map_rendement_columns(ws) -> tuple[dict[str, str], dict[str, int], list[str]]:
    merged = build_merged_map(ws)
    header_row = None
    for row in range(1, min(ws.max_row, 20) + 1):
        headers = [normalize_text(merged_value(ws, row, col, merged)) for col in range(1, ws.max_column + 1)]
        if any("effectif total inscrit" in header for header in headers) and any(
            "etablissement" in header for header in headers
        ):
            header_row = row
            break
    if header_row is None:
        return {}, {}, ["Impossible de trouver les en-têtes du rendement général."]

    mapping: dict[str, str] = {}
    metadata: dict[str, int] = {"header_row": header_row}
    errors: list[str] = []
    for column in range(1, ws.max_column + 1):
        group_value = merged_value(ws, header_row, column, merged)
        subheader = merged_value(ws, header_row + 1, column, merged)
        if subheader is None:
            subheader = merged_value(ws, header_row + 2, column, merged)
        group_text = normalize_text(group_value)
        if "niveau" in group_text:
            metadata["level_col"] = column
        elif "etablissement" in group_text:
            metadata["establishment_col"] = column
        elif "statut" in group_text:
            metadata["status_col"] = column
        elif "drena" in group_text:
            metadata["drena_col"] = column
        group = _rendement_group(group_value)
        if not group:
            continue
        field = _rendement_field(group, subheader)
        if field:
            mapping[field] = get_column_letter(column)
    metadata["data_start"] = header_row + 2
    required = [
        "enrolled_girls",
        "enrolled_boys",
        "ranked_girls",
        "ranked_boys",
        "mgt10_girls",
        "mgt10_boys",
        "band850_girls",
        "band850_boys",
        "below850_girls",
        "below850_boys",
    ]
    missing = [field for field in required if field not in mapping]
    if missing:
        errors.append("Colonnes de rendement non reconnues : " + ", ".join(missing))
    for key in ["level_col", "establishment_col"]:
        if key not in metadata:
            errors.append(f"Colonne obligatoire introuvable : {key}")
    return mapping, metadata, errors


def canonical_discipline(value: Any) -> str | None:
    text = normalize_text(value)
    if not text:
        return None
    if text in CANONICAL_DISCIPLINES:
        return CANONICAL_DISCIPLINES[text]
    if text.startswith("francais"):
        return "FRANCAIS"
    if "physique" in text and "chimie" in text:
        return "PC"
    if "histoire" in text and "geo" in text:
        return "HG"
    if "philosophie" in text or text == "philo":
        return "PHILO"
    if "compo" in text and "fr" in text:
        return "COMPO_FR"
    if "orth" in text and "gram" in text:
        return "ORTH_GRAM"
    return None


def map_discipline_columns(ws) -> tuple[dict[str, dict[str, int]], dict[str, int], list[str]]:
    merged = build_merged_map(ws)
    genre_col = None
    header_row = None
    for row in range(1, min(ws.max_row, 20) + 1):
        for column in range(1, ws.max_column + 1):
            if normalize_text(merged_value(ws, row, column, merged)) == "genre":
                genre_col = column
                header_row = row
                break
        if genre_col:
            break
    if not genre_col or not header_row:
        return {}, {}, ["Impossible de trouver la colonne Genre dans la feuille des disciplines."]

    level_col = genre_col - 1
    starts: list[tuple[int, str]] = []
    unknown: list[str] = []
    for column in range(genre_col + 1, ws.max_column + 1):
        value = ws.cell(header_row, column).value
        if value is None:
            continue
        canonical = canonical_discipline(value)
        if canonical:
            starts.append((column, canonical))
        elif normalize_text(value) not in {"disciplines", "niveaux"}:
            unknown.append(str(value).strip())

    subjects: dict[str, dict[str, int]] = {}
    for index, (start, canonical) in enumerate(starts):
        end = starts[index + 1][0] - 1 if index + 1 < len(starts) else ws.max_column
        columns: dict[str, int] = {}
        for column in range(start, end + 1):
            sub1 = merged_value(ws, header_row + 1, column, merged)
            sub2 = merged_value(ws, header_row + 2, column, merged)
            combined = normalize_text(f"{sub1 or ''} {sub2 or ''}")
            raw = f"{sub1 or ''} {sub2 or ''}"
            if "effectif classe" in combined:
                columns["ranked"] = column
            elif ("mt1" in combined or "mt 1" in combined) and "%" not in raw:
                columns["below"] = column
            elif "%" in raw or "pourcent" in combined:
                columns["percent"] = column
        if "ranked" not in columns and start <= end:
            columns["ranked"] = start
        if "below" not in columns and start + 1 <= end:
            columns["below"] = start + 1
        if "percent" not in columns and start + 2 <= end:
            columns["percent"] = start + 2
        subjects[canonical] = columns

    metadata = {
        "header_row": header_row,
        "genre_col": genre_col,
        "level_col": level_col,
        "data_start": header_row + 3,
    }
    errors = [f"Discipline non reconnue : {name}" for name in unknown]
    if not subjects:
        errors.append("Aucune discipline reconnue dans la feuille.")
    return subjects, metadata, errors
