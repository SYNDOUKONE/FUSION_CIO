from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..dependencies import get_storage
from ..models import AnalysisResult, EstablishmentData
from ..services.excel_reader import ExcelReader
from ..services.file_corrector import VALID_STATUSES, correct_metadata_in_copy, correct_status_in_copy
from ..services.storage import Storage
from ..services.workbook_detector import is_cio_reference_workbook
from ..utils.constants import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from ..utils.normalization import normalize_status, normalize_text
from .common import load_establishments, reclassify_reference_file
from .schemas import AnalyzeRequest, FileIdsRequest, StatusCorrectionRequest

router = APIRouter(prefix="/api/files", tags=["files"])


def _analysis_result(file_id: str, filename: str, establishment: EstablishmentData) -> AnalysisResult:
    return AnalysisResult(
        file_id=file_id,
        filename=filename,
        establishment=establishment,
        detected={
            "school_year": establishment.school_year,
            "trimester": establishment.trimester,
            "levels": len(establishment.levels),
            "disciplines": len(establishment.disciplines),
            "sheet_names": establishment.sheet_names,
        },
    )


def _corrected_path(storage: Storage, file: dict) -> Path:
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(file["filename"]).name)
    return storage.upload_dir / f"{uuid4().hex}_corrected_{safe_name}"


def _store_corrected_analysis(
    storage: Storage,
    file: dict,
    output_path: Path,
) -> tuple[EstablishmentData, AnalysisResult]:
    establishment = ExcelReader(output_path, file["id"], file["filename"]).read()
    result = _analysis_result(file["id"], file["filename"], establishment)
    storage.update_file(
        file["id"],
        path=str(output_path),
        size=output_path.stat().st_size,
        sha256=hashlib.sha256(output_path.read_bytes()).hexdigest(),
        status="analyzed",
        analysis=result.to_dict(),
    )
    return establishment, result


@router.post("/upload")
async def upload_files(
    files: list[UploadFile] = File(...),
    role: str = Form("source"),
    storage: Storage = Depends(get_storage),
):
    if role not in {"source", "template"}:
        raise HTTPException(status_code=400, detail="Rôle de fichier invalide.")
    uploaded = []
    for file in files:
        filename = Path(file.filename or "").name
        extension = Path(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Format non accepté pour {filename} : utilisez .xlsx")
        content = await file.read(MAX_FILE_SIZE + 1)
        if not content:
            raise HTTPException(status_code=400, detail=f"Fichier vide : {filename}")
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail=f"Fichier trop volumineux (20 Mo maximum) : {filename}")
        digest = hashlib.sha256(content).hexdigest()
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", filename)
        path = storage.upload_dir / f"{uuid4().hex}_{safe_name}"
        path.write_bytes(content)
        file_role = "template" if role == "source" and is_cio_reference_workbook(path) else role
        metadata = storage.add_file(filename, file_role, len(content), digest, path)
        uploaded.append(metadata)
    return uploaded


@router.get("")
def list_files(role: str | None = None, storage: Storage = Depends(get_storage)):
    result = []
    for file in storage.list_files(role):
        if reclassify_reference_file(storage, file) and role == "source":
            continue
        result.append(file)
    return result


@router.get("/file/{file_id}")
def get_file(file_id: str, storage: Storage = Depends(get_storage)):
    file = storage.get_file(file_id)
    if not file:
        raise HTTPException(status_code=404, detail="Fichier introuvable.")
    return file


@router.delete("/file/{file_id}")
def delete_file(file_id: str, storage: Storage = Depends(get_storage)):
    if not storage.delete_file(file_id):
        raise HTTPException(status_code=404, detail="Fichier introuvable.")
    return {"deleted": file_id}


@router.post("/file/{file_id}/correct-status")
def correct_file_status(
    file_id: str,
    payload: StatusCorrectionRequest,
    storage: Storage = Depends(get_storage),
):
    if not payload.confirm:
        raise HTTPException(status_code=400, detail="Approbation requise pour modifier une copie du fichier.")
    file = storage.get_file(file_id)
    if not file or file["role"] != "source":
        raise HTTPException(status_code=404, detail="Fichier source introuvable.")
    output_path = _corrected_path(storage, file)
    try:
        correction = correct_status_in_copy(file["path"], output_path, payload.status)
        _, result = _store_corrected_analysis(storage, file, output_path)
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Impossible de corriger le fichier : {exc}") from exc
    return {
        "file": storage.get_file(file_id),
        "analysis": result.to_dict(),
        "correction": correction,
        "original_preserved": True,
    }


@router.post("/analyze")
def analyze_files(payload: AnalyzeRequest, storage: Storage = Depends(get_storage)):
    allowed_file_ids = set(payload.file_ids)
    supplied_file_ids = set(payload.statuses) | set(payload.establishment_names)
    if not supplied_file_ids <= allowed_file_ids:
        raise HTTPException(status_code=400, detail="Une correction concerne un fichier non sélectionné.")
    for file_id, status in payload.statuses.items():
        if normalize_status(status) not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Statut Public/Privé invalide pour {file_id}.")
    for file_id, name in payload.establishment_names.items():
        if not name.strip():
            raise HTTPException(status_code=400, detail=f"Le nom de l’établissement est vide pour {file_id}.")

    establishments = load_establishments(storage, payload.file_ids, refresh=True)
    results = []
    for item in establishments:
        file = storage.get_file(item.file_id)
        selected_status = payload.statuses.get(item.file_id)
        selected_name = payload.establishment_names.get(item.file_id)
        correct_status = selected_status is not None and normalize_status(selected_status) != normalize_status(item.status)
        correct_name = selected_name is not None and selected_name.strip() != item.name
        correction = None
        if correct_status or correct_name:
            output_path = _corrected_path(storage, file)
            try:
                correction = correct_metadata_in_copy(
                    file["path"],
                    output_path,
                    status=selected_status if correct_status else None,
                    establishment_name=selected_name.strip() if correct_name else None,
                )
                item, _ = _store_corrected_analysis(storage, file, output_path)
            except Exception as exc:
                output_path.unlink(missing_ok=True)
                raise HTTPException(status_code=400, detail=f"Impossible de corriger {file['filename']} : {exc}") from exc
        results.append(
            {
                "file_id": item.file_id,
                "filename": item.filename,
                "establishment": item.to_dict(),
                "detected": _analysis_result(item.file_id, item.filename, item).detected,
                "status_required": normalize_status(item.status) not in VALID_STATUSES,
                "name_required": not normalize_text(item.name),
                "correction": correction,
            }
        )
    return results


@router.get("/analysis")
def list_analysis(storage: Storage = Depends(get_storage)):
    result = []
    for file in storage.list_files("source"):
        if reclassify_reference_file(storage, file):
            continue
        if file.get("analysis"):
            result.append(file["analysis"])
    return result
