from __future__ import annotations

from fastapi import APIRouter, Depends

from ..dependencies import get_storage
from ..services.data_validator import anomaly_summary, validate_establishments
from ..services.performance_aggregator import aggregate_level, dashboard_stats
from ..utils.constants import DETAIL_LEVELS
from ..utils.normalization import normalize_status, ratio
from ..services.storage import Storage
from .common import load_establishments

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard")
def dashboard(storage: Storage = Depends(get_storage)):
    files = storage.list_files("source")
    analyzed = [file for file in files if file.get("analysis")]
    establishments = load_establishments(storage, [file["id"] for file in analyzed]) if analyzed else []
    anomalies = validate_establishments(establishments) if establishments else []
    fusions = storage.list_fusions()
    status_distribution = [
        {"name": "Public", "value": sum(1 for item in establishments if normalize_status(item.status) == "PUBLIC")},
        {"name": "Privé", "value": sum(1 for item in establishments if normalize_status(item.status) == "PRIVÉ")},
    ]
    level_comparison = []
    for level in DETAIL_LEVELS:
        values = aggregate_level(establishments, level) if establishments else {}
        level_comparison.append({
            "level": level,
            "enrolled": values.get("enrolled_total"),
            "pass_rate": ratio(values.get("mgt10_total"), values.get("ranked_total")),
        })
    return {
        "files_imported": len(files),
        "files_analyzed": len(analyzed),
        "establishments": len(establishments),
        "anomalies": anomaly_summary(anomalies),
        "school_years": sorted({item.school_year for item in establishments if item.school_year}),
        "statistics": dashboard_stats(establishments) if establishments else {},
        "status_distribution": status_distribution,
        "level_comparison": level_comparison,
        "last_fusion": fusions[0] if fusions else None,
    }
