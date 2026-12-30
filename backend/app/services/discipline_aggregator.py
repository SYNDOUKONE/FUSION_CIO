from __future__ import annotations

from ..models import DisciplineRecord, EstablishmentData
from ..utils.normalization import add_present, ratio, sum_present

GENRES = ["Féminin", "Masculin", "Ensemble"]


def _records_for(
    establishments: list[EstablishmentData],
    level: str,
    genre: str,
) -> list[DisciplineRecord]:
    records = []
    for establishment in establishments:
        match = next(
            (
                record
                for record in establishment.disciplines
                if record.level == level and record.genre == genre
            ),
            None,
        )
        if match:
            records.append(match)
    return records


def aggregate_discipline(
    establishments: list[EstablishmentData],
    level: str,
    discipline: str,
    genre: str,
) -> dict[str, float | int | None]:
    if genre == "Ensemble":
        girls = aggregate_discipline(establishments, level, discipline, "Féminin")
        boys = aggregate_discipline(establishments, level, discipline, "Masculin")
        ranked = add_present(girls.get("ranked"), boys.get("ranked"))
        below = add_present(girls.get("below"), boys.get("below"))
    else:
        records = _records_for(establishments, level, genre)
        ranked = sum_present([record.subjects.get(discipline, {}).get("ranked") for record in records])
        below = sum_present([record.subjects.get(discipline, {}).get("below") for record in records])
    return {"ranked": ranked, "below": below, "percent": ratio(below, ranked)}


def consolidated_disciplines(
    establishments: list[EstablishmentData],
    levels: list[str],
) -> dict[str, object]:
    result: dict[str, object] = {}
    disciplines = sorted(
        {
            discipline
            for establishment in establishments
            for record in establishment.disciplines
            if record.level in levels
            for discipline in record.subjects
        }
    )
    for level in levels:
        result[level] = {}
        for discipline in disciplines:
            result[level][discipline] = {
                genre: aggregate_discipline(establishments, level, discipline, genre)
                for genre in GENRES
            }
    return result


def establishment_discipline(
    establishment: EstablishmentData,
    level: str,
    discipline: str,
    genre: str,
) -> dict[str, float | int | None]:
    if genre == "Ensemble":
        girls = establishment_discipline(establishment, level, discipline, "Féminin")
        boys = establishment_discipline(establishment, level, discipline, "Masculin")
        ranked = add_present(girls.get("ranked"), boys.get("ranked"))
        below = add_present(girls.get("below"), boys.get("below"))
    else:
        record = next(
            (
                item
                for item in establishment.disciplines
                if item.level == level and item.genre == genre
            ),
            None,
        )
        values = record.subjects.get(discipline, {}) if record else {}
        ranked = values.get("ranked")
        below = values.get("below")
    return {"ranked": ranked, "below": below, "percent": ratio(below, ranked)}
