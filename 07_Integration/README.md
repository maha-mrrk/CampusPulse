# 07_Integration — Flux de réintégration & rapport final (CampusPulse)

Ce dossier regroupe les livrables CDC de la partie intégration : **flux de réintégration des prédictions** (Data Mining → Data Warehouse) et **rapport final**.

## 1. Flux de réintégration (PDI) — prédictions S5 → DW

- **Transformation** : `../03_Pentaho_ETL/load_predictions_s5.ktr`
- **Source** : `../06_DataMining/predictions_S5.csv` (240 lignes, une par inscription S5)
- **Cible** : table SQL Server `dbo.FactPredictionResultat` (base `CampusPulse_DW`, instance `PC-MAHA\CAMPUSPULSE`, port 1435)
- **Étapes PDI** :
  1. `CSV Predictions` — lecture du fichier `predictions_S5.csv` (délimiteur `,`, en-têtes).
  2. `Table Output Predictions` — insertion dans `dbo.FactPredictionResultat` avec **`truncate = Y`** avant chargement (rejeu idempotent, sans doublon).
- **Colonnes chargées** : `IDInscriptionSource, CodeEtudiant, CodeFiliere, CodePeriode, AnneeUniversitaire, CodeSemestre, Classe_Predite, Score_Confiance, Modele, Date_Prediction, Periode_Reference_Train, Commentaire`.

### Preuve / contrôle
- Exécution PDI : transformation terminée avec succès (Pan/Kitchen, niveau Basic).
- Contrôle SQL :
  ```sql
  SELECT COUNT(*) AS NbPredictions,
         SUM(CASE WHEN Classe_Predite='Admis' THEN 1 ELSE 0 END) AS NbAdmis,
         SUM(CASE WHEN Classe_Predite='Non admis' THEN 1 ELSE 0 END) AS NbNonAdmis
  FROM dbo.FactPredictionResultat;
  -- Résultat attendu/observé : 240 | 119 | 121
  ```
- Modèle : `RandomForest_v1` (ré-entraîné sur S1-S4, 960 inscriptions) ; date de prédiction : 2026-12-19 ; période de référence : `S1-S4 (2024-2025, 2025-2026)`.
- Les prédictions sont **fictives** (jeu de données simulé) et ne doivent pas être utilisées pour une décision individuelle réelle. Les valeurs observées (notes/absences) restent dans `FactInscription`/`FactResultatModule` ; les valeurs prédites sont isolées dans `FactPredictionResultat`.

### Rejeu
```powershell
D:\Pentaho\data-integration\Pan.bat /file:C:\CampusPulse\03_Pentaho_ETL\load_predictions_s5.ktr /level:Basic
```

## 2. Rapport final
- **`Rapport_Final_CampusPulse.pdf`** (copie) — rapport final professionnel BI & Data Mining, 12 pages, conforme CDC (8–12 pages).
- Source principale : `../08_Rapport/Rapport_Final_CampusPulse.pdf` (+ version Markdown `../08_Rapport/Rapport_Final_CampusPulse.md`).

Contenu du rapport : contexte/architecture, audit qualité (Partie A), ETL PDI/staging (B), Data Warehouse SQL Server (C), analyse Power BI (D), reporting Pentaho Report Designer (E), Data Mining/classification (F), prédiction S5 + réintégration (G), questions CDC, limites, reproductibilité.
