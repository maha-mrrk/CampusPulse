# Rapport CampusPulse — Synthèse (Brouillon)

## 1. Contexte
Projet CampusPulse (ENSA Fès) : chaîne décisionnelle + Data Mining sur données académiques fictives (8 sources Excel).

## 2. Architecture réalisée
Sources Excel nettoyées -> Pentaho PDI (staging) -> SQL Server `CampusPulse_DW` (stg/etl/dbo) -> Power BI / Pentaho Report Designer / Python ML -> réintégration prédictions SQL Server.

## 3. Audit & qualité (Partie A)
- 8 sources, 14 985 lignes. Nettoyage exploratoire : 14 956 conservées, 16 rejetées, 13 doublons exacts supprimés.
- 9 valeurs `ABS` conservées (jamais converties en 0). Contrôles : 0 doublon PK, 0 orphelin, 0 note hors [0,20].

## 4. ETL Pentaho & DW (Parties B/C)
- 8 transformations staging (`stg_*.ktr`) + 4 dimensions + 2 faits + job maître `JB_Master_CampusPulse.kjb`.
- Staging : 14 956 lignes chargées, 0 rejet. DW : DimFiliere 4, DimEtudiant 240, DimModule 80, DimPeriode 5, FactInscription 1200, FactResultatModule 4800.
- Grain FactInscription = inscription étudiant×période. Grain FactResultatModule = inscription×module.
- NoteFinaleModule = 0.30*CC + 0.20*TP + 0.50*Examen (si notes numériques présentes). S5 sans examen/finale (NULL).

## 5. BI (Parties D/E)
- Vues SQL + mesures DAX + 2 hiérarchies préparées (guide Power BI). Référence S1-S4 : moyennes 10.98/11.14/11.38/11.48, admis 85/89/102/97 sur 240.
- 2 rapports PRD préparés (requêtes SQL + guide). Livrables .pbix/.prpt/.pdf à finaliser en GUI.

## 6. Data Mining (Parties F/G)
- Unité : inscription. Train S1-S3 / test S4 (temporel). Features pré-fin-semestre uniquement (profil, assiduité, CC/TP) ; fuite exclue.
- RandomForest retenu (F1 Admis 0.916 sur S4, baseline 0). 240 prédictions S5 chargées en DW (119 Admis / 121 Non admis).
- Limites : données fictives, pas de décision individuelle réelle.

## 7. Reproductibilité
- Exécuter scripts SQL 01-09, puis `Kitchen.bat /file:...\JB_Master_CampusPulse.kjb /level:Basic`, puis `python 06_DataMining/campuspulse_ml.py`, puis `Pan.bat /file:...\load_predictions_s5.ktr`.

## 8. Livrables
Voir arborescence `C:\CampusPulse` (01_Analyse à 08_Rapport). Sources brutes et nettoyées exclues du Git.
