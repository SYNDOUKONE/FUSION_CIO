from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..dependencies import get_storage
from ..services.excel_reader import ExcelReader
from ..services.storage import Storage
from ..utils.constants import ALLOWED_EXTENSIONS, MAX_FILE_SIZE
from .common import load_establishments
from .schemas import FileIdsRequest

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


@router.post("/analyze")
def analyze_files(payload: FileIdsRequest, storage: Storage = Depends(get_storage)):
    establishments = load_establishments(storage, payload.file_ids)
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
