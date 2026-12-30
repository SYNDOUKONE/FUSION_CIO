from __future__ import annotations

from pydantic import BaseModel, Field


class FileIdsRequest(BaseModel):
    file_ids: list[str] = Field(min_length=1)


class ValidateRequest(FileIdsRequest):
    target_year: str | None = None
    trimestre: int | None = Field(default=None, ge=1, le=4)
    resolutions: dict[str, bool] = {}


class GenerateRequest(ValidateRequest):
    template_file_id: str | None = None
    preview: bool = False


class AnalyzeRequest(FileIdsRequest):
    statuses: dict[str, str] = {}
    establishment_names: dict[str, str] = {}


class AnomalyInput(BaseModel):
    id: str
    code: str = ""
    severity: str = "warning"
    message: str
    suggestion: str = ""
    file_id: str = ""
    establishment: str = ""
    level: str = ""
    discipline: str = ""
    field: str = ""
    blocking: bool = False
    resolved: bool = False


class AssistRequest(BaseModel):
    anomalies: list[AnomalyInput] = Field(default_factory=list, max_length=10)


class StatusCorrectionRequest(BaseModel):
    status: str
    confirm: bool = False
