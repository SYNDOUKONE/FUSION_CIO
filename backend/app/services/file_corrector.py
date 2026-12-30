from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell

from ..utils.constants import DETAIL_LEVELS, REQUIRED_SOURCE_SHEETS
from ..utils.normalization import normalize_level, normalize_status, normalize_text
from .column_mapper import map_rendement_columns


def correct_status_in_copy(source_path: str | Path, output_path: str | Path, status: str) -> dict[str, Any]:
    normalized = normalize_status(status)
    if normalized not in {"PUBLIC", "PRIVÉ"}:
        raise ValueError("Le statut doit être Public ou Privé.")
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
        status_column = metadata.get("status_col")
        level_column = metadata.get("level_col")
        if not status_column or not level_column:
            raise ValueError("Colonnes Statut ou Niveau introuvables dans le classeur.")
        target = None
        data_start = metadata.get("data_start", 1)
        for row in range(data_start, worksheet.max_row + 1):
            if normalize_level(worksheet.cell(row, level_column).value) not in DETAIL_LEVELS:
                continue
            cell = worksheet.cell(row, status_column)
            if not isinstance(cell, MergedCell):
                target = cell
                break
            for cell_range in worksheet.merged_cells.ranges:
                if (
                    cell_range.min_row >= data_start
                    and cell_range.min_row <= row <= cell_range.max_row
                    and cell_range.min_col <= status_column <= cell_range.max_col
                ):
                    target = worksheet.cell(cell_range.min_row, cell_range.min_col)
                    break
            if target is not None:
                break
        if target is None:
            raise ValueError("Aucune ligne de niveau exploitable pour corriger le statut.")
        target.value = "Public" if normalized == "PUBLIC" else "Privé"
        workbook.save(output)
        return {"sheet": worksheet.title, "cell": target.coordinate, "status": normalized}
    finally:
        workbook.close()
