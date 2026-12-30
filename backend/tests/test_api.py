from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.dependencies import get_storage
from app.main import app
from app.services.storage import Storage

pytestmark = pytest.mark.skipif(
    not os.getenv("CIO_TEST_FILES_DIR"),
    reason="Définir CIO_TEST_FILES_DIR pour tester avec les classeurs réels.",
)


def test_forced_year_keeps_all_establishments(tmp_path: Path):
    root = Path(os.environ["CIO_TEST_FILES_DIR"])
    source_paths = [path for path in sorted(root.rglob("*.xlsx")) if not path.name.startswith("TRIMESTRE")]
    template = next(root.rglob("TRIMESTRE*.xlsx"))
    storage = Storage(tmp_path / "data")
    app.dependency_overrides[get_storage] = lambda: storage
    client = TestClient(app)
    try:
        with source_paths[0].open("rb") as first, source_paths[1].open("rb") as second:
            response = client.post(
                "/api/files/upload",
                files=[
                    ("files", (source_paths[0].name, first, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
                    ("files", (source_paths[1].name, second, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
                ],
                data={"role": "source"},
            )
        assert response.status_code == 200
        file_ids = [item["id"] for item in response.json()]
        with template.open("rb") as handle:
            response = client.post(
                "/api/files/upload",
                files=[("files", (template.name, handle, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))],
                data={"role": "template"},
            )
        template_id = response.json()[0]["id"]
        assert client.post("/api/files/analyze", json={"file_ids": file_ids}).status_code == 200

        correction_file = storage.get_file(file_ids[0])
        correction_path = Path(correction_file["path"])
        expected_status = correction_file["analysis"]["establishment"]["status"]
        workbook = load_workbook(correction_path)
        worksheet = workbook["Etab Rendement au général"]
        worksheet["C7"] = None
        workbook.save(correction_path)
        workbook.close()
        reanalysis = client.post("/api/files/analyze", json={"file_ids": file_ids})
        assert reanalysis.status_code == 200, reanalysis.text
        assert reanalysis.json()[0]["establishment"]["status"] == ""
        original_content = correction_path.read_bytes()
        correction_response = client.post(
            f"/api/files/file/{file_ids[0]}/correct-status",
            json={"status": expected_status, "confirm": True},
        )
        assert correction_response.status_code == 200, correction_response.text
        assert correction_path.read_bytes() == original_content
        assert correction_response.json()["analysis"]["establishment"]["status"] == expected_status

        validation = client.post(
            "/api/fusion/validate",
            json={"file_ids": file_ids, "target_year": "2026-2027"},
        ).json()
        assert validation["target_year"] == "2026-2027"
        assert validation["excluded_establishments"] == []
        assert validation["year_forced"] is True
        assert any("PEPINIERE" in item["establishment"] for item in validation["anomalies"])
        assert not any(item["code"] == "YEAR_MISMATCH" and item["blocking"] and not item["resolved"] for item in validation["anomalies"])
        resolutions = {item["id"]: True for item in validation["anomalies"] if item["blocking"]}
        assert resolutions

        response = client.post(
            "/api/fusion/generate",
            json={
                "file_ids": file_ids,
                "template_file_id": template_id,
                "target_year": "2026-2027",
                "trimestre": 1,
                "resolutions": resolutions,
            },
        )
        assert response.status_code == 200, response.text
        assert response.json()["summary"]["excluded_establishments"] == []
        assert response.json()["summary"]["establishments"] == 2
        assert response.json()["summary"]["year_forced"] is True

        preview_response = client.post(
            "/api/fusion/generate",
            json={
                "file_ids": file_ids,
                "template_file_id": template_id,
                "target_year": "2026-2027",
                "trimestre": 1,
                "resolutions": resolutions,
                "preview": True,
            },
        )
        assert preview_response.status_code == 200, preview_response.text
        preview = preview_response.json()
        assert preview["status"] == "preview"
        assert preview["filename"].startswith("APERCU_")
        history = client.get("/api/fusion/history").json()
        assert all(item["id"] != preview["id"] for item in history)
        snapshot_response = client.get(
            f"/api/fusion/{preview['id']}/snapshot",
            params={"sheet": "CIO Rendement niveau 6ème"},
        )
        assert snapshot_response.status_code == 200, snapshot_response.text
        snapshot = snapshot_response.json()
        assert snapshot["sheetOrder"] == ["sheet_0"]
        assert snapshot["styles"]
        assert snapshot["sheets"]["sheet_0"]["cellData"]
        assert snapshot["sheets"]["sheet_0"]["mergeData"]
        empty_assist = client.post("/api/validation/assist", json={"anomalies": []})
        assert empty_assist.status_code == 200, empty_assist.text
    finally:
        app.dependency_overrides.clear()


def test_analyze_applies_selected_status_and_name(tmp_path: Path):
    root = Path(os.environ["CIO_TEST_FILES_DIR"])
    source_path = sorted(path for path in root.rglob("*.xlsx") if not path.name.startswith("TRIMESTRE"))[0]
    storage = Storage(tmp_path / "data")
    app.dependency_overrides[get_storage] = lambda: storage
    client = TestClient(app)
    try:
        with source_path.open("rb") as handle:
            response = client.post(
                "/api/files/upload",
                files=[("files", (source_path.name, handle, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))],
                data={"role": "source"},
            )
        assert response.status_code == 200, response.text
        file_id = response.json()[0]["id"]
        initial = client.post("/api/files/analyze", json={"file_ids": [file_id]}).json()[0]
        expected_status = initial["establishment"]["status"]
        assert expected_status in {"PUBLIC", "PRIVÉ"}

        stored_path = Path(storage.get_file(file_id)["path"])
        workbook = load_workbook(stored_path)
        worksheet = workbook["Etab Rendement au général"]
        worksheet["B7"] = None
        worksheet["C7"] = None
        workbook.save(stored_path)
        workbook.close()
        original_content = stored_path.read_bytes()

        missing = client.post("/api/files/analyze", json={"file_ids": [file_id]}).json()[0]
        assert missing["status_required"] is True
        assert missing["name_required"] is True

        response = client.post(
            "/api/files/analyze",
            json={
                "file_ids": [file_id],
                "statuses": {file_id: expected_status},
                "establishment_names": {file_id: "Collège test"},
            },
        )
        assert response.status_code == 200, response.text
        corrected = response.json()[0]
        assert corrected["establishment"]["status"] == expected_status
        assert corrected["establishment"]["name"] == "Collège test"
        assert corrected["status_required"] is False
        assert corrected["name_required"] is False
        assert stored_path.read_bytes() == original_content
        assert storage.get_file(file_id)["path"] != str(stored_path)
    finally:
        app.dependency_overrides.clear()


def test_fusion_reference_is_reclassified_instead_of_analyzed(tmp_path: Path):
    root = Path(os.environ["CIO_TEST_FILES_DIR"])
    template = next(root.rglob("TRIMESTRE*.xlsx"))
    storage = Storage(tmp_path / "data")
    app.dependency_overrides[get_storage] = lambda: storage
    client = TestClient(app)
    try:
        with template.open("rb") as handle:
            response = client.post(
                "/api/files/upload",
                files=[("files", (template.name, handle, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))],
                data={"role": "source"},
            )
        assert response.status_code == 200, response.text
        file_id = response.json()[0]["id"]
        assert response.json()[0]["role"] == "template"

        storage.update_file(file_id, role="source")
        response = client.post("/api/files/analyze", json={"file_ids": [file_id]})
        assert response.status_code == 200, response.text
        assert response.json() == []
        assert storage.get_file(file_id)["role"] == "template"

        listed = client.get("/api/files").json()
        listed_file = next(item for item in listed if item["id"] == file_id)
        assert listed_file["role"] == "template"
        assert listed_file["analysis"] is None
    finally:
        app.dependency_overrides.clear()
