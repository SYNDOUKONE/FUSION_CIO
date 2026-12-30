from __future__ import annotations

from ..models import EstablishmentData, RendementRecord
from ..utils.constants import CYCLE1_LEVELS, CYCLE2_LEVELS, DETAIL_LEVELS
from ..utils.normalization import add_present, ratio, subtract_present, sum_present

COUNT_FIELDS = [
    "enrolled_girls",
    "enrolled_boys",
    "ranked_girls",
    "ranked_boys",
    "mgt10_girls",
    "mgt10_boys",
    "band850_girls",
    "band850_boys",
    "below850_girls",
    "below850_boys",
]


def combine_records(records: list[RendementRecord]) -> dict[str, float | int | None]:
    values: dict[str, float | int | None] = {
        field: sum_present([record.values.get(field) for record in records])
        for field in COUNT_FIELDS
    }
    values["enrolled_total"] = add_present(values["enrolled_girls"], values["enrolled_boys"])
    values["ranked_total"] = add_present(values["ranked_girls"], values["ranked_boys"])
    values["unranked_girls"] = subtract_present(values["enrolled_girls"], values["ranked_girls"])
    values["unranked_boys"] = subtract_present(values["enrolled_boys"], values["ranked_boys"])
    values["unranked_total"] = add_present(values["unranked_girls"], values["unranked_boys"])
    values["mgt10_total"] = add_present(values["mgt10_girls"], values["mgt10_boys"])
    values["band850_total"] = add_present(values["band850_girls"], values["band850_boys"])
    values["below850_total"] = add_present(values["below850_girls"], values["below850_boys"])
    for prefix in ["mgt10", "band850", "below850"]:
        values[f"{prefix}_girls_rate"] = ratio(values[f"{prefix}_girls"], values["ranked_girls"])
        values[f"{prefix}_boys_rate"] = ratio(values[f"{prefix}_boys"], values["ranked_boys"])
        values[f"{prefix}_total_rate"] = ratio(values[f"{prefix}_total"], values["ranked_total"])
    return values


def aggregate_level(establishments: list[EstablishmentData], level: str) -> dict[str, float | int | None]:
    records = [item.levels[level] for item in establishments if level in item.levels]
    return combine_records(records)


def aggregate_levels(establishments: list[EstablishmentData], levels: list[str]) -> dict[str, float | int | None]:
    records = [item.levels[level] for item in establishments for level in levels if level in item.levels]
    return combine_records(records)


def establishment_summary(establishment: EstablishmentData, levels: list[str]) -> dict[str, float | int | None]:
    records = [establishment.levels[level] for level in levels if level in establishment.levels]
    return combine_records(records)


def dashboard_stats(establishments: list[EstablishmentData]) -> dict[str, object]:
    overall = aggregate_levels(establishments, DETAIL_LEVELS)
    cycle1 = aggregate_levels(establishments, CYCLE1_LEVELS)
    cycle2 = aggregate_levels(establishments, CYCLE2_LEVELS)
    return {
        "establishments": len(establishments),
        "overall": overall,
        "cycle1": cycle1,
        "cycle2": cycle2,
        "pass_rate": ratio(overall.get("mgt10_total"), overall.get("ranked_total")),
        "girls": overall.get("enrolled_girls"),
        "boys": overall.get("enrolled_boys"),
    }
