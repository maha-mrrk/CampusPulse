# CampusPulse — BI & Data Mining (ENSA Fès)

Projet académique de fin d’élément (Business Intelligence & Data Mining) autour d’un établissement fictif **CampusPulse**.  
Objectif : construire une chaîne décisionnelle complète — audit qualité des sources, ETL Pentaho, Data Warehouse SQL Server, analyse Power BI, reporting Pentaho Report Designer, puis classification/prédiction (S5) avec réintégration des résultats dans le DW.

> **Important :** toutes les données sont **fictives/simulées** (usage pédagogique uniquement). Aucune décision individuelle réelle ne doit s’appuyer sur ces résultats.

## Architecture

`Sources Excel (brutes) → audit/nettoyage (Partie A) → PDI staging (stg) → SQL Server DW (dbo/etl) → Power BI / Pentaho Reporting / ML Python → réintégration prédictions (PDI) → SQL Server`

- **ETL** : Pentaho Data Integration (PDI) 9.4
- **DW** : SQL Server 2022 Express (instance `CAMPUSPULSE`, port `1435`, base `CampusPulse_DW`)
- **BI** : Power BI Desktop (modèle sur vues DW)
- **Reporting** : Pentaho Report Designer 9.4 (JDBC, paramètres)
- **ML** : Python (pandas / scikit-learn)

## Livrables principaux

| Dossier | Contenu |
|---|---|
| `01_Analyse/` | Audit/qualité, stratégie de qualité, scripts de nettoyage |
| `02_SQL_Server/` | Modèle dimensionnel + scripts SQL (`01`–`09`), contrôles DW |
| `03_Pentaho_ETL/` | Transformations/jobs PDI (`stg_*.ktr`, `dim_*.ktr`, `fact_*.ktr`, `JB_Master_CampusPulse.kjb`, `load_predictions_s5.ktr`) |
| `04_PowerBI/` | `CampusPulse.pbix`, guide DAX/mesures, captures (modèle, dashboard, hiérarchies) |
| `05_Pentaho_Reporting/` | 2 rapports PRD (`.prpt` + `.pdf`) + SQL + scripts génération/rendu/vérification + preuves |
| `06_DataMining/` | Dataset ML, script `campuspulse_ml.py`, comparaison modèles, matrice confusion, `predictions_S5.csv`, rapport |
| `07_Integration/` | README flux de réintégration + copie du rapport final (livrable CDC) |
| `08_Rapport/` | Rapport final PDF (**12 pages**, CDC 8–12) + version Markdown + figures/apercus + sources de génération |

## Résultats clés (vérifiés)

- **Qualité (Partie A)** : 14 985 lignes sources → 14 956 conservées (16 rejets + 13 doublons exacts supprimés). `ABS` conservé (jamais converti en 0).
- **DW (Parties B/C)** : 4 dimensions (Filiere 4, Etudiant 240, Module 80, Periode 5) + 2 faits (Inscription 1 200, ResultatModule 4 800) + 1 fait prédiction (240). Contrôles SQL : 0 orphelin, 0 note hors bornes, 0 incohérence d’absence. S5 `En_cours` (examen/finale NULL).
- **Reporting (Partie E)** : 2 rapports Pentaho JDBC paramétrés, vérifiés SQL vs PDF — **CONFORME** (R1 20/20 + filtre 4/4 ; R2 80/80, 720 valeurs + filtre 4/4).
- **Data Mining (Parties F/G)** : classification Admis/Non admis (grain inscription), split temporel train S1–S3 / test S4. RandomForest_v1 : accuracy 0,9333 (baseline 0,5958), confusion S4 TN=137 FP=6 FN=10 TP=87. 240 prédictions S5 réintégrées dans `dbo.FactPredictionResultat` (119 Admis / 121 Non admis).

## Reproductibilité (résumé)

1. Exécuter les scripts SQL `02_SQL_Server/scripts/01` à `09`.
2. Lancer le job PDI maître : `Kitchen.bat /file:C:\CampusPulse\03_Pentaho_ETL\JB_Master_CampusPulse.kjb /level:Basic`
3. Générer les prédictions ML : `python 06_DataMining/campuspulse_ml.py`
4. Réintégrer les prédictions : `Pan.bat /file:C:\CampusPulse\03_Pentaho_ETL\load_predictions_s5.ktr /level:Basic`
5. Rafraîchir Power BI (`04_PowerBI/CampusPulse.pbix`) et/ou régénérer les rapports PRD (`05_Pentaho_Reporting/scripts/`).

## Limites

- Données fictives (résultats pédagogiques, non généralisables).
- S5 sans vérité terrain (examens non saisis) : prédictions non évaluables.
- Performance ML à interpréter avec prudence (corrélation CC/TP → résultat sur données simulées).
- Extension optionnelle de régression numérique (Partie G) non réalisée.

## Auteurs / cadre

Projet réalisé dans le cadre du module Business Intelligence & Data Mining — ENSA Fès.  
Dépôt : https://github.com/maha-mrrk/CampusPulse
