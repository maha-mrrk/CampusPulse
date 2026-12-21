# CampusPulse — Suivi & Traçabilité (Parties B à G)

> Document de suivi mis à jour phase par phase. Chaque phase contient : actions réalisées, preuves (logs/comptages), décisions, points restants.

## Phase 0 — Diagnostic & déblocage lecture sources (TERMINÉE)

### Contexte
- Blocage initial : Spoon GUI (Microsoft Excel Input) `Index -1 out of bounds for length 4` sur `Filieres_nettoye.xlsx`.
- Environnement vérifié : SQL Server 2022 `CAMPUSPULSE` (service Running, port 1435 en écoute), PDI 9.4.0.0-343 (`D:\Pentaho\data-integration`), driver `mssql-jdbc-13.6.3.jre11.jar` présent, `PENTAHO_JAVA_HOME` non défini.
- Java trouvé : `D:\Java` = Temurin JDK 21.0.13.1 (défaut), JRE Eclipse 25.0.5. Aucun JDK 8/11 installé.

### Actions
1. Extraction du CDC (PDF non lisible directement par le modèle) via `pypdf` → `C:\Users\HP\AppData\Local\Temp\opencode\cdc_campuspulse.txt`.
2. Vérification SQL/port/JDBC : instance `CAMPUSPULSE` OK sur 1435, base `CampusPulse_DW` existante, 14 tables (dbo 6, stg 8) avant ajout etl.
3. Test Pan.bat sous Java 21 : démarrage OK (PDI 9.4.0.0-343).
4. Création transformation de test `03_Pentaho_ETL/_test_read_filieres.ktr` (Excel Input POI, Sheet1, 3 champs String).
5. Exécution CLI : `Pan.bat /file:C:\CampusPulse\03_Pentaho_ETL\_test_read_filieres.ktr /level:Basic` avec `PENTAHO_JAVA_HOME=D:\Java`.

### Preuve
- Log : `03_Pentaho_ETL/logs/test_read_filieres.log`
- Résultat Pan : `Excel Filieres.0 ... Entrées=4, Ecrites=4, Erreurs=0` ; `Dummy.0 ... Lues=4, Ecrites=4, Erreurs=0` ; **Traitement effectué avec succès, 4 lignes traitées**.

### Décision
- Blocage GUI contourné/diagnostiqué : composant Excel Input POI fonctionne en CLI ; le problème GUI venait probablement du fichier non ajouté dans la grille « Fichiers sélectionnés ». Correctif GUI documenté.
- Pas de conversion CSV (option c non retenue). Les sources ETL restent les Excel nettoyés.
- Java 21 utilisé pour l'exécution CLI (fonctionnel). JDK 11 portable recommandé si régression ultérieure (non installé sans accord).

---
## Phase 1 — Staging (TERMINÉE)

### Objectif
- 8 transformations indépendantes `stg_*.ktr` (1 par source) vers `stg.*` avec contrôles, rejets `etl.Rejets`, idempotence (truncate staging), journalisation `etl.LogBatch`.

### Actions réalisées
1. Constaté que `etl.LogBatch` et `etl.Rejets` n'existaient pas sur `CampusPulse_DW` (seuls schémas présents, 14 tables). Création additive (aucune suppression) via `02_SQL_Server/scripts/05_creation_tables_etl.sql`.
2. Généré 8 transformations staging :
   - `03_Pentaho_ETL/stg_filieres.ktr`
   - `03_Pentaho_ETL/stg_etudiants.ktr`
   - `03_Pentaho_ETL/stg_modules.ktr`
   - `03_Pentaho_ETL/stg_periodes.ktr`
   - `03_Pentaho_ETL/stg_inscriptions.ktr`
   - `03_Pentaho_ETL/stg_notes.ktr`
   - `03_Pentaho_ETL/stg_assiduite.ktr`
   - `03_Pentaho_ETL/stg_examens.ktr`
3. Conception de chaque ktr : **Excel Input (POI, Sheet1, `*_nettoye.xlsx`)** → **Script JS (validation)** → **Filter Valide/Reject** → **Table Output stg** (truncate=Y, idempotent) + **Table Output etl.Rejets**.
   - Contrôles implémentés : PK non nul ; notes hors [0,20] rejetées ; `ABS` accepté uniquement pour NoteTP/NoteExamen (conservé) ; champs numériques invalides/négatifs rejetés ; `NbAbsences > NbSeances` rejeté.
4. Test unitaire `stg_filieres.ktr` OK (4/4/0).
5. Exécution séquentielle des 8 ktrs via `Pan.bat` (PENTAHO_JAVA_HOME=D:\Java). Log global : `03_Pentaho_ETL/logs/run_all_staging.log`.
6. Contrôles SQL post-chargement + enregistrement LogBatch via `02_SQL_Server/scripts/06_controles_staging.sql`.

### Preuves (logs Pan)
| Transformation | Lues | Chargées stg | Rejetées | Statut |
|---|---:|---:|---:|---|
| stg_filieres | 4 | 4 | 0 | SUCCÈS |
| stg_etudiants | 240 | 240 | 0 | SUCCÈS |
| stg_modules | 80 | 80 | 0 | SUCCÈS |
| stg_periodes | 5 | 5 | 0 | SUCCÈS |
| stg_inscriptions | 1200 | 1200 | 0 | SUCCÈS |
| stg_notes | 4795 | 4795 | 0 | SUCCÈS |
| stg_assiduite | 4794 | 4794 | 0 | SUCCÈS |
| stg_examens | 3838 | 3838 | 0 | SUCCÈS |
| **TOTAL** | **14956** | **14956** | **0** | **SUCCÈS** |

### Preuves (SQL Server - script 06_controles_staging.sql)
- Comptages staging : Filieres=4, Etudiants=240, Modules=80, Periodes=5, Inscriptions=1200, Notes=4795, Assiduite=4794, Examens=3838, TOTAL=14956.
- `etl.Rejets` = 0 ligne.
- Doublons PK staging = 0 pour les 8 tables.
- `ABS` conservés en staging : `Notes.NoteTP` = 6, `Examens.NoteExamen` = 3 (conforme Partie A).
- `etl.LogBatch` : BatchID=1, NomFlux=`STAGING_ALL`, Statut=`SUCCES`, LignesLues=14956, LignesChargees=14956, LignesRejetees=0.

### Décisions / remarques
- Staging en NVARCHAR (conforme script 02) : `ABS` conservé tel quel (pas de conversion en 0).
- Idempotence : `truncate=Y` sur Table Output staging (rejeu sans doublons) ; chaque exécution remplace le contenu staging.
- Doublons : aucun dans les nettoyés (audit Partie A) ; contrôle SQL post-chargement = 0 doublon PK.
- Le job maître global (staging + DW) sera créé en Phase 2 (`JB_Master_CampusPulse.kjb`).

### Reste à faire (Phase 2)
- Créer transformations dimensions/faits (lookups clés substituts), job maître complet, contrôles DW, vues/DDL/diagramme.

---
## Phase 2 — DW / Chargement PDI (TERMINÉE)

### Objectif
- Charger les dimensions puis faits via PDI (lookups clés substituts), job maître, contrôles d'intégrité/réconciliation, diagramme/DDL.

### Transformations PDI créées
- `03_Pentaho_ETL/dim_filiere.ktr` (stg.Filieres -> dbo.DimFiliere, Insert/Update sur CodeFiliere)
- `03_Pentaho_ETL/dim_periode.ktr` (stg.Periodes -> dbo.DimPeriode, conversion dates ISO)
- `03_Pentaho_ETL/dim_etudiant.ktr` (stg.Etudiants -> dbo.DimEtudiant)
- `03_Pentaho_ETL/dim_module.ktr` (stg.Modules -> dbo.DimModule, conversion Coefficient/Credits)
- `03_Pentaho_ETL/fact_inscription.ktr` (stg.Inscriptions + lookups DimEtudiant/DimFiliere/DimPeriode -> dbo.FactInscription ; références manquantes -> etl.Rejets)
- `03_Pentaho_ETL/fact_resultat_module.ktr` (jointure Notes+Examens+Assiduite par inscription/module + lookups dims -> dbo.FactResultatModule ; calcul NoteFinaleModule = 30%CC+20%TP+50%Examen si notes numériques présentes ; ABS conservé en statut, note numérique NULL ; S5 sans examen => finale NULL)

### Job maître
- `03_Pentaho_ETL/JB_Master_CampusPulse.kjb` : orchestre staging (8) -> dimensions (4) -> faits (2) avec arrêt sur erreur.

### Preuves d'exécution (Pan, logs `run_dims.log`, `run_facts.log`)
| Transformation | Lues/traitées | Écrites/MAJ | Erreurs | Statut |
|---|---:|---:|---:|---|
| dim_filiere | 4 | 4 | 0 | SUCCÈS |
| dim_periode | 5 | 5 | 0 | SUCCÈS |
| dim_etudiant | 240 | 240 | 0 | SUCCÈS |
| dim_module | 80 | 80 | 0 | SUCCÈS |
| fact_inscription | 1200 | 1200 | 0 | SUCCÈS (0 rejet) |
| fact_resultat_module | 4800 | 4800 | 0 | SUCCÈS (0 rejet) |

### Preuves SQL (script `07_controles_dw_post_load.sql`, résultats `07_controles_dw_post_load_resultats.txt`)
- Comptages DW : DimFiliere=4, DimEtudiant=240, DimModule=80, DimPeriode=5, FactInscription=1200, FactResultatModule=4800.
- Réconciliation grain (inscription×module) : Notes=4795, Examens=3838, Assiduite=4794, UNION=4800 = FactResultatModule=4800. OK.
- Lookups/orphelins : 0 (inscription sans étudiant/période, résultat sans module/étudiant).
- Notes hors intervalle : 0. Absences incohérentes : 0.
- ABS conservés (statuts) : abs_cc=0, abs_tp=6, abs_examen=3 (conforme Partie A).
- S5 (semestre en cours) : 960 lignes, examen_null=960, finale_null=960 (aucune note examen/finale S5).
- Rejets DW (etl.Rejets faits) : 0.

### Idempotence (preuve rejeu)
- Ré-exécution `dim_filiere.ktr` et `fact_inscription.ktr` après chargement initial : succès, 0 erreur ; comptages DW inchangés (DimFiliere=4, FactInscription=1200, FactResultatModule=4800).
- Staging : `truncate=Y` dans chaque ktr. Dimensions/Faits : `Insert/Update` sur clés métier.

### Modèle / grain (justification)
- Modèle **constellation** (2 faits, 4 dimensions partagées). Documenté dans `02_SQL_Server/modele_dimensionnel.md`.
- Grain FactInscription = 1 inscription (étudiant×période). Grain FactResultatModule = 1 inscription×module (notes+examen+assiduité consolidés, même grain).
- Consolidation assumée (pas de faits séparés Notes/Assiduite/Examen) : simplifie le modèle et correspond au grain réel ; traçabilité IDs sources conservée.

### Reste à faire
- Phase 3 : vues SQL sémantiques, mesures DAX, guide Power BI.
- Phase 4 : requêtes/guide Pentaho Report Designer.
- Phase 5 : Data Mining Python.

---
## Phase 3 — Power BI (préparation) (TERMINÉE - livrable manuel .pbix restant)

### Actions réalisées
1. Créé les vues SQL sémantiques : `02_SQL_Server/scripts/08_vues_powerbi.sql` (exécuté sur DW).
   - `dbo.vw_DimFiliere`, `dbo.vw_DimEtudiant`, `dbo.vw_DimModule`, `dbo.vw_DimPeriode`
   - `dbo.vw_FactInscription`, `dbo.vw_FactResultatModule` (enrichie)
   - `dbo.vw_MoyenneSemestre` (moyenne pondérée par coefficients, référence de contrôle)
2. Corrigé la moyenne pondérée pour exclure du dénominateur les modules sans note finale (NULL/ABS) — vue recréée.
3. Rédigé le guide pas-à-pas : `04_PowerBI/Guide_PowerBI.md` (connexion, relations, 2 hiérarchies, mesures DAX, 6+ visuels, 2+ filtres, vérification SQL).

### Hiérarchies proposées (>=2)
- H1 Filière/Semestre/Module : `NomFiliere > CodeSemestre > CodeModule`
- H2 Temps académique : `AnneeUniversitaire > CodeSemestre > CodePeriode`

### Mesures DAX préparées
- Nb Inscriptions, Nb Etudiants, Moyenne Note Finale, Moyenne CC/TP/Examen
- Moyenne Semestre Pondérée (pondérée par Coefficient, exclut NULL)
- Taux Absence, Nb Absences/Seances
- Taux Reussite Module (NoteFinaleModule >= 12), Nb Modules Evalues/Admis

### Références SQL de vérification (vw_MoyenneSemestre)
| Semestre | Étudiants | Admis (moy>=12) | Moyenne des moyennes |
|---|---:|---:|---:|
| S1 | 240 | 85 | 10.98 |
| S2 | 240 | 89 | 11.14 |
| S3 | 240 | 102 | 11.38 |
| S4 | 240 | 97 | 11.48 |
| S5 | 240 | 0 | NULL (semestre en cours, pas de finale) |

### Reste (manuel)
- Construire le `.pbix` dans Power BI Desktop en suivant `04_PowerBI/Guide_PowerBI.md`.
- Captures (modèle, dashboard, mesures) + analyse écrite.

### Correctif post-Phase 2 (détecté en Phase 4)
- **Bug détecté** : `NbSeances/NbAbsences` étaient NULL dans `FactResultatModule` car le SQL utilisait `TRY_CONVERT(int,'16,0')` (virgule décimale) qui renvoie NULL.
- **Correction** : conversion via `TRY_CONVERT(decimal(10,2), REPLACE(...,',','.'))` puis `int` dans `fact_resultat_module.ktr` ; rechargement PDI exécuté (4800 lignes, 4794 mises à jour, 0 erreur).
- **Vérification** : `SUM(NbSeances)=72024`, `SUM(NbAbsences)=8687`, 6 lignes sans assiduité (attendu, écart 4800-4794 du grain union), taux d'absence désormais calculable.
- Résultats contrôles rafraîchis : `07_controles_dw_post_load_resultats.txt`.

---
## Phase 4 - Pentaho Report Designer (TERMINÉE - livrée et vérifiée)

### Actions réalisées
1. Créé les requêtes SQL de rapport :
   - `05_Pentaho_Reporting/rapport1_performance_academique.sql` (performance par année/semestre/filière ; paramètres `p_annee`, `p_semestre`)
   - `05_Pentaho_Reporting/rapport2_module_assiduite.sql` (résultats par module + assiduité ; paramètres `p_filiere`, `p_semestre`)
2. Généré les rapports Pentaho natifs (bundles PRD XML) via `scripts/generer_prpt.py` (PRD 9.4, `D:\Pentaho\report-designer`).
3. Rendu PDF headless via `scripts/PrdRender.java` + `scripts/render_prpt.py` (Java 21 `D:\Java`, classpath PRD `lib/*`).
4. Vérification automatisée SQL vs PDF via `scripts/verifier_rapports.py` (pyodbc, SQL Server `tcp:localhost,1435`, base `CampusPulse_DW`).

### Livrables
- `05_Pentaho_Reporting/Rapport1_Performance_Academique.prpt` (8 440 o) / `.pdf` (70 815 o, 1 page A4 paysage)
- `05_Pentaho_Reporting/Rapport2_Module_Assiduite.prpt` (8 821 o) / `.pdf` (97 078 o, 4 pages A4 portrait, 1 filière/page : ENER, INDUS, INFO, LOG)
- Requêtes SQL : `rapport1_performance_academique.sql`, `rapport2_module_assiduite.sql`
- Scripts : `scripts/generer_prpt.py`, `scripts/render_prpt.py`, `scripts/PrdRender.java`, `scripts/verifier_rapports.py`
- Preuves : `verification_rapports.md` (CONFORME), `apercus/` (R1_page1.png, R2_page1..4.png, R1_filtre_page1.png, R2_filtre_page1.png, Test_R1_filtre_2025-2026_S3.pdf, Test_R2_filtre_INFO_S4.pdf)

### Vérification (preuve)
- **Rapport 1** : 20/20 lignes PDF conformes au SQL (4 filières × 5 semestres). Totaux : 1 200 inscriptions, 3 815 modules évalués, 1 567 admis. S5 = moyenne/finale n.d., modules évalués/admis = 0 (attendu). Test filtre `p_annee=2025-2026`, `p_semestre=S3` : 4/4 lignes conformes (ENER 11,92 / 10,77 % / 115 / 237 / 48,52 % ; INDUS 10,92 / 11,99 % / 87 / 240 / 36,25 % ; INFO 11,12 / 12,44 % / 100 / 238 / 42,02 % ; LOG 11,52 / 11,40 % / 105 / 239 / 43,93 %).
- **Rapport 2** : 80/80 lignes conformes (720 valeurs contrôlées). 4 filières × 4 modules × 5 semestres = 4 800 lignes résultat. 8 687 absences / 72 024 séances = 12,06 %, 3 absences examen (statut ABS). S5 : 16 modules avec Examen/Finale/Réussite/Abs. exam. = n.d. (attendu). Test filtre `p_filiere=INFO`, `p_semestre=S4` : 4/4 lignes conformes (462 absences / 3 548 séances = 13,02 %, moyenne des moyennes finales 11,55).
- **Contrôles techniques** : driver JDBC `com.microsoft.sqlserver.jdbc.SQLServerDriver` + URL `jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;...integratedSecurity=true`, requête SQL embarquée identique aux `.sql` de référence, 2 paramètres `list-parameter` alimentés par requêtes SQL (dropdown), graphique `BarChartExpression`, numérotation `Page $(PageofPages)`, `dataschema` vide, aucun fichier de données embarqué.
- **Conclusion** : CONFORME (`05_Pentaho_Reporting/verification_rapports.md`).

## Phase 5 — Data Mining (Parties F & G) (TERMINÉE)

### Actions réalisées
1. Export dataset ML depuis DW (`dataset_ml_inscriptions.csv`, 1200 inscriptions S1-S5) via SQL agrégé (grain inscription).
2. Script Python `06_DataMining/campuspulse_ml.py` exécuté.
3. Rapport : `06_DataMining/rapport_evaluation_ml.md`.
4. Prédictions : `06_DataMining/predictions_S5.csv` (240 lignes).
5. Table DW `dbo.FactPredictionResultat` (`02_SQL_Server/scripts/09_table_predictions.sql`).
6. Transformation PDI d'intégration : `03_Pentaho_ETL/load_predictions_s5.ktr` (CSV -> DW), exécutée avec succès.

### Conception (anti-fuite)
- Unité : inscription (étudiant×semestre). Historique S1-S4 (960). Prédiction S5 (240).
- Cible : Admis si MoyenneSemestrePonderee >= 12 (calculée sur S1-S4). **Jamais utilisée en feature**.
- Features autorisées (avant fin semestre) : profil (TypeBac, Ville, Filière, Semestre) + assiduité (absences/séances/taux) + CC/TP (moyennes, nb ABS/manquants). **Exclu** : NoteExamen, NoteFinaleModule, MoyenneSemestrePonderee, décision.
- Split temporel : Train S1-S3 (720) / Test S4 (240).

### Résultats (test S4)
| Modèle | Accuracy | F1 Admis | F1 NonAdmis |
|---|---:|---:|---:|
| Baseline_majorite | 0.5958 | 0.0000 | 0.7467 |
| DecisionTree | 0.9333 | 0.9175 | 0.9441 |
| RandomForest | 0.9333 | 0.9158 | 0.9448 |
| LogisticRegression | 0.9333 | 0.9167 | 0.9444 |

Modèle retenu : **RandomForest_v1** (ré-entraîné sur S1-S4 complet). Matrice confusion S4 : TN=137, FP=6, FN=10, TP=87.

### Prédictions S5 (chargées en DW)
- 240 prédictions : 119 Admis / 121 Non admis.
- Vérifié SQL : `dbo.FactPredictionResultat` = 240 lignes.
- Chaque ligne : IDInscription, classe prédite, score confiance, modèle, date, référence train.

### Limites
- Données fictives ; forte corrélation CC/TP-résultat attendue ; pas d'usage décision individuelle réelle.
- Extension non réalisée : régression numérique de la moyenne finale (peut être ajoutée).

### Livrables générés
- `06_DataMining/campuspulse_ml.py`
- `06_DataMining/comparaison_modeles.csv`
- `06_DataMining/confusion_matrix_test_S4.csv`
- `06_DataMining/predictions_S5.csv`
- `06_DataMining/resume_ml.json`
- `06_DataMining/rapport_evaluation_ml.md`
- `03_Pentaho_ETL/load_predictions_s5.ktr`
- `02_SQL_Server/scripts/09_table_predictions.sql`

---
## Preuve finale — Job maître end-to-end (Kitchen)
- Commande : `Kitchen.bat /file:C:\CampusPulse\03_Pentaho_ETL\JB_Master_CampusPulse.kjb /level:Basic`
- Log : `03_Pentaho_ETL/logs/run_master_kitchen.log`
- Résultat : **toutes les entrées SUCCESS (true)** : stg_filieres→...→stg_examens→dim_filiere→dim_etudiant→dim_module→dim_periode→fact_inscription→fact_resultat_module→Success.
- Durée : 1 min 53 s. Exécution terminée sans erreur.

### Mise à jour livrables Power BI (fournis par l'utilisateur)
- `04_PowerBI/CampusPulse.pbix` présent (304 Ko).
- Captures copiées dans le projet : `04_PowerBI/modele_relation.png`, `04_PowerBI/vue_globale.png`, `04_PowerBI/hierarchie_temps.png`, `04_PowerBI/hierarchie_filiere_module.png`.
- Vérification visuelle des captures non effectuée par le modèle (limite lecture image), mais fichiers présents.
### Rapport final (TERMINÉ)
- `08_Rapport/Rapport_Final_CampusPulse.pdf` : rapport final professionnel **12 pages** (CDC 8–12 pages), généré de façon reproductible (HTML/CSS → Chrome headless → tampon de pied de page fpdf2/pypdf), avec couverture, sommaire, figures (pipeline, modèle Power BI, dashboard, rapports PRD, graphiques ML/prédictions), tableaux de preuves SQL, et sections A–G + questions CDC + limites + reproductibilité.
- `08_Rapport/Rapport_Final_CampusPulse.md` : version Markdown de synthèse (mise à jour avec livrables Partie E livrés/vérifiés).
- `08_Rapport/figures/` : figures matplotlib (évolution, filières, ML, prédictions S5).
- `08_Rapport/apercus/page_01..12.png` : aperçus page par page du PDF final.
- Sources de génération : `C:\Users\HP\AppData\Local\Temp\opencode\rapport_build\` (`assemble.py`, `style.css`, `charts.py`, `frag_*.html`).

### 07_Integration (TERMINÉ)
- `07_Integration/README.md` : note de flux de réintégration (CSV prédictions S5 → PDI `load_predictions_s5.ktr` → `dbo.FactPredictionResultat`, 240 lignes, 119 Admis / 121 Non admis, rejouable par troncature) + pointeur vers le rapport final.
- `07_Integration/Rapport_Final_CampusPulse.pdf` : copie du rapport final (livrable CDC « flux de réintégration + rapport final »).
