from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Anomaly:
    id: str
    code: str
    severity: str
    message: str
    suggestion: str
    file_id: str = ""
    establishment: str = ""
    level: str = ""
    discipline: str = ""
    field: str = ""
    blocking: bool = False
    resolved: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "suggestion": self.suggestion,
            "file_id": self.file_id,
            "establishment": self.establishment,
            "level": self.level,
            "discipline": self.discipline,
            "field": self.field,
            "blocking": self.blocking,
            "resolved": self.resolved,
        }


@dataclass
class RendementRecord:
    level: str
    values: dict[str, float | int | None] = field(default_factory=dict)
    source_row: int = 0


@dataclass
class DisciplineRecord:
    level: str
    genre: str
    subjects: dict[str, dict[str, float | int | None]] = field(default_factory=dict)
    source_row: int = 0


@dataclass
class EstablishmentData:
    file_id: str
    filename: str
    drena: str = ""
    name: str = ""
    establishment_key: str = ""
    status: str = ""
    school_year: str = ""
    trimester: int | None = None
    levels: dict[str, RendementRecord] = field(default_factory=dict)
    disciplines: list[DisciplineRecord] = field(default_factory=list)
    sheet_names: list[str] = field(default_factory=list)
    mapped_columns: dict[str, str] = field(default_factory=dict)
    anomalies: list[Anomaly] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_id": self.file_id,
            "filename": self.filename,
            "drena": self.drena,
            "name": self.name,
            "establishment_key": self.establishment_key,
            "status": self.status,
            "school_year": self.school_year,
            "trimester": self.trimester,
            "levels": {
                level: {"source_row": record.source_row, "values": record.values}
                for level, record in self.levels.items()
            },
            "disciplines": [
                {
                    "level": record.level,
                    "genre": record.genre,
                    "source_row": record.source_row,
                    "subjects": record.subjects,
                }
                for record in self.disciplines
            ],
            "sheet_names": self.sheet_names,
            "mapped_columns": self.mapped_columns,
            "anomalies": [anomaly.to_dict() for anomaly in self.anomalies],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EstablishmentData":
        return cls(
            file_id=data["file_id"],
            filename=data["filename"],
            drena=data.get("drena", ""),
            name=data.get("name", ""),
            establishment_key=data.get("establishment_key", ""),
            status=data.get("status", ""),
            school_year=data.get("school_year", ""),
            trimester=data.get("trimester"),
            levels={
                level: RendementRecord(
                    level=level,
                    source_row=record.get("source_row", 0),
                    values=record.get("values", {}),
                )
                for level, record in data.get("levels", {}).items()
            },
            disciplines=[
                DisciplineRecord(
                    level=record["level"],
                    genre=record["genre"],
                    source_row=record.get("source_row", 0),
                    subjects=record.get("subjects", {}),
                )
                for record in data.get("disciplines", [])
            ],
            sheet_names=data.get("sheet_names", []),
            mapped_columns=data.get("mapped_columns", {}),
            anomalies=[Anomaly(**item) for item in data.get("anomalies", [])],
        )


@dataclass
class AnalysisResult:
    file_id: str
    filename: str
    establishment: EstablishmentData
    detected: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_id": self.file_id,
            "filename": self.filename,
            "establishment": self.establishment.to_dict(),
            "detected": self.detected,
        }
