from __future__ import annotations

import os
from pathlib import Path

import openpyxl
import pytest

from app.services.data_validator import can_fuse, validate_establishments
from app.services.excel_generator import generate_workbook
from app.services.excel_reader import ExcelReader

pytestmark = pytest.mark.skipif(
    not os.getenv("CIO_TEST_FILES_DIR"),
    reason="Définir CIO_TEST_FILES_DIR pour tester avec les classeurs réels.",
)


def test_real_files_analysis_and_generation(tmp_path: Path):
    root = Path(os.environ["CIO_TEST_FILES_DIR"])
    source_paths = [path for path in sorted(root.rglob("*.xlsx")) if not path.name.startswith("TRIMESTRE")]
    template = next(root.rglob("TRIMESTRE*.xlsx"))
    assert len(source_paths) == 2

    pca = next(path for path in source_paths if "PEPINIERE" in path.name.upper())
    adjusted = tmp_path / "pca_2026_2027.xlsx"
    wb = openpyxl.load_workbook(pca)
    ws = wb["Etab Rendement au général"]
    ws["B1"] = str(ws["B1"].value).replace("2025 -2026", "2026-2027").replace("2025-2026", "2026-2027")
    wb.save(adjusted)
    wb.close()
    source_paths[source_paths.index(pca)] = adjusted

    establishments = [ExcelReader(path, f"file-{index}").read() for index, path in enumerate(source_paths)]
    assert {item.name for item in establishments} == {
        "COLLEGE PRIVE L'ETERNEL DE LOLOBO",
        "COLLEGE PRIVE LA PEPINIERE DES CADRES D'AFRIQUE",
    }
    assert all(item.school_year == "2026-2027" for item in establishments)
    assert all(len(item.levels) == 14 for item in establishments)

    anomalies = validate_establishments(establishments)
    resolutions = {item.id: True for item in anomalies if item.blocking}
    assert can_fuse(validate_establishments(establishments, resolutions))

    output = tmp_path / "fusion.xlsx"
    generate_workbook(template, output, establishments, "2026-2027", 1)
    generated = openpyxl.load_workbook(output, data_only=False)
    assert len(generated.sheetnames) == 21
    sheet = generated["CIO Rendement niveau 6ème"]
    names = [sheet.cell(row, 2).value for row in range(53, 139)]
    assert "COLLEGE PRIVE L'ETERNEL DE LOLOBO" in names
    assert "COLLEGE PRIVE LA PEPINIERE DES CADRES D'AFRIQUE" in names
    assert sheet["B53"].value is None
    assert sheet["A53"].value == "PRIVÉ"
    assert sheet["B54"].value == "COLLEGE PRIVE L'ETERNEL DE LOLOBO"
    assert sheet["C54"].value == 90
    assert sheet["C55"].value == 12
    assert str(sheet["E54"].value).startswith("=IF(COUNT")

    global_sheet = generated["CIO Rendement gl ts nivx confo"]
    assert global_sheet["C53"].value is None
    assert global_sheet["A54"].value == "PRIVÉ"
    assert global_sheet["C54"].value == "COLLEGE PRIVE L'ETERNEL DE LOLOBO"
    assert global_sheet["D54"].value == 336
    assert global_sheet["B54"].value == 1
    assert global_sheet["B55"].value == 2
    assert str(global_sheet["F54"].value).startswith("=IF(COUNT(D54:E54)")
    assert "2026-2027" in global_sheet["A1"].value
    generated.close()
