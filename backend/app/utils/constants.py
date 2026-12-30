DETAIL_LEVELS = [
    "6ème",
    "5ème",
    "4ème",
    "3ème",
    "2ndeA",
    "2ndeC",
    "1èreA1",
    "1èreA2",
    "1èreC",
    "1èreD",
    "TleA1",
    "TleA2",
    "TleC",
    "TleD",
]

CYCLE1_LEVELS = ["6ème", "5ème", "4ème", "3ème"]
CYCLE2_LEVELS = [
    "2ndeA",
    "2ndeC",
    "1èreA1",
    "1èreA2",
    "1èreC",
    "1èreD",
    "TleA1",
    "TleA2",
    "TleC",
    "TleD",
]

RENDEMENT_SHEETS = {
    "ALL": "CIO Rendement gl ts nivx confo",
    "6ème": "CIO Rendement niveau 6ème",
    "5ème": "CIO Rendement niveau 5ème",
    "4ème": "CIO Rendement niveau 4ème",
    "3ème": "CIO Rendement niveau 3ème",
    "1er CYCLE": "CIO Rendement 1er CYCLE",
    "2ndeA": "CIO Rendement 2ndeA",
    "2ndeC": "CIO Rendement 2ndeC",
    "1èreA1": "CIO Rendement 1èreA1",
    "1èreA2": "CIO Rendement 1èreA2",
    "1èreC": "CIO Rendement 1èreC",
    "1èreD": "CIO Rendement 1èreD",
    "TleA1": "CIO Rendement TleA1",
    "TleA2": "CIO Rendement TleA2",
    "TleC": "CIO Rendement TleC",
    "TleD": "CIO Rendement TleD",
    "2nd CYCLE": "CIO Rendement 2nd CYCLE",
}

DISCIPLINE_SHEETS = {
    1: "CIO Moy par discipline Cycle 1",
    2: "CIO Moy par discipline Cycle",
}

REQUIRED_SOURCE_SHEETS = [
    "Etab Rendement au général",
    "Moy par discipline au général",
]

DISCIPLINE_ALIASES = {
    "COMPO_FR": ["compo fr", "compo framed", "composition francais", "compo"],
    "ORTH_GRAM": ["orth gram", "orthographe gram", "orth gram me"],
    "ANGLAIS": ["anglais", "anglais lv1", "anglais lv2"],
    "ALLEMAND": ["allemand"],
    "ESPAGNOL": ["espagnol"],
    "HG": ["hg", "histoire geo", "histoire geographie"],
    "HISTOIRE_GEO": ["histoire geo", "histoire geographie", "hg"],
    "MATHS": ["maths", "mathematiques"],
    "PC": ["pc", "physique chimie", "physique"],
    "PHYSIQUE_CHIMIE": ["physique chimie", "physique", "pc"],
    "SVT": ["svt", "sciences de la vie de la terre"],
    "PHILO": ["philo", "philosophie"],
    "PHILOSOPHIE": ["philo", "philosophie"],
    "FRANCAIS": ["francais", "francais uniquement pour le 2nd cycle"],
}

CANONICAL_DISCIPLINES = {
    "compo fr": "COMPO_FR",
    "orth gram": "ORTH_GRAM",
    "anglais": "ANGLAIS",
    "allemand": "ALLEMAND",
    "espagnol": "ESPAGNOL",
    "hg": "HG",
    "histoire geo": "HG",
    "maths": "MATHS",
    "pc": "PC",
    "physique chimie": "PC",
    "svt": "SVT",
    "philo": "PHILO",
    "philosophie": "PHILO",
    "francais": "FRANCAIS",
}

MAX_FILE_SIZE = 20 * 1024 * 1024
ALLOWED_EXTENSIONS = {".xlsx"}

RENDEMENT_COUNT_FIELDS = [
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

RENDEMENT_TOTAL_FIELDS = [
    "enrolled_total",
    "ranked_total",
    "unranked_girls",
    "unranked_boys",
    "unranked_total",
    "mgt10_total",
    "band850_total",
    "below850_total",
]
