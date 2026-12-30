from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from ..utils.normalization import normalize_text

REFERENCE_MARKERS = {
    normalize_text("CIO Rendement gl ts nivx confo"),
    normalize_text("CIO Moy par discipline Cycle 1"),
    normalize_text("CIO Moy par discipline Cycle"),
}


def is_cio_reference_workbook(path: str | Path) -> bool:
    try:
        workbook = load_workbook(path, read_only=True, data_only=False)
    except Exception:
        return False
    try:
        sheet_names = {normalize_text(name) for name in workbook.sheetnames}
        return len(sheet_names & REFERENCE_MARKERS) >= 2
    finally:
        workbook.close()
