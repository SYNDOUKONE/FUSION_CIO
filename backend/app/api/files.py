from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..dependencies import get_storage
from ..models import AnalysisResult
from ..services.excel_reader import ExcelReader
from ..services.file_corrector import correct_status_in_copy
from ..services.storage import Storage
from ..utils.constants import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from .common import load_establishments
from .schemas import FileIdsRequest, StatusCorrectionRequest

router = APIRouter(prefix="/api/files", tags=["files"])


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
        metadata = storage.add_file(filename, role, len(content), digest, path)
        uploaded.append(metadata)
    return uploaded


@router.get("")
def list_files(role: str | None = None, storage: Storage = Depends(get_storage)):
    return storage.list_files(role)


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
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(file["filename"]).name)
    output_path = storage.upload_dir / f"{uuid4().hex}_corrected_{safe_name}"
    try:
        correction = correct_status_in_copy(file["path"], output_path, payload.status)
        establishment = ExcelReader(output_path, file_id, file["filename"]).read()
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
        storage.update_file(
            file_id,
            path=str(output_path),
            size=output_path.stat().st_size,
            sha256=hashlib.sha256(output_path.read_bytes()).hexdigest(),
            status="analyzed",
            analysis=result.to_dict(),
        )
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
def analyze_files(payload: FileIdsRequest, storage: Storage = Depends(get_storage)):
    establishments = load_establishments(storage, payload.file_ids, refresh=True)
    return [
        {
            "file_id": item.file_id,
            "filename": item.filename,
            "establishment": item.to_dict(),
            "detected": {
                "school_year": item.school_year,
                "trimester": item.trimester,
                "levels": len(item.levels),
                "disciplines": len(item.disciplines),
                "sheet_names": item.sheet_names,
            },
        }
        for item in establishments
    ]


@router.get("/analysis")
def list_analysis(storage: Storage = Depends(get_storage)):
    result = []
    for file in storage.list_files("source"):
        if file.get("analysis"):
            result.append(file["analysis"])
    return result
