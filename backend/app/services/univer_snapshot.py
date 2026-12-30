from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from openpyxl.utils import get_column_letter

THEME_COLORS = {
    0: "#000000",
    1: "#FFFFFF",
    2: "#123B5D",
    3: "#1F7A5A",
    4: "#4472C4",
    5: "#ED7D31",
    6: "#A5A5A5",
    7: "#FFC000",
    8: "#5B9BD5",
    9: "#70AD47",
}
INDEXED_COLORS = {
    0: "#000000",
    1: "#FFFFFF",
    2: "#FF0000",
    3: "#00FF00",
    4: "#0000FF",
    5: "#FFFF00",
    6: "#FF00FF",
    7: "#00FFFF",
    8: "#000000",
    9: "#FFFFFF",
    10: "#FF0000",
    11: "#00FF00",
    12: "#0000FF",
    13: "#FFFF00",
    14: "#FF00FF",
    15: "#00FFFF",
}
BORDER_STYLES = {
    None: 0,
    "thin": 1,
    "hair": 2,
    "dotted": 3,
    "dashed": 4,
    "dashDot": 5,
    "dashDotDot": 6,
    "double": 7,
    "medium": 8,
    "mediumDashed": 9,
    "mediumDashDot": 10,
    "mediumDashDotDot": 11,
    "slantDashDot": 12,
    "thick": 13,
}
HORIZONTAL_ALIGNMENTS = {
    "left": 1,
    "center": 2,
    "right": 3,
    "justify": 4,
    "distributed": 6,
}
VERTICAL_ALIGNMENTS = {"top": 1, "center": 2, "bottom": 3}


def _color(color: Any) -> dict[str, str] | None:
    if color is None:
        return None
    rgb = getattr(color, "rgb", None)
    if isinstance(rgb, str) and len(rgb) >= 6:
        return {"rgb": f"#{rgb[-6:].upper()}"}
    theme = getattr(color, "theme", None)
    if theme is not None:
        return {"rgb": THEME_COLORS.get(theme, "#000000")}
    indexed = getattr(color, "indexed", None)
    if indexed is not None:
        return {"rgb": INDEXED_COLORS.get(indexed, "#000000")}
    return None


def _border_side(side: Any) -> dict[str, Any] | None:
    if side is None or not side.style:
        return None
    return {
        "s": BORDER_STYLES.get(side.style, 1),
        "cl": _color(side.color) or {"rgb": "#000000"},
    }


def _style(cell: Any) -> dict[str, Any]:
    result: dict[str, Any] = {}
    font = cell.font
    if font:
        result["ff"] = font.name or "Arial"
        result["fs"] = font.sz or 11
        result["bl"] = 1 if font.bold else 0
        result["it"] = 1 if font.italic else 0
        font_color = _color(font.color)
        if font_color:
            result["cl"] = font_color
    fill = cell.fill
    if fill and fill.fill_type == "solid":
        background = _color(fill.fgColor)
        if background:
            result["bg"] = background
    border = cell.border
    if border:
        borders = {}
        for key, side in [("t", border.top), ("r", border.right), ("b", border.bottom), ("l", border.left)]:
            converted = _border_side(side)
            if converted:
                borders[key] = converted
        if borders:
            result["bd"] = borders
    alignment = cell.alignment
    if alignment:
        horizontal = HORIZONTAL_ALIGNMENTS.get(alignment.horizontal)
        vertical = VERTICAL_ALIGNMENTS.get(alignment.vertical)
        if horizontal:
            result["ht"] = horizontal
        if vertical:
            result["vt"] = vertical
        result["tb"] = 3 if alignment.wrap_text else 2
        if alignment.text_rotation:
            result["tr"] = {"a": alignment.text_rotation, "v": 1 if alignment.vertical_text else 0}
    if cell.number_format and cell.number_format != "General":
        result["n"] = {"pattern": cell.number_format}
    return result


def _cell_value(cell: Any, cached_cell: Any) -> dict[str, Any]:
    value = cell.value
    result: dict[str, Any] = {}
    if isinstance(value, str) and value.startswith("="):
        result["f"] = value
        cached = cached_cell.value
        if cached is not None:
            result["v"] = cached
    elif isinstance(value, (datetime, date, time)):
        result["v"] = value.isoformat()
    elif value is not None:
        result["v"] = value
    if cell.has_style:
        result["s"] = f"style_{cell.style_id}"
    return result


def _points_to_pixels(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value * 96 / 72, 2)


def _column_width(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value * 7 + 5, 2)


def worksheet_to_univer(ws, cached_ws, styles: dict[str, Any]) -> dict[str, Any]:
    cell_data: dict[str, dict[str, Any]] = {}
    for row in ws.iter_rows():
        row_key = str(row[0].row - 1)
        columns: dict[str, Any] = {}
        for cell in row:
            if cell.value is None and not cell.has_style:
                continue
            cached_cell = cached_ws.cell(cell.row, cell.column)
            converted = _cell_value(cell, cached_cell)
            if not converted:
                continue
            if converted.get("s"):
                style_key = converted["s"]
                if style_key not in styles:
                    styles[style_key] = _style(cell)
            columns[str(cell.column - 1)] = converted
        if columns:
            cell_data[row_key] = columns

    row_data: dict[str, Any] = {}
    for index, dimension in ws.row_dimensions.items():
        height = _points_to_pixels(dimension.height)
        if height is not None or dimension.hidden:
            item: dict[str, Any] = {"hd": 1 if dimension.hidden else 0}
            if height is not None:
                item["h"] = height
            row_data[str(index - 1)] = item

    column_data: dict[str, Any] = {}
    for key, dimension in ws.column_dimensions.items():
        width = _column_width(dimension.width)
        if width is not None or dimension.hidden:
            item: dict[str, Any] = {"hd": 1 if dimension.hidden else 0}
            if width is not None:
                item["w"] = width
            column_data[str(dimension.min - 1)] = item

    merge_data = [
        {
            "startRow": cell_range.min_row - 1,
            "startColumn": cell_range.min_col - 1,
            "endRow": cell_range.max_row - 1,
            "endColumn": cell_range.max_col - 1,
        }
        for cell_range in ws.merged_cells.ranges
    ]
    default_row_height = _points_to_pixels(ws.sheet_format.defaultRowHeight) or 20
    default_column_width = _column_width(ws.sheet_format.defaultColWidth) or 64
    return {
        "id": f"sheet_{ws.title}",
        "name": ws.title,
        "tabColor": "",
        "hidden": 0,
        "freeze": {"xSplit": 0, "ySplit": 0},
        "rowCount": max(ws.max_row, 1),
        "columnCount": max(ws.max_column, 1),
        "zoomRatio": 1,
        "scrollTop": 0,
        "scrollLeft": 0,
        "defaultColumnWidth": default_column_width,
        "defaultRowHeight": default_row_height,
        "mergeData": merge_data,
        "cellData": cell_data,
        "rowData": row_data,
        "columnData": column_data,
        "rowHeader": {"width": 50},
        "columnHeader": {"height": 20},
        "showGridlines": 1,
        "rightToLeft": 0,
    }


def workbook_to_univer_snapshot(workbook, cached_workbook, fusion: dict[str, Any], sheet_name: str) -> dict[str, Any]:
    ws = workbook[sheet_name]
    cached_ws = cached_workbook[sheet_name]
    styles: dict[str, Any] = {}
    sheet = worksheet_to_univer(ws, cached_ws, styles)
    sheet["id"] = "sheet_0"
    sheet_id = sheet["id"]
    return {
        "id": f"fusion_{fusion['id']}",
        "name": fusion["filename"],
        "appVersion": "1.7.0",
        "locale": "fr-FR",
        "styles": styles,
        "sheetOrder": [sheet_id],
        "sheets": {sheet_id: sheet},
    }
