from __future__ import annotations

from fastapi import APIRouter, Depends

from ..dependencies import get_ai_assistant, get_storage
from ..models import Anomaly
from ..services.ai_assistant import AIAssistant
from ..services.data_validator import anomaly_summary, can_fuse, validate_establishments
from ..services.storage import Storage
from .common import load_establishments
from .schemas import AssistRequest, ValidateRequest

router = APIRouter(prefix="/api", tags=["validation"])


@router.post("/fusion/validate")
def validate_fusion(payload: ValidateRequest, storage: Storage = Depends(get_storage)):
    establishments = load_establishments(storage, payload.file_ids)
    anomalies = validate_establishments(establishments, payload.resolutions)
    allowed = can_fuse(anomalies)
    validation_id = storage.save_validation(
        payload.file_ids,
        [item.to_dict() for item in anomalies],
        allowed,
    )
    years = sorted({item.school_year for item in establishments if item.school_year})
    return {
        "validation_id": validation_id,
        "anomalies": [item.to_dict() for item in anomalies],
        "summary": anomaly_summary(anomalies),
        "can_fuse": allowed,
        "detected_years": years,
        "detected_trimesters": sorted({item.trimester for item in establishments if item.trimester is not None}),
    }


@router.post("/validation/assist")
async def assist_validation(payload: AssistRequest, assistant: AIAssistant = Depends(get_ai_assistant)):
    anomalies = [Anomaly(**item.model_dump()) for item in payload.anomalies]
    return await assistant.assist(anomalies)
