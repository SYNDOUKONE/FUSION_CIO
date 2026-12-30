from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from openpyxl import load_workbook

from ..dependencies import get_storage
from ..services.data_validator import anomaly_summary, can_fuse, validate_establishments
from ..services.excel_generator import generate_workbook
from ..services.performance_aggregator import dashboard_stats
from ..services.storage import Storage
from ..services.univer_snapshot import workbook_to_univer_snapshot
from .common import load_establishments
from .schemas import GenerateRequest

router = APIRouter(prefix="/api/fusion", tags=["fusion"])


def _fusion_or_404(storage: Storage, fusion_id: str) -> dict:
    fusion = storage.get_fusion(fusion_id)
    if not fusion:
        raise HTTPException(status_code=404, detail="Fusion introuvable.")
    return fusion


@router.post("/generate")
def generate_fusion(payload: GenerateRequest, storage: Storage = Depends(get_storage)):
    establishments = load_establishments(storage, payload.file_ids)
    years = sorted({item.school_year for item in establishments if item.school_year})
    target_year = payload.target_year or (years[0] if len(years) == 1 else None)
    if not target_year:
        raise HTTPException(status_code=400, detail="Choisissez l’année scolaire cible.")
    selected = establishments
    if not selected:
        raise HTTPException(status_code=400, detail="Aucun établissement pour l’année cible.")
    anomalies = validate_establishments(selected, payload.resolutions)
    if payload.target_year:
        for anomaly in anomalies:
            if anomaly.code == "YEAR_MISMATCH":
                anomaly.resolved = True
    if not can_fuse(anomalies):
        blocking_anomalies = [item for item in anomalies if item.blocking and not item.resolved]
        missing_status_names = sorted({item.establishment for item in blocking_anomalies if item.code == "MISSING_STATUS" and item.establishment})
        filenames = {item.file_id: item.filename for item in selected}
        missing_establishment_files = sorted({item.file_id for item in blocking_anomalies if item.code == "MISSING_ESTABLISHMENT"})
        message = "Des anomalies bloquantes doivent être validées avant la fusion."
        if missing_status_names:
            message += " Statut Public/Privé à corriger pour : " + ", ".join(missing_status_names) + "."
        if missing_establishment_files:
            names = [filenames.get(file_id, file_id) for file_id in missing_establishment_files]
            message += " Nom d’établissement à renseigner pour : " + ", ".join(names) + "."
        raise HTTPException(
            status_code=409,
            detail={
                "message": message,
                "anomalies": [item.to_dict() for item in blocking_anomalies],
            },
        )
    trimestre = payload.trimestre or selected[0].trimester or 1

    if payload.template_file_id:
        template = storage.get_file(payload.template_file_id)
        if not template or template["role"] != "template":
            raise HTTPException(status_code=404, detail="Classeur modèle introuvable.")
        template_path = Path(template["path"])
    else:
        template_path = Path(__file__).resolve().parents[1] / "templates" / "template_fusion.xlsx"
        if not template_path.exists():
            raise HTTPException(status_code=400, detail="Importez le classeur Excel de référence comme modèle.")

    filename = f"{'APERCU_' if payload.preview else ''}TRIMESTRE_{trimestre}_FUSION_CIO_YAMOUSSOUKRO_{target_year.replace('-', '_')}.xlsx"
    output_path = storage.output_dir / f"{uuid4().hex}_{filename}"
    try:
        generate_workbook(template_path, output_path, selected, target_year, trimestre)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Échec de la génération : {exc}") from exc
    summary = dashboard_stats(selected)
    summary["excluded_establishments"] = []
    summary["year_forced"] = bool(payload.target_year)
    summary["preview"] = payload.preview
    summary["anomalies"] = anomaly_summary(anomalies)
    fusion_id = storage.save_fusion(
        target_year,
        trimestre,
        payload.file_ids,
        output_path,
        filename,
        summary,
        status="preview" if payload.preview else "generated",
    )
    return storage.get_fusion(fusion_id)


@router.get("/history")
def fusion_history(storage: Storage = Depends(get_storage)):
    return storage.list_fusions()


@router.get("/{fusion_id}/sheets")
def fusion_sheets(fusion_id: str, storage: Storage = Depends(get_storage)):
    fusion = _fusion_or_404(storage, fusion_id)
    wb = load_workbook(fusion["output_path"], read_only=True, data_only=False)
    sheets = [{"name": ws.title, "rows": ws.max_row, "columns": ws.max_column} for ws in wb.worksheets]
    wb.close()
    return sheets


@router.get("/{fusion_id}/snapshot")
def fusion_snapshot(
    fusion_id: str,
    sheet: str | None = None,
    storage: Storage = Depends(get_storage),
):
    fusion = _fusion_or_404(storage, fusion_id)
    workbook = load_workbook(fusion["output_path"], data_only=False)
    cached_workbook = load_workbook(fusion["output_path"], data_only=True)
    if sheet is None:
        sheet = workbook.sheetnames[0]
    if sheet not in workbook.sheetnames:
        workbook.close()
        cached_workbook.close()
        raise HTTPException(status_code=404, detail="Feuille introuvable.")
    snapshot = workbook_to_univer_snapshot(workbook, cached_workbook, fusion, sheet)
    workbook.close()
    cached_workbook.close()
    return snapshot


@router.get("/{fusion_id}/preview")
def fusion_preview(
    fusion_id: str,
    sheet: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    storage: Storage = Depends(get_storage),
):
    fusion = _fusion_or_404(storage, fusion_id)
    wb = load_workbook(fusion["output_path"], read_only=True, data_only=False)
    if sheet is None:
        sheet = wb.sheetnames[0]
    if sheet not in wb.sheetnames:
        wb.close()
        raise HTTPException(status_code=404, detail="Feuille introuvable.")
    ws = wb[sheet]
    rows = []
    for row in ws.iter_rows(min_row=offset + 1, max_row=min(offset + limit, ws.max_row), values_only=True):
        rows.append(list(row))
    merged = [str(cell_range) for cell_range in ws.merged_cells.ranges] if hasattr(ws, "merged_cells") else []
    result = {
        "sheet": sheet,
        "sheet_names": wb.sheetnames,
        "row_offset": offset,
        "row_count": len(rows),
        "total_rows": ws.max_row,
        "column_count": ws.max_column,
        "rows": rows,
        "merged_ranges": merged,
    }
    wb.close()
    return result


@router.get("/{fusion_id}/download")
def download_fusion(fusion_id: str, storage: Storage = Depends(get_storage)):
    fusion = _fusion_or_404(storage, fusion_id)
    path = Path(fusion["output_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Fichier généré introuvable.")
    return FileResponse(path, filename=fusion["filename"], media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
