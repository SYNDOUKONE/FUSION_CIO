from __future__ import annotations

from app.models import DisciplineRecord, EstablishmentData, RendementRecord
from app.services.data_validator import can_fuse, validate_establishments
from app.services.discipline_aggregator import aggregate_discipline
from app.services.performance_aggregator import aggregate_levels, combine_records


def establishment(file_id: str, name: str, year: str = "2026-2027") -> EstablishmentData:
    return EstablishmentData(
        file_id=file_id,
        filename=f"{file_id}.xlsx",
        name=name,
        establishment_key=name.lower(),
        status="PRIVÉ",
        school_year=year,
        trimester=1,
        levels={
            "6ème": RendementRecord(
                level="6ème",
                values={
                    "enrolled_girls": 10,
                    "enrolled_boys": 5,
                    "ranked_girls": 10,
                    "ranked_boys": 5,
                    "mgt10_girls": 8,
                    "mgt10_boys": 4,
                    "band850_girls": 1,
                    "band850_boys": 1,
                    "below850_girls": 1,
                    "below850_boys": 0,
                },
            )
        },
        disciplines=[
            DisciplineRecord(level="6ème", genre="Féminin", subjects={"MATHS": {"ranked": 10, "below": 4}}),
            DisciplineRecord(level="6ème", genre="Masculin", subjects={"MATHS": {"ranked": 5, "below": 2}}),
        ],
    )


def test_performance_aggregation_recomputes_totals_and_rates():
    first = establishment("1", "École A")
    second = establishment("2", "École B")
    values = aggregate_levels([first, second], ["6ème"])
    assert values["enrolled_girls"] == 20
    assert values["enrolled_boys"] == 10
    assert values["enrolled_total"] == 30
    assert values["mgt10_total"] == 24
    assert values["mgt10_total_rate"] == 24 / 30


def test_discipline_ensemble_is_sum_of_genders_not_average_of_percentages():
    first = establishment("1", "École A")
    second = establishment("2", "École B")
    result = aggregate_discipline([first, second], "6ème", "MATHS", "Ensemble")
    assert result["ranked"] == 30
    assert result["below"] == 12
    assert result["percent"] == 12 / 30


def test_year_mismatch_is_blocking_until_validated():
    first = establishment("1", "École A", "2025-2026")
    second = establishment("2", "École B", "2026-2027")
    anomalies = validate_establishments([first, second])
    assert any(item.code == "YEAR_MISMATCH" and item.blocking for item in anomalies)
    assert not can_fuse(anomalies)
    resolutions = {item.id: True for item in anomalies if item.blocking}
    validated = validate_establishments([first, second], resolutions)
    assert can_fuse(validated)


def test_negative_value_is_blocking():
    item = establishment("1", "École A")
    item.levels["6ème"].values["enrolled_girls"] = -1
    anomalies = validate_establishments([item])
    assert any(anomaly.code == "NEGATIVE_VALUE" and anomaly.blocking for anomaly in anomalies)
