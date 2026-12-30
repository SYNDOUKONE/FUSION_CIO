from __future__ import annotations

from hashlib import sha1

from ..models import Anomaly, EstablishmentData
from ..utils.constants import DETAIL_LEVELS
from ..utils.normalization import add_present, normalize_status, normalize_text


def _id(*parts: str) -> str:
    return sha1("|".join(parts).encode("utf-8")).hexdigest()[:16]


def _anomaly(
    code: str,
    message: str,
    suggestion: str,
    *,
    establishment: EstablishmentData | None = None,
    level: str = "",
    field: str = "",
    discipline: str = "",
    blocking: bool = False,
    severity: str = "warning",
) -> Anomaly:
    file_id = establishment.file_id if establishment else "global"
    establishment_name = establishment.name if establishment else ""
    return Anomaly(
        id=_id(code, file_id, establishment_name, level, discipline, field, message),
        code=code,
        severity=severity,
        message=message,
        suggestion=suggestion,
        file_id=file_id,
        establishment=establishment_name,
        level=level,
        discipline=discipline,
        field=field,
        blocking=blocking,
    )


def validate_establishments(
    establishments: list[EstablishmentData],
    resolutions: dict[str, bool] | None = None,
) -> list[Anomaly]:
    resolutions = resolutions or {}
    anomalies: list[Anomaly] = []
    for establishment in establishments:
        for item in establishment.anomalies:
            item.establishment = establishment.name
            anomalies.append(item)

    years = sorted({item.school_year for item in establishments if item.school_year})
    if len(years) > 1:
        anomalies.append(
            _anomaly(
                "YEAR_MISMATCH",
                "Années scolaires incompatibles : " + ", ".join(years),
                "Sélectionnez les fichiers d’une même année scolaire ou corrigez les titres avant la fusion.",
                blocking=True,
                severity="error",
            )
        )
    trimesters = sorted({item.trimester for item in establishments if item.trimester is not None})
    if len(trimesters) > 1:
        anomalies.append(
            _anomaly(
                "TRIMESTER_MISMATCH",
                "Trimestres incompatibles : " + ", ".join(str(item) for item in trimesters),
                "Ne fusionnez que des fichiers du même trimestre.",
                blocking=True,
                severity="error",
            )
        )

    keys: dict[str, list[EstablishmentData]] = {}
    for establishment in establishments:
        keys.setdefault(establishment.establishment_key, []).append(establishment)
    for key, duplicates in keys.items():
        if key and len(duplicates) > 1:
            anomalies.append(
                _anomaly(
                    "DUPLICATE_ESTABLISHMENT",
                    f"Établissement présent plusieurs fois : {duplicates[0].name}",
                    "Supprimez les doublons ou confirmez qu’il s’agit de fichiers différents.",
                    blocking=True,
                    severity="error",
                )
            )

    missing_establishment_files = {
        establishment.file_id
        for establishment in establishments
        if not normalize_text(establishment.name)
    }
    missing_status_files = {
        establishment.file_id
        for establishment in establishments
        if normalize_status(establishment.status) not in {"PUBLIC", "PRIVÉ"}
    }
    for establishment in establishments:
        if establishment.file_id in missing_establishment_files and not any(
            item.code == "MISSING_ESTABLISHMENT" for item in establishment.anomalies
        ):
            anomalies.append(
                _anomaly(
                    "MISSING_ESTABLISHMENT",
                    "Nom de l’établissement non détecté.",
                    "Renseignez le nom officiel dans la cellule Etablissement du fichier, puis réanalysez ; le simple cochage ne suffit pas.",
                    establishment=establishment,
                    blocking=True,
                    severity="error",
                )
            )
        if establishment.file_id in missing_status_files:
            anomalies.append(
                _anomaly(
                    "MISSING_STATUS",
                    "Statut Public/Privé non détecté ou invalide.",
                    "Corrigez le statut dans une copie du fichier avant la fusion ; le simple cochage ne suffit pas.",
                    establishment=establishment,
                    blocking=True,
                    severity="error",
                )
            )
        for level in DETAIL_LEVELS:
            record = establishment.levels.get(level)
            if record is None or not any(value is not None for value in record.values.values()):
                anomalies.append(
                    _anomaly(
                        "MISSING_LEVEL",
                        f"Données absentes pour le niveau {level}.",
                        "Ne laissez pas cette case à zéro : fournissez les données ou validez explicitement leur absence.",
                        establishment=establishment,
                        level=level,
                    )
                )
                continue
            values = record.values
            for field in [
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
            ]:
                if values.get(field) is None:
                    anomalies.append(
                        _anomaly(
                            "MISSING_VALUE",
                            f"Cellule obligatoire vide pour {field} au niveau {level}.",
                            "Renseignez la valeur ou validez explicitement son absence ; ne la remplacez pas par zéro.",
                            establishment=establishment,
                            level=level,
                            field=field,
                            blocking=True,
                            severity="error",
                        )
                    )
            for field, value in values.items():
                if isinstance(value, (int, float)) and value < 0:
                    anomalies.append(
                        _anomaly(
                            "NEGATIVE_VALUE",
                            f"Valeur négative pour {field} au niveau {level} : {value}.",
                            "Corrigez la valeur source ; un effectif ne peut pas être négatif.",
                            establishment=establishment,
                            level=level,
                            field=field,
                            blocking=True,
                            severity="error",
                        )
                    )
            enrolled_total = add_present(values.get("enrolled_girls"), values.get("enrolled_boys"))
            if enrolled_total is not None and values.get("enrolled_total") is not None and enrolled_total != values["enrolled_total"]:
                anomalies.append(
                    _anomaly(
                        "INCONSISTENT_ENROLLED_TOTAL",
                        f"Effectif total inscrit incohérent au niveau {level}.",
                        "Vérifiez que Effectif total = Filles + Garçons.",
                        establishment=establishment,
                        level=level,
                        field="enrolled_total",
                        blocking=True,
                        severity="error",
                    )
                )
            ranked_total = add_present(values.get("ranked_girls"), values.get("ranked_boys"))
            if (
                enrolled_total is not None
                and ranked_total is not None
                and values.get("unranked_total") is not None
                and values["unranked_total"] != enrolled_total - ranked_total
            ):
                anomalies.append(
                    _anomaly(
                        "INCONSISTENT_UNRANKED",
                        f"Effectif non classé incohérent au niveau {level}.",
                        "Vérifiez que Non classé = Inscrit − Classé.",
                        establishment=establishment,
                        level=level,
                        field="unranked_total",
                        blocking=True,
                        severity="error",
                    )
                )
            for gender in ["girls", "boys"]:
                ranked = values.get(f"ranked_{gender}")
                parts = [values.get(f"mgt10_{gender}"), values.get(f"band850_{gender}"), values.get(f"below850_{gender}")]
                if ranked is not None and all(value is not None for value in parts) and sum(parts) != ranked:
                    anomalies.append(
                        _anomaly(
                            "INCONSISTENT_MGT_BANDS",
                            f"Les tranches de moyenne ne totalisent pas l’effectif classé ({level}, {gender}).",
                            "Vérifiez les effectifs MGT1 ≥ 10, 8,50 ≤ MGT1 < 10 et MGT1 < 8,50.",
                            establishment=establishment,
                            level=level,
                            field=f"ranked_{gender}",
                            blocking=True,
                            severity="error",
                        )
                    )

        for record in establishment.disciplines:
            if record.genre == "Ensemble":
                continue
            for discipline, values in record.subjects.items():
                ranked = values.get("ranked")
                below = values.get("below")
                if isinstance(ranked, (int, float)) and ranked < 0 or isinstance(below, (int, float)) and below < 0:
                    anomalies.append(
                        _anomaly(
                            "NEGATIVE_DISCIPLINE",
                            f"Effectif négatif en {discipline} ({record.level}, {record.genre}).",
                            "Corrigez la valeur source.",
                            establishment=establishment,
                            level=record.level,
                            discipline=discipline,
                            blocking=True,
                            severity="error",
                        )
                    )
                if ranked is not None and below is not None and below > ranked:
                    anomalies.append(
                        _anomaly(
                            "DISCIPLINE_BELOW_RANKED",
                            f"Effectif < 10 supérieur à l’effectif classé en {discipline} ({record.level}, {record.genre}).",
                            "Vérifiez les deux effectifs de la discipline.",
                            establishment=establishment,
                            level=record.level,
                            discipline=discipline,
                            blocking=True,
                            severity="error",
                        )
                    )

    for anomaly in anomalies:
        if anomaly.code == "MISSING_STATUS" and anomaly.file_id in missing_status_files:
            anomaly.resolved = False
        elif anomaly.code == "MISSING_ESTABLISHMENT" and anomaly.file_id in missing_establishment_files:
            anomaly.resolved = False
        elif resolutions.get(anomaly.id):
            anomaly.resolved = True
    return anomalies


def can_fuse(anomalies: list[Anomaly]) -> bool:
    return not any(anomaly.blocking and not anomaly.resolved for anomaly in anomalies)


def anomaly_summary(anomalies: list[Anomaly]) -> dict[str, int]:
    return {
        "total": len(anomalies),
        "blocking": sum(1 for item in anomalies if item.blocking and not item.resolved),
        "warnings": sum(1 for item in anomalies if not item.blocking and not item.resolved),
        "resolved": sum(1 for item in anomalies if item.resolved),
    }
