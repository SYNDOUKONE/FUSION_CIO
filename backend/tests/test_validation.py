from __future__ import annotations

import asyncio
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook

from app.api.schemas import AssistRequest
from app.models import Anomaly, EstablishmentData
from app.services.ai_assistant import AIAssistant
from app.services.data_validator import can_fuse, validate_establishments
from app.services.file_corrector import correct_status_in_copy
from app.services.workbook_detector import is_cio_reference_workbook


def test_missing_status_cannot_be_resolved_without_a_correction():
    item = EstablishmentData(file_id="file-1", filename="ecole.xlsx", name="École test")
    anomalies = validate_establishments([item])
    missing = next(anomaly for anomaly in anomalies if anomaly.code == "MISSING_STATUS")
    assert missing.blocking
    assert not can_fuse(validate_establishments([item], {missing.id: True}))

    item.status = "PRIVÉ"
    assert can_fuse(validate_establishments([item], {missing.id: True}))


def test_missing_establishment_cannot_be_resolved_without_a_name():
    item = EstablishmentData(file_id="file-2", filename="CSP.xlsx", name="", status="PUBLIC")
    anomalies = validate_establishments([item])
    missing = next(anomaly for anomaly in anomalies if anomaly.code == "MISSING_ESTABLISHMENT")
    assert missing.blocking
    assert not can_fuse(validate_establishments([item], {missing.id: True}))

    item.name = "Collège test"
    assert can_fuse(validate_establishments([item], {missing.id: True}))


def test_empty_assist_request_is_accepted():
    assert AssistRequest(anomalies=[]).anomalies == []


def test_status_correction_preserves_original_and_updates_merged_copy(tmp_path: Path):
    source = tmp_path / "source.xlsx"
    output = tmp_path / "copy.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Etab Rendement au général"
    worksheet["A5"] = "DRENA"
    worksheet["B5"] = "Etablissement"
    worksheet["C5"] = "Statut (Public/Privé)"
    worksheet["D5"] = "NIVEAU"
    worksheet["E5"] = "Effectif total inscrit"
    worksheet["E6"] = "Filles"
    worksheet["A7"] = "YAMOUSSOUKRO"
    worksheet["B7"] = "COLLEGE PRIVE TEST"
    worksheet["D7"] = "6ème"
    worksheet["E7"] = 10
    worksheet.merge_cells("C7:C8")
    worksheet["D8"] = "5ème"
    workbook.save(source)
    workbook.close()
    original = source.read_bytes()

    correction = correct_status_in_copy(source, output, "PRIVÉ")

    assert source.read_bytes() == original
    assert correction["cell"] == "C7"
    corrected = load_workbook(output, data_only=False)
    assert corrected["Etab Rendement au général"]["C7"].value == "Privé"
    corrected.close()


def test_gemini_status_correction_is_constrained(monkeypatch):
    anomaly = Anomaly(
        id="anomaly-1",
        code="MISSING_STATUS",
        severity="error",
        message="Statut absent",
        suggestion="Corriger le statut",
        establishment="COLLEGE PRIVE TEST",
        blocking=True,
    )
    response_body = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                [
                                    {
                                        "anomaly_id": anomaly.id,
                                        "explanation": "Le nom indique un établissement privé.",
                                        "recommended_action": "Corriger le statut.",
                                        "correction": {"field": "status", "value": "Privé"},
                                    }
                                ]
                            )
                        }
                    ]
                }
            }
        ]
    }

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return response_body

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("app.services.ai_assistant.httpx.AsyncClient", FakeClient)
    result = asyncio.run(AIAssistant(api_key="test-key", model="test-model").assist([anomaly]))

    assert result["ai_enabled"] is True
    assert result["assistance"][0]["correction"] == {"field": "status", "value": "PRIVÉ"}


def test_cio_reference_workbook_is_detected_by_its_sheets(tmp_path: Path):
    reference = tmp_path / "reference.xlsx"
    workbook = Workbook()
    workbook.active.title = "CIO Rendement gl ts nivx confo"
    workbook.create_sheet("CIO Moy par discipline Cycle 1")
    workbook.save(reference)
    workbook.close()

    source = tmp_path / "source.xlsx"
    workbook = Workbook()
    workbook.active.title = "Etab Rendement au général"
    workbook.save(source)
    workbook.close()

    assert is_cio_reference_workbook(reference) is True
    assert is_cio_reference_workbook(source) is False
