from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell

from ..utils.constants import DETAIL_LEVELS, REQUIRED_SOURCE_SHEETS
from ..utils.normalization import normalize_level, normalize_status, normalize_text
from .column_mapper import map_rendement_columns

VALID_STATUSES = {"PUBLIC", "PRIVÉ"}


def _safe_text(value: str) -> str:
    return f"'{value}" if value.startswith(("=", "+", "-", "@")) else value


def _target_cell(worksheet, row: int, column: int, data_start: int):
    cell = worksheet.cell(row, column)
    if not isinstance(cell, MergedCell):
        return cell
    for cell_range in worksheet.merged_cells.ranges:
        if (
            cell_range.min_row >= data_start
            and cell_range.min_row <= row <= cell_range.max_row
            and cell_range.min_col <= column <= cell_range.max_col
        ):
            return worksheet.cell(cell_range.min_row, cell_range.min_col)
    return None


def correct_metadata_in_copy(
    source_path: str | Path,
    output_path: str | Path,
    *,
    status: str | None = None,
    establishment_name: str | None = None,
) -> dict[str, Any]:
    normalized_status = normalize_status(status) if status is not None else None
    if status is not None and normalized_status not in VALID_STATUSES:
        raise ValueError("Le statut doit être Public ou Privé.")
    clean_name = establishment_name.strip() if establishment_name is not None else None
    if establishment_name is not None and not clean_name:
        raise ValueError("Le nom de l’établissement ne peut pas être vide.")
    if normalized_status is None and clean_name is None:
        raise ValueError("Aucun statut ou nom à corriger.")

    source = Path(source_path)
    output = Path(output_path)
    if source.resolve() == output.resolve():
        raise ValueError("La copie de correction doit avoir un chemin distinct de l’original.")
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, output)
    workbook = load_workbook(output)
    try:
        required_name = normalize_text(REQUIRED_SOURCE_SHEETS[0])
        worksheet = next((item for item in workbook.worksheets if normalize_text(item.title) == required_name), None)
        if worksheet is None:
            raise ValueError(f"Feuille obligatoire absente : {REQUIRED_SOURCE_SHEETS[0]}")
        _, metadata, _ = map_rendement_columns(worksheet)
        level_column = metadata.get("level_col")
        if not level_column:
            raise ValueError("Colonne Niveau introuvable dans le classeur.")
        data_start = metadata.get("data_start", 1)
        target_row = next(
            (
                row
                for row in range(data_start, worksheet.max_row + 1)
                if normalize_level(worksheet.cell(row, level_column).value) in DETAIL_LEVELS
            ),
            None,
        )
        if target_row is None:
            raise ValueError("Aucune ligne de niveau exploitable pour corriger le fichier.")

        corrections: dict[str, Any] = {"sheet": worksheet.title}
        if normalized_status is not None:
            status_column = metadata.get("status_col")
            if not status_column:
                raise ValueError("Colonne Statut introuvable dans le classeur.")
            target = _target_cell(worksheet, target_row, status_column, data_start)
            if target is None:
                raise ValueError("Cellule de statut introuvable dans le classeur.")
            target.value = "Public" if normalized_status == "PUBLIC" else "Privé"
            corrections.update({"cell": target.coordinate, "status": normalized_status})

        if clean_name is not None:
            establishment_column = metadata.get("establishment_col")
            if not establishment_column:
                raise ValueError("Colonne Etablissement introuvable dans le classeur.")
            target = _target_cell(worksheet, target_row, establishment_column, data_start)
            if target is None:
                raise ValueError("Cellule Etablissement introuvable dans le classeur.")
            target.value = _safe_text(clean_name)
            corrections.update(
                {
                    "establishment_cell": target.coordinate,
                    "establishment_name": clean_name,
                }
            )
        workbook.save(output)
        return corrections
    finally:
        workbook.close()


def correct_status_in_copy(source_path: str | Path, output_path: str | Path, status: str) -> dict[str, Any]:
    return correct_metadata_in_copy(source_path, output_path, status=status)
