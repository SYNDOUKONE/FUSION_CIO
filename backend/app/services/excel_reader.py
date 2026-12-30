from __future__ import annotations

import warnings
from pathlib import Path
from uuid import uuid4

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string

from ..models import Anomaly, DisciplineRecord, EstablishmentData, RendementRecord
from ..utils.constants import DETAIL_LEVELS, REQUIRED_SOURCE_SHEETS
from ..utils.normalization import (
    add_present,
    as_number,
    normalize_establishment,
    normalize_level,
    normalize_status,
    normalize_text,
    parse_school_year,
    parse_trimester,
    subtract_present,
)
from .column_mapper import build_merged_map, map_discipline_columns, map_rendement_columns, merged_value


class ExcelReader:
    def __init__(self, path: str | Path, file_id: str, filename: str | None = None):
        self.path = Path(path)
        self.file_id = file_id
        self.filename = filename or self.path.name

    def _anomaly(
        self,
        code: str,
        message: str,
        suggestion: str,
        *,
        blocking: bool = False,
        severity: str = "warning",
        level: str = "",
        field: str = "",
    ) -> Anomaly:
        return Anomaly(
            id=uuid4().hex,
            code=code,
            severity=severity,
            message=message,
            suggestion=suggestion,
            file_id=self.file_id,
            establishment="",
            level=level,
            field=field,
            blocking=blocking,
        )

    def read(self) -> EstablishmentData:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            values_wb = load_workbook(self.path, data_only=True, read_only=False)
            formulas_wb = load_workbook(self.path, data_only=False, read_only=False)
        result = EstablishmentData(file_id=self.file_id, filename=self.filename, sheet_names=values_wb.sheetnames)
        normalized_sheets = {normalize_text(name): name for name in values_wb.sheetnames}
        for required in REQUIRED_SOURCE_SHEETS:
            if normalize_text(required) not in normalized_sheets:
                result.anomalies.append(
                    self._anomaly(
                        "MISSING_SHEET",
                        f"Feuille obligatoire absente : {required}",
                        "Ajoutez la feuille dans le fichier de l’établissement ou importez le bon classeur.",
                        blocking=True,
                        severity="error",
                    )
                )

        rendement_name = normalized_sheets.get(normalize_text(REQUIRED_SOURCE_SHEETS[0]))
        discipline_name = normalized_sheets.get(normalize_text(REQUIRED_SOURCE_SHEETS[1]))
        if rendement_name:
            self._read_rendement(values_wb[rendement_name], formulas_wb[rendement_name], result)
        if discipline_name and result.name:
            self._read_disciplines(values_wb[discipline_name], result)

        if not result.school_year:
            result.school_year = parse_school_year(self.filename) or ""
        if not result.school_year:
            result.anomalies.append(
                self._anomaly(
                    "MISSING_SCHOOL_YEAR",
                    "Année scolaire non détectée.",
                    "Renseignez l’année dans le titre du classeur ou dans le nom du fichier.",
                    blocking=True,
                    severity="error",
                )
            )
        if result.trimester is None:
            result.trimester = parse_trimester(self.filename)
        if not result.name:
            result.anomalies.append(
                self._anomaly(
                    "MISSING_ESTABLISHMENT",
                    "Nom de l’établissement non détecté.",
                    "Vérifiez la cellule Etablissement de la feuille de rendement.",
                    blocking=True,
                    severity="error",
                )
            )
        else:
            result.establishment_key = normalize_establishment(result.name)
        if not result.levels:
            result.anomalies.append(
                self._anomaly(
                    "NO_LEVEL_DATA",
                    "Aucune ligne de niveau exploitable dans le rendement général.",
                    "Vérifiez les intitulés des niveaux et les en-têtes du tableau.",
                    blocking=True,
                    severity="error",
                )
            )
        values_wb.close()
        formulas_wb.close()
        return result

    def _read_rendement(self, ws, formula_ws, result: EstablishmentData) -> None:
        mapping, metadata, errors = map_rendement_columns(ws)
        result.mapped_columns = mapping
        for error in errors:
            result.anomalies.append(
                self._anomaly(
                    "COLUMN_MAPPING",
                    error,
                    "Corrigez l’intitulé de la colonne ou validez manuellement la correspondance.",
                    blocking=True,
                    severity="error",
                )
            )
        merged = build_merged_map(ws)
        level_col = metadata.get("level_col", 4)
        establishment_col = metadata.get("establishment_col", 2)
        status_col = metadata.get("status_col", 3)
        drena_col = metadata.get("drena_col", 1)
        data_start = metadata.get("data_start", 7)

        for row in range(1, min(ws.max_row, 20) + 1):
            for column in range(1, ws.max_column + 1):
                value = ws.cell(row, column).value
                year = parse_school_year(value)
                if year:
                    if result.school_year and result.school_year != year:
                        result.anomalies.append(
                            self._anomaly(
                                "MULTIPLE_SCHOOL_YEARS",
                                f"Plusieurs années scolaires détectées : {result.school_year} et {year}.",
                                "Choisissez une seule année scolaire avant la fusion.",
                                blocking=True,
                                severity="error",
                            )
                        )
                    result.school_year = result.school_year or year
                trimester = parse_trimester(value)
                if trimester:
                    result.trimester = result.trimester or trimester

        current_drena = ""
        current_establishment = ""
        current_status = ""
        for row in range(data_start, ws.max_row + 1):
            level = normalize_level(ws.cell(row, level_col).value)
            drena = str(merged_value(ws, row, drena_col, merged) or current_drena or "").strip()
            establishment = str(merged_value(ws, row, establishment_col, merged) or current_establishment or "").strip()
            status = normalize_status(merged_value(ws, row, status_col, merged) or current_status)
            if drena:
                current_drena = drena
            if establishment:
                current_establishment = establishment
            if status in {"PUBLIC", "PRIVÉ"}:
                current_status = status
            elif not current_status:
                current_status = status
            if not level:
                continue
            if level not in DETAIL_LEVELS:
                continue
            if not result.drena:
                result.drena = drena
            if not result.name and establishment:
                result.name = establishment
            if status in {"PUBLIC", "PRIVÉ"} and (
                not result.status or normalize_status(result.status) not in {"PUBLIC", "PRIVÉ"}
            ):
                result.status = status
            values: dict[str, float | int | None] = {}
            for field, column_letter in mapping.items():
                column = ws[column_letter + "1"].column
                raw = ws.cell(row, column).value
                formula_value = formula_ws.cell(row, column).value
                if isinstance(raw, str) and raw.startswith("#"):
                    result.anomalies.append(
                        self._anomaly(
                            "EXCEL_ERROR",
                            f"Erreur Excel {raw} en {column_letter}{row}.",
                            "Corrigez la formule ou la valeur source avant la fusion.",
                            blocking=True,
                            severity="error",
                            level=level,
                            field=field,
                        )
                    )
                    values[field] = None
                    continue
                if isinstance(formula_value, str) and formula_value.startswith("="):
                    values[field] = None
                else:
                    values[field] = as_number(raw)
            for field in [
                "enrolled_total",
                "ranked_total",
                "unranked_girls",
                "unranked_boys",
                "unranked_total",
                "mgt10_total",
                "band850_total",
                "below850_total",
            ]:
                if field in mapping:
                    column = column_index_from_string(mapping[field])
                    formula_value = formula_ws.cell(row, column).value
                    values[field] = None if isinstance(formula_value, str) and formula_value.startswith("=") else as_number(ws.cell(row, column).value)
                else:
                    values[field] = None
            values["enrolled_total"] = values["enrolled_total"] if values["enrolled_total"] is not None else add_present(values.get("enrolled_girls"), values.get("enrolled_boys"))
            values["ranked_total"] = values["ranked_total"] if values["ranked_total"] is not None else add_present(values.get("ranked_girls"), values.get("ranked_boys"))
            values["unranked_girls"] = values["unranked_girls"] if values["unranked_girls"] is not None else subtract_present(values.get("enrolled_girls"), values.get("ranked_girls"))
            values["unranked_boys"] = values["unranked_boys"] if values["unranked_boys"] is not None else subtract_present(values.get("enrolled_boys"), values.get("ranked_boys"))
            values["unranked_total"] = values["unranked_total"] if values["unranked_total"] is not None else add_present(values.get("unranked_girls"), values.get("unranked_boys"))
            values["mgt10_total"] = values["mgt10_total"] if values["mgt10_total"] is not None else add_present(values.get("mgt10_girls"), values.get("mgt10_boys"))
            values["band850_total"] = values["band850_total"] if values["band850_total"] is not None else add_present(values.get("band850_girls"), values.get("band850_boys"))
            values["below850_total"] = values["below850_total"] if values["below850_total"] is not None else add_present(values.get("below850_girls"), values.get("below850_boys"))
            result.levels[level] = RendementRecord(level=level, values=values, source_row=row)

    def _read_disciplines(self, ws, result: EstablishmentData) -> None:
        subjects, metadata, errors = map_discipline_columns(ws)
        for error in errors:
            result.anomalies.append(
                self._anomaly(
                    "DISCIPLINE_MAPPING",
                    error,
                    "Vérifiez les intitulés des disciplines dans la feuille.",
                    blocking=False,
                    severity="warning",
                )
            )
        genre_col = metadata["genre_col"]
        level_col = metadata["level_col"]
        current_level = ""
        for row in range(metadata["data_start"], ws.max_row + 1):
            raw_genre = normalize_text(ws.cell(row, genre_col).value)
            genre = {
                "feminin": "Féminin",
                "masculin": "Masculin",
                "ensemble": "Ensemble",
            }.get(raw_genre, "")
            level_value = normalize_level(ws.cell(row, level_col).value)
            if level_value:
                current_level = level_value
            if not genre or current_level not in DETAIL_LEVELS:
                continue
            record_subjects: dict[str, dict[str, float | int | None]] = {}
            for canonical, columns in subjects.items():
                ranked = as_number(ws.cell(row, columns["ranked"]).value)
                below = as_number(ws.cell(row, columns["below"]).value)
                if ranked is not None or below is not None:
                    record_subjects[canonical] = {"ranked": ranked, "below": below}
            result.disciplines.append(
                DisciplineRecord(
                    level=current_level,
                    genre=genre,
                    subjects=record_subjects,
                    source_row=row,
                )
            )
