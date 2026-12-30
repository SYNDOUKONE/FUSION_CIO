from __future__ import annotations

from fastapi import HTTPException

from ..models import AnalysisResult, EstablishmentData
from ..services.excel_reader import ExcelReader
from ..services.storage import Storage


def load_establishments(storage: Storage, file_ids: list[str], refresh: bool = False) -> list[EstablishmentData]:
    establishments = []
    for file_id in file_ids:
        file = storage.get_file(file_id)
        if not file or file["role"] != "source":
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
