from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import column_index_from_string, get_column_letter

from ..models import EstablishmentData
from ..utils.constants import CYCLE1_LEVELS, CYCLE2_LEVELS, DETAIL_LEVELS, DISCIPLINE_SHEETS, RENDEMENT_SHEETS
from ..utils.normalization import normalize_level, normalize_status, normalize_text
from .column_mapper import build_merged_map, canonical_discipline
from .discipline_aggregator import establishment_discipline
from .performance_aggregator import establishment_summary

RAW_COLUMNS = {
    "enrolled_girls": "C",
    "enrolled_boys": "D",
    "ranked_girls": "F",
    "ranked_boys": "G",
    "mgt10_girls": "L",
    "mgt10_boys": "N",
    "band850_girls": "R",
    "band850_boys": "T",
    "below850_girls": "X",
    "below850_boys": "Z",
}
DERIVED_COLUMNS = ["E", "H", "I", "J", "K", "M", "O", "P", "Q", "S", "U", "V", "W", "Y", "AA", "AB", "AC"]
RAW_TOTAL_COLUMNS = ["C", "D", "F", "G", "L", "N", "R", "T", "X", "Z"]


def _set(ws, row: int, column: str | int, value: Any) -> None:
    cell = ws.cell(row, column) if isinstance(column, int) else ws[f"{column}{row}"]
    if not isinstance(cell, MergedCell):
        cell.value = value


def _clear_row(ws, row: int) -> None:
    for column in range(1, ws.max_column + 1):
        cell = ws.cell(row, column)
        if not isinstance(cell, MergedCell):
            cell.value = None


def _number(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _safe_text(value: Any) -> str:
    text = str(value or "")
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


def _ordinal(value: int) -> str:
    return f"{value}er" if value == 1 else f"{value}ème"


def _shift_column(column: str, offset: int) -> str:
    if not offset:
        return column
    return get_column_letter(column_index_from_string(column) + offset)


def _write_rendement_formulas(ws, row: int, offset: int = 0) -> None:
    c = lambda column: _shift_column(column, offset)
    formulas = {
        "E": f'=IF(COUNT({c("C")}{row}:{c("D")}{row})<2,"",{c("C")}{row}+{c("D")}{row})',
        "H": f'=IF(COUNT({c("F")}{row}:{c("G")}{row})<2,"",{c("F")}{row}+{c("G")}{row})',
        "I": f'=IF(OR({c("C")}{row}="",{c("F")}{row}=""),"",{c("C")}{row}-{c("F")}{row})',
        "J": f'=IF(OR({c("D")}{row}="",{c("G")}{row}=""),"",{c("D")}{row}-{c("G")}{row})',
        "K": f'=IF(COUNT({c("I")}{row}:{c("J")}{row})<2,"",{c("I")}{row}+{c("J")}{row})',
        "M": f'=IFERROR({c("L")}{row}/{c("F")}{row},"")',
        "O": f'=IFERROR({c("N")}{row}/{c("G")}{row},"")',
        "P": f'=IF(COUNT({c("L")}{row},{c("N")}{row})<2,"",{c("L")}{row}+{c("N")}{row})',
        "Q": f'=IFERROR({c("P")}{row}/{c("H")}{row},"")',
        "S": f'=IFERROR({c("R")}{row}/{c("F")}{row},"")',
        "U": f'=IFERROR({c("T")}{row}/{c("G")}{row},"")',
        "V": f'=IF(COUNT({c("R")}{row},{c("T")}{row})<2,"",{c("R")}{row}+{c("T")}{row})',
        "W": f'=IFERROR({c("V")}{row}/{c("H")}{row},"")',
        "Y": f'=IFERROR({c("X")}{row}/{c("F")}{row},"")',
        "AA": f'=IFERROR({c("Z")}{row}/{c("G")}{row},"")',
        "AB": f'=IF(COUNT({c("X")}{row},{c("Z")}{row})<2,"",{c("X")}{row}+{c("Z")}{row})',
        "AC": f'=IFERROR({c("AB")}{row}/{c("H")}{row},"")',
    }
    for column, formula in formulas.items():
        _set(ws, row, c(column), formula)


def _write_rendement_row(
    ws,
    row: int,
    establishment,
    values: dict[str, Any],
    offset: int = 0,
    establishment_column: str = "B",
    number_column: str | None = None,
    number: int | None = None,
) -> None:
    _set(ws, row, "A", establishment.status)
    _set(ws, row, establishment_column, _safe_text(establishment.name))
    if number_column:
        _set(ws, row, number_column, number)
    for field, column in RAW_COLUMNS.items():
        _set(ws, row, _shift_column(column, offset), _number(values.get(field)))
    _write_rendement_formulas(ws, row, offset)
    for column in ["AD", "AE", "AF", "AG", "AH", "AI"]:
        _set(ws, row, _shift_column(column, offset), None)


def _write_rendement_subtotal(ws, row: int, label: str, start: int, end: int, offset: int = 0, establishment_column: str = "B") -> None:
    _set(ws, row, "A", label)
    _set(ws, row, establishment_column, f"=COUNTA({establishment_column}{start}:{establishment_column}{end})")
    for column in RAW_TOTAL_COLUMNS:
        shifted = _shift_column(column, offset)
        _set(ws, row, shifted, f'=IF(COUNT({shifted}{start}:{shifted}{end})=0,"",SUM({shifted}{start}:{shifted}{end}))')
    _write_rendement_formulas(ws, row, offset)
    for column in ["AD", "AE", "AF", "AG", "AH", "AI"]:
        _set(ws, row, _shift_column(column, offset), None)


def _write_rendement_total(ws, row: int, public_row: int, private_row: int, offset: int = 0) -> None:
    _set(ws, row, "A", f"Total DRENA {ws.title and 'YAMOUSSOUKRO'}")
    for column in RAW_TOTAL_COLUMNS:
        shifted = _shift_column(column, offset)
        _set(
            ws,
            row,
            shifted,
            f'=IF(COUNT({shifted}{public_row},{shifted}{private_row})=0,"",SUM({shifted}{public_row},{shifted}{private_row}))',
        )
    _write_rendement_formulas(ws, row, offset)
    for column in ["AD", "AE", "AF", "AG", "AH", "AI"]:
        _set(ws, row, _shift_column(column, offset), None)


def _find_row(ws, needle: str) -> int | None:
    for row in range(1, ws.max_row + 1):
        value = normalize_text(ws.cell(row, 1).value)
        if needle in value:
            return row
    return None


def _levels_for_sheet(sheet_key: str) -> list[str]:
    if sheet_key == "ALL":
        return DETAIL_LEVELS
    if sheet_key == "1er CYCLE":
        return CYCLE1_LEVELS
    if sheet_key == "2nd CYCLE":
        return CYCLE2_LEVELS
    return [sheet_key]


def _establishment_column(ws, sheet_key: str) -> str:
    for row in range(1, min(ws.max_row, 10) + 1):
        for column in range(1, ws.max_column + 1):
            if normalize_text(ws.cell(row, column).value) == "etablissement":
                return get_column_letter(column)
    return "C" if sheet_key == "ALL" else "B"


def _first_data_row(ws, start: int, end: int, establishment_column: str, fallback: int) -> int:
    for row in range(start, end + 1):
        value = ws[f"{establishment_column}{row}"].value
        if value is not None and str(value).strip() and not str(value).startswith("="):
            return row
    return fallback


def _status_row(ws, start: int, end: int, fallback: int) -> int:
    ranges = [
        cell_range
        for cell_range in ws.merged_cells.ranges
        if cell_range.min_col == 1
        and cell_range.max_col == 1
        and cell_range.min_row >= start
        and cell_range.max_row <= end
    ]
    if ranges:
        return min(ranges, key=lambda cell_range: cell_range.min_row).min_row
    return fallback


def _populate_rendement_sheet(ws, establishments: list[EstablishmentData], sheet_key: str) -> None:
    public_subtotal = _find_row(ws, "sous total public")
    private_subtotal = _find_row(ws, "sous total prive")
    total_row = _find_row(ws, "total drena")
    if not public_subtotal or not private_subtotal or not total_row:
        return
    public_start, public_end = 7, public_subtotal - 1
    private_start, private_end = public_subtotal + 1, private_subtotal - 1
    establishment_column = _establishment_column(ws, sheet_key)
    establishment_index = column_index_from_string(establishment_column)
    offset = max(0, establishment_index - 2)
    number_column = get_column_letter(establishment_index - 1) if offset else None
    public_data_start = _first_data_row(ws, public_start, public_end, establishment_column, public_start)
    private_data_start = _first_data_row(ws, private_start, private_end, establishment_column, private_start)
    public_status_row = _status_row(ws, public_start, public_end, public_start)
    private_status_row = _status_row(ws, private_start, private_end, private_start)
    for row in list(range(public_start, public_end + 1)) + list(range(private_start, private_end + 1)):
        _clear_row(ws, row)

    levels = _levels_for_sheet(sheet_key)
    rows = []
    for establishment in establishments:
        if not normalize_text(establishment.name):
            raise ValueError(f"Nom de l’établissement manquant pour {establishment.filename}")
        if normalize_status(establishment.status) not in {"PUBLIC", "PRIVÉ"}:
            raise ValueError(f"Statut Public/Privé manquant pour {establishment.name}")
        if sheet_key in DETAIL_LEVELS and sheet_key not in establishment.levels:
            continue
        values = establishment_summary(establishment, levels)
        if any(value is not None for value in values.values()):
            rows.append((establishment, values))
    public_rows = [item for item in rows if normalize_status(item[0].status) == "PUBLIC"]
    private_rows = [item for item in rows if normalize_status(item[0].status) == "PRIVÉ"]
    public_rows.sort(key=lambda item: item[0].name)
    private_rows.sort(key=lambda item: item[0].name)
    if len(public_rows) > public_end - public_data_start + 1 or len(private_rows) > private_end - private_data_start + 1:
        raise ValueError(f"Le modèle ne contient pas assez de lignes pour {ws.title}")

    for index, (establishment, values) in enumerate(public_rows, start=1):
        _write_rendement_row(
            ws,
            public_data_start + index - 1,
            establishment,
            values,
            offset,
            establishment_column,
            number_column,
            index,
        )
    for index, (establishment, values) in enumerate(private_rows, start=1):
        _write_rendement_row(
            ws,
            private_data_start + index - 1,
            establishment,
            values,
            offset,
            establishment_column,
            number_column,
            index,
        )
    _set(ws, public_status_row, "A", "PUBLIC")
    _set(ws, private_status_row, "A", "PRIVÉ")
    _write_rendement_subtotal(ws, public_subtotal, "Sous-total PUBLIC", public_start, public_end, offset, establishment_column)
    _write_rendement_subtotal(ws, private_subtotal, "Sous-total PRIVE", private_start, private_end, offset, establishment_column)
    _write_rendement_total(ws, total_row, public_subtotal, private_subtotal, offset)


def _discipline_header(ws, header_row: int, genre_col: int) -> dict[str, dict[str, int]]:
    merged = build_merged_map(ws)
    starts: list[tuple[int, str]] = []
    for column in range(genre_col + 1, ws.max_column + 1):
        value = ws.cell(header_row, column).value
        canonical = canonical_discipline(value)
        if canonical:
            starts.append((column, canonical))
    result: dict[str, dict[str, int]] = {}
    for index, (start, canonical) in enumerate(starts):
        end = starts[index + 1][0] - 1 if index + 1 < len(starts) else ws.max_column
        columns: dict[str, int] = {"ranked": start, "below": start + 1, "percent": start + 2}
        for column in range(start, end + 1):
            sub1 = ws.cell(header_row + 1, column).value
            sub2 = ws.cell(header_row + 2, column).value
            if sub1 is None and (column, header_row + 1) in merged:
                sub1 = merged[(column, header_row + 1)]
            if sub2 is None and (column, header_row + 2) in merged:
                sub2 = merged[(column, header_row + 2)]
            combined = normalize_text(f"{sub1 or ''} {sub2 or ''}")
            raw = f"{sub1 or ''} {sub2 or ''}"
            if "effectif classe" in combined:
                columns["ranked"] = column
            elif ("mt1" in combined or "mt 1" in combined) and "%" not in raw:
                columns["below"] = column
            elif "%" in raw or "pourcent" in combined:
                columns["percent"] = column
        result[canonical] = columns
    return result


def _discipline_blocks(ws, levels: list[str]) -> list[dict[str, Any]]:
    blocks = []
    for row in range(1, ws.max_row + 1):
        title = ""
        level = ""
        for column in range(1, min(ws.max_column, 12) + 1):
            value = ws.cell(row, column).value
            normalized = normalize_level(value)
            if normalized in levels or normalized in {"1er CYCLE", "2nd CYCLE"}:
                title = str(value).strip()
                level = normalized
                break
        if not level:
            continue
        header_row = None
        genre_col = None
        for candidate in range(row + 1, min(row + 6, ws.max_row) + 1):
            for column in range(1, min(ws.max_column, 8) + 1):
                if normalize_text(ws.cell(candidate, column).value) == "genre":
                    header_row = candidate
                    genre_col = column
                    break
            if header_row:
                break
        if not header_row or not genre_col:
            continue
        first_data = header_row + 1
        while first_data < ws.max_row and normalize_text(ws.cell(first_data, genre_col).value) not in {"feminin", "masculin", "ensemble"}:
            first_data += 1
        total_row = None
        for candidate in range(first_data, ws.max_row + 1):
            if level in {"1er CYCLE", "2nd CYCLE"}:
                label = normalize_text(ws.cell(candidate, 1).value)
                is_total = label.startswith("total ") and "drena" in label and "cycle" in label
            else:
                labels = [normalize_text(ws.cell(candidate, column).value) for column in range(1, 3)]
                is_total = any(label.startswith("total ") and "drena" in label for label in labels)
            if is_total:
                total_row = candidate
                break
        if total_row:
            blocks.append(
                {
                    "level": level,
                    "title": title,
                    "title_row": row,
                    "header_row": header_row,
                    "genre_col": genre_col,
                    "data_start": first_data,
                    "total_row": total_row,
                }
            )
    return blocks


def _slot_starts(ws, block: dict[str, Any]) -> list[int]:
    start, end = block["data_start"], block["total_row"] - 1
    starts = sorted(
        {
            cell_range.min_row
            for cell_range in ws.merged_cells.ranges
            if cell_range.min_col == 2
            and cell_range.max_col == 2
            and cell_range.max_row == cell_range.min_row + 2
            and start <= cell_range.min_row <= end
        }
    )
    if starts:
        return starts
    return list(range(start, end + 1, 3))


def _write_discipline_total(
    ws,
    block: dict[str, Any],
    values: dict[str, dict[str, int]],
    label: str,
) -> None:
    total = block["total_row"]
    start, end = block["data_start"], total - 1
    _set(ws, total, 1, label)
    for offset, genre in enumerate(["Féminin", "Masculin", "Ensemble"]):
        row = total + offset
        _set(ws, row, "C", genre)
        for columns in values.values():
            ranked_col = get_column_letter(columns["ranked"])
            below_col = get_column_letter(columns["below"])
            percent_col = get_column_letter(columns["percent"])
            for column in [ranked_col, below_col]:
                if genre == "Ensemble":
                    _set(ws, row, column, f'=IF(COUNT({column}{total}:{column}{total + 1})<2,"",SUM({column}{total}:{column}{total + 1}))')
                else:
                    _set(
                        ws,
                        row,
                        column,
                        f'=IF(COUNTIFS($C${start}:$C${end},"{genre}",{column}${start}:{column}${end},">=0")=0,"",SUMIF($C${start}:$C${end},"{genre}",{column}${start}:{column}${end}))',
                    )
            _set(ws, row, percent_col, f'=IFERROR({below_col}{row}/{ranked_col}{row},"")')


def _populate_discipline_sheet(
    ws,
    establishments: list[EstablishmentData],
    cycle: int,
    school_year: str,
) -> None:
    levels = CYCLE1_LEVELS if cycle == 1 else CYCLE2_LEVELS
    blocks = _discipline_blocks(ws, levels)
    detail_blocks: dict[str, dict[str, Any]] = {}
    for block in blocks:
        level = block["level"]
        if level in {"1er CYCLE", "2nd CYCLE"}:
            continue
        values = _discipline_header(ws, block["header_row"], block["genre_col"])
        block["values"] = values
        detail_blocks[level] = block
        starts = _slot_starts(ws, block)
        for row in range(block["data_start"], block["total_row"]):
            _clear_row(ws, row)
        rows = [item for item in establishments if any(record.level == level for record in item.disciplines)]
        rows.sort(key=lambda item: item.name)
        if len(rows) > len(starts):
            raise ValueError(f"Le modèle ne contient pas assez de lignes pour {ws.title} / {level}")
        for index, (establishment, slot) in enumerate(zip(rows, starts), start=1):
            _set(ws, slot, 1, index)
            _set(ws, slot, 2, _safe_text(establishment.name))
            for offset, genre in enumerate(["Féminin", "Masculin", "Ensemble"]):
                for discipline, columns in values.items():
                    ranked_col = get_column_letter(columns["ranked"])
                    below_col = get_column_letter(columns["below"])
                    percent_col = get_column_letter(columns["percent"])
                    if genre == "Ensemble":
                        _set(ws, slot + offset, ranked_col, f'=IF(COUNT({ranked_col}{slot}:{ranked_col}{slot + 1})<2,"",SUM({ranked_col}{slot}:{ranked_col}{slot + 1}))')
                        _set(ws, slot + offset, below_col, f'=IF(COUNT({below_col}{slot}:{below_col}{slot + 1})<2,"",SUM({below_col}{slot}:{below_col}{slot + 1}))')
                    else:
                        item = establishment_discipline(establishment, level, discipline, genre)
                        _set(ws, slot + offset, ranked_col, _number(item.get("ranked")))
                        _set(ws, slot + offset, below_col, _number(item.get("below")))
                    _set(ws, slot + offset, percent_col, f'=IFERROR({below_col}{slot + offset}/{ranked_col}{slot + offset},"")')
                _set(ws, slot + offset, "C", genre)
        _write_discipline_total(ws, block, values, f"Total {level} DRENA YAMOUSSOUKRO")

    for block in blocks:
        if block["level"] not in {"1er CYCLE", "2nd CYCLE"}:
            continue
        values = _discipline_header(ws, block["header_row"], block["genre_col"])
        starts = _slot_starts(ws, block)
        for row in range(block["data_start"], block["total_row"]):
            _clear_row(ws, row)
        cycle_levels = CYCLE1_LEVELS if block["level"] == "1er CYCLE" else CYCLE2_LEVELS
        for index, (level, slot) in enumerate(zip(cycle_levels, starts), start=1):
            detail = detail_blocks.get(level)
            _set(ws, slot, 1, index)
            _set(ws, slot, 2, f"Total {level} DRENA YAMOUSSOUKRO")
            for offset, genre in enumerate(["Féminin", "Masculin", "Ensemble"]):
                _set(ws, slot + offset, "C", genre)
                for discipline, columns in values.items():
                    ranked_col = get_column_letter(columns["ranked"])
                    below_col = get_column_letter(columns["below"])
                    percent_col = get_column_letter(columns["percent"])
                    if detail and discipline in detail.get("values", {}):
                        detail_columns = detail["values"][discipline]
                        detail_ranked = get_column_letter(detail_columns["ranked"])
                        detail_below = get_column_letter(detail_columns["below"])
                        _set(ws, slot + offset, ranked_col, f"={detail_ranked}{detail['total_row'] + offset}")
                        _set(ws, slot + offset, below_col, f"={detail_below}{detail['total_row'] + offset}")
                    _set(ws, slot + offset, percent_col, f'=IFERROR({below_col}{slot + offset}/{ranked_col}{slot + offset},"")')
        _write_discipline_total(ws, block, values, f"Total {block['level']} DRENA YAMOUSSOUKRO")

    for row in range(1, 4):
        for cell in ws[row]:
            if isinstance(cell.value, str):
                cell.value = cell.value.replace("Précisez l’année scolaire", school_year).replace("Précisez l'année scolaire", school_year)


def _populate_collecte(ws, establishments: list[EstablishmentData], school_year: str, trimestre: int) -> None:
    ws["B2"] = f"Taux de collecte des données au {_ordinal(trimestre)} trimestre ({school_year})"
    public = sum(1 for item in establishments if normalize_status(item.status) == "PUBLIC")
    private = sum(1 for item in establishments if normalize_status(item.status) == "PRIVÉ")
    ws["C7"] = public
    ws["D7"] = private
    ws["E7"] = "=C7+D7"
    if ws["C6"].value is None:
        ws["C6"] = public
    if ws["D6"].value is None:
        ws["D6"] = private
    ws["E6"] = "=C6+D6"
    ws["C8"] = '=IFERROR(C7/C6,"")'
    ws["D8"] = '=IFERROR(D7/D6,"")'
    ws["E8"] = '=IFERROR(E7/E6,"")'


def generate_workbook(
    template_path: str | Path,
    output_path: str | Path,
    establishments: list[EstablishmentData],
    school_year: str,
    trimestre: int,
) -> Path:
    wb = load_workbook(template_path)
    for sheet_key, sheet_name in RENDEMENT_SHEETS.items():
        if sheet_name in wb.sheetnames:
            _populate_rendement_sheet(wb[sheet_name], establishments, sheet_key)
    for cycle, sheet_name in DISCIPLINE_SHEETS.items():
        if sheet_name in wb.sheetnames:
            _populate_discipline_sheet(wb[sheet_name], establishments, cycle, school_year)
    if "% de collecte" in wb.sheetnames:
        _populate_collecte(wb["% de collecte"], establishments, school_year, trimestre)
    for ws in wb.worksheets:
        for row in range(1, min(ws.max_row, 5) + 1):
            for cell in ws[row]:
                if not isinstance(cell.value, str):
                    continue
                value = cell.value.replace("Précisez l’année scolaire", school_year).replace("Précisez l'année scolaire", school_year)
                value = re.sub(r"20\d{2}\s*[-–/]\s*20\d{2}", school_year, value)
                value = re.sub(r"\b1er\s+TRIMESTRE\b", f"{_ordinal(trimestre)} TRIMESTRE", value, flags=re.IGNORECASE)
                value = re.sub(r"\b[234]\s*(?:er|ème|e)?\s+TRIMESTRE\b", f"{_ordinal(trimestre)} TRIMESTRE", value, flags=re.IGNORECASE)
                cell.value = value
    try:
        wb.calculation.fullCalcOnLoad = True
        wb.calculation.forceFullCalc = True
        wb.calculation.calcMode = "auto"
    except AttributeError:
        pass
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output)
    wb.close()
    return output
