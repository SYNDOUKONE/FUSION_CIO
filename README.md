# CIO FUSION – YAMOUSSOUKRO

Application web de consolidation des statistiques scolaires des établissements secondaires de la DRENA de Yamoussoukro.

## Fonctionnalités

- Import multiple de fichiers `.xlsx` par glisser-déposer.
- Détection automatique des classeurs de fusion CIO : ils sont classés comme **Classeur de référence** et exclus de l’analyse des établissements, même s’ils étaient importés comme source.
- Analyse automatique des feuilles, en-têtes, établissements, niveaux, disciplines, années scolaires et trimestres ; **Réanalyser** recharge les fichiers depuis le disque.
- Sélection obligatoire **Public/Privé** dans l’écran d’analyse pour chaque fichier, avec champs de correction dans une copie si le statut ou le nom est absent.
- Détection des doublons, années incompatibles, cellules obligatoires vides, valeurs négatives et incohérences de totaux.
- Validation des anomalies avant fusion, avec assistance optionnelle par Gemini et action **Tout cocher**.
- Correction du statut Public/Privé dans une copie approuvée, manuellement ou avec une proposition Gemini ; les fichiers originaux sont conservés.
- Agrégation des effectifs et recalcul des pourcentages à partir des effectifs consolidés.
- Génération d’un classeur Excel basé sur le modèle CIO : 21 feuilles, styles, cellules fusionnées, sous-totaux et formules.
- Aperçu temporaire du classeur avant la génération définitive, sans l’ajouter à l’historique.
- Visualiseur tableur Univer dans le navigateur avec styles Excel, formules, cellules fusionnées, dimensions, recherche, zoom et onglets de feuilles.
- Téléchargement du classeur fusionné et historique des opérations.
- Tableau de bord avec graphiques basés sur les données réellement importées.

## Technologies

- Backend : Python, FastAPI, OpenPyXL, Pandas, SQLite.
- Frontend : React, TypeScript, Vite, Tailwind CSS, Lucide, Recharts et Univer Sheets.
- Assistant : API Gemini via `GEMINI_API_KEY`, avec repli sur les règles métier.

## Installation rapide

### Backend

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
export CIO_DATA_DIR="$PWD/data"
uvicorn app.main:app --app-dir backend --reload --port 8000
```

### Frontend

Dans un second terminal :

```bash
cd frontend
npm install
npm run dev
```

Ouvrir `http://localhost:5173`. Vite proxyifie les appels `/api` vers le backend sur le port 8000.

### Build de production

```bash
cd frontend
npm run build
cd ..
uvicorn app.main:app --app-dir backend --port 8000
```

FastAPI sert alors `frontend/dist` si ce dossier existe.

## Installateur Windows

Un installateur complet peut être construit sous Windows avec Python 3.12, Node.js et Inno Setup 6. Il embarque Python, les dépendances backend et le frontend, sans exiger Python sur les machines d’utilisation. Consultez [windows/README.md](windows/README.md) pour les commandes de construction et le test du runtime.

## Configuration Gemini

1. Créer une clé gratuite sur Google AI Studio.
2. Copier le fichier d’exemple puis renseigner une nouvelle clé dans `.env` :

```bash
cp .env.example .env
# GEMINI_API_KEY=votre_nouvelle_cle
# GEMINI_MODEL=gemini-2.0-flash
# CIO_DATA_DIR=data
```

Vous pouvez aussi exporter les variables avant de lancer le backend. Sans clé, l’assistant utilise les suggestions des règles métier et la correction manuelle reste disponible. La clé API ne doit jamais être commitée, incluse dans le frontend ou partagée dans le chat.

## Utilisation

1. Importer les fichiers des établissements dans **Importation**.
2. Importer le classeur `TRIMESTRE 1 FUSION CIO YAKRO 2027.xlsx` ou un modèle équivalent dans **Classeur de référence**.
3. Dans **Analyse**, sélectionner **Public** ou **Privé** pour chaque fichier (champ obligatoire), renseigner le nom officiel si celui-ci est absent, puis cliquer sur **Analyser avec les statuts**.
4. Lancer le contrôle dans **Validation**, examiner les anomalies et cocher celles qui ont été corrigées ou explicitement validées. Pour un statut manquant, choisir **Public** ou **Privé** puis **Corriger une copie**, ou utiliser la proposition Gemini après approbation ; relancer ensuite le contrôle. Si le **nom de l’établissement** est absent, renseignez-le dans le champ prévu dans **Analyse** (ou dans la cellule **Etablissement** du classeur, en général `B7`, puis rechargez l’analyse) ; le simple cochage de cette anomalie ne suffit pas.
5. Forcer l’année scolaire et choisir le trimestre dans **Fusion**. Cliquer sur **Aperçu du classeur** pour contrôler la mise en forme sans enregistrer l’opération dans l’historique, puis lancer la génération définitive. Les valeurs par défaut sont configurables dans **Paramètres** pour les prochaines années.
6. Consulter les feuilles mises en forme dans **Résultats**, puis télécharger le fichier Excel.
7. Retrouver les fusions définitives dans **Historique**.

L’année forcée est appliquée à tous les fichiers importés, sans exclusion. L’incohérence d’année est validée explicitement sans modifier les fichiers sources. Les données manquantes restent vides et ne sont jamais remplacées silencieusement par zéro.

## Tests

Tests unitaires :

```bash
PYTHONPATH=backend .venv/bin/pytest -q backend/tests/test_engine.py
```

Tests avec les classeurs réels, sans les committer :

```bash
CIO_TEST_FILES_DIR=/chemin/vers/les/fichiers PYTHONPATH=backend .venv/bin/pytest -q backend/tests
```

Build frontend :

```bash
cd frontend && npm run build
```

Le test d’intégration avec les fichiers réels vérifie l’identification des établissements, les 14 niveaux, la validation, la génération des 21 feuilles et la présence des deux établissements dans le classeur produit.

## API principale

- `POST /api/files/upload`
- `GET /api/files`
- `POST /api/files/analyze`
- `POST /api/files/file/{file_id}/correct-status`
- `GET /api/files/analysis`
- `POST /api/fusion/validate`
- `POST /api/validation/assist`
- `POST /api/fusion/generate`
- `GET /api/fusion/{id}/sheets`
- `GET /api/fusion/{id}/snapshot?sheet=<name>`
- `GET /api/fusion/{id}/preview`
- `GET /api/fusion/{id}/download`
- `GET /api/fusion/history`
- `GET /api/dashboard`

## Structure

```text
backend/app/
  api/
  services/
    excel_reader.py
    column_mapper.py
    data_validator.py
    performance_aggregator.py
    discipline_aggregator.py
    excel_generator.py
    file_corrector.py
    workbook_detector.py
    univer_snapshot.py
    ai_assistant.py
    storage.py
frontend/src/
  components/
  pages/
  services/
```

## Sécurité et confidentialité

- Seuls les fichiers `.xlsx` sont acceptés dans cette version ; `.xls` nécessite une conversion préalable.
- Taille maximale de 20 Mo par fichier.
- Les fichiers sources sont copiés dans le stockage local et jamais modifiés ; une correction approuvée produit une nouvelle copie et réanalyse le fichier.
- Les macros ne sont pas acceptées ni exécutées.
- Les noms texte sont protégés contre l’injection de formules Excel.
- Les classeurs sources et le modèle contenant d’autres établissements ne sont pas commités dans ce dépôt public.
- Les données applicatives sont stockées localement dans `data/` et ce dossier est ignoré par Git.

## Limites connues

- Le modèle Excel doit contenir les sections Public/Privé et les blocs de niveaux attendus ; si le nombre d’établissements dépasse la capacité des lignes du modèle, la génération signale une erreur au lieu de tronquer les données.
- Les feuilles de disciplines sont très denses : leur affichage dans Univer peut prendre quelques instants.
- Les formules sont conservées dans le classeur téléchargeable ; la compatibilité de formules Excel très spécifiques avec le moteur de calcul Univer reste à vérifier.
- La conversion `.xls` n’est pas incluse dans la première version.
