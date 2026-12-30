from __future__ import annotations

from fastapi import HTTPException

from ..models import AnalysisResult, EstablishmentData
from ..services.excel_reader import ExcelReader
from ..services.storage import Storage
from ..services.workbook_detector import is_cio_reference_workbook


def reclassify_reference_file(storage: Storage, file: dict) -> bool:
    if file["role"] != "source" or not is_cio_reference_workbook(file["path"]):
        return False
    storage.update_file(file["id"], role="template", status="uploaded", analysis=None)
    file["role"] = "template"
    file["status"] = "uploaded"
    file["analysis"] = None
    return True


def load_establishments(storage: Storage, file_ids: list[str], refresh: bool = False) -> list[EstablishmentData]:
    establishments = []
    for file_id in file_ids:
        file = storage.get_file(file_id)
        if not file:
            raise HTTPException(status_code=404, detail=f"Fichier source introuvable : {file_id}")
        if reclassify_reference_file(storage, file):
            continue
        if file["role"] != "source":
            if is_cio_reference_workbook(file["path"]):
                continue
            raise HTTPException(status_code=404, detail=f"Fichier source introuvable : {file_id}")
        if file.get("analysis") and not refresh:
            analysis = file["analysis"]
            establishments.append(EstablishmentData.from_dict(analysis["establishment"]))
            continue
        try:
            establishment = ExcelReader(file["path"], file_id, file["filename"]).read()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Impossible d’analyser {file['filename']} : {exc}") from exc
        result = AnalysisResult(
            file_id=file_id,
            filename=file["filename"],
            establishment=establishment,
            detected={
                "school_year": establishment.school_year,
                "trimester": establishment.trimester,
                "levels": len(establishment.levels),
                "disciplines": len(establishment.disciplines),
                "sheet_names": establishment.sheet_names,
            },
        )
        storage.update_file(file_id, status="analyzed", analysis=result.to_dict())
        establishments.append(establishment)
    return establishments
