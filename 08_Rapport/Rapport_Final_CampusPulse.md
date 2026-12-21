# Rapport Final — Projet CampusPulse
**Business Intelligence & Data Mining**  
ENSA Fès — Projet Fin d’Élément  
Date : 2026-12-21

---

## 1. Contexte et objectif
CampusPulse (établissement fictif) dispose de 8 fichiers Excel hétérogènes (scolarité, pédagogie, assiduité, examens). L’objectif était de construire une chaîne décisionnelle complète : audit/qualité, ETL Pentaho, Data Warehouse SQL Server, analyse Power BI, reporting Pentaho Report Designer, puis classification/prédiction des résultats (S5).

**Contraintes respectées :** données fictives (aucune décision individuelle réelle), pas de modification des sources, chargement DW via PDI uniquement, pas de fuite d’information (exam/finale/décision exclus des features ML), ABS conservé (≠ 0).

## 2. Architecture mise en place
`Sources Excel nettoyées -> Pentaho PDI (staging .ktr) -> SQL Server CampusPulse_DW (stg/etl/dbo) -> Power BI / Pentaho Report Designer / Python ML -> réintégration prédictions (PDI) -> SQL Server`

Composants :
- PDI 9.4 (`D:\Pentaho\data-integration`), exécution Pan/Kitchen.
- SQL Server 2022 Express, instance `CAMPUSPULSE`, port `1435`, base `CampusPulse_DW`.
- Power BI Desktop (modèle sémantique sur vues DW).
- Python (pandas, scikit-learn) pour le ML.

## 3. Partie A — Audit et qualité des données
**Sources (8)** : Filieres, Etudiants, Modules, Periodes, Inscriptions, Notes_CC_TP, Assiduite, Examens_Finaux (14 985 lignes, 43 champs).

**Anomalies traitées (audit initial)** : doublons (IDs/couples métier), valeurs manquantes, notes hors [0,20], valeurs non numériques (hors `ABS`), absences négatives / supérieures aux séances, références étudiantes inconnues.

**Règles qualité appliquées** (documentées dans `01_Analyse/strategie_qualite_donnees.xlsx`) :
- doublons exacts supprimés ; PK/grain dupliqués rejetés ;
- notes numériques hors [0,20] rejetées ; `ABS` conservé explicitement ;
- absences invalides rejetées ; références étrangères inconnues rejetées ;
- normalisation des champs texte ; traçabilité des rejets.

**Bilan (avant/après)** :
| Source | Lignes initiales | Lignes conservées | Lignes rejetées | Doublons exacts supprimés |
|---|---:|---:|---:|---:|
| Filieres | 4 | 4 | 0 | 0 |
| Etudiants | 240 | 240 | 0 | 0 |
| Modules | 80 | 80 | 0 | 0 |
| Periodes | 5 | 5 | 0 | 0 |
| Inscriptions | 1206 | 1200 | 2 | 4 |
| Notes | 4805 | 4795 | 6 | 4 |
| Assiduite | 4803 | 4794 | 6 | 3 |
| Examens | 3842 | 3838 | 2 | 2 |
| **Total** | **14985** | **14956** | **16** | **13** |

*Note : 14985 − 14956 = 29 lignes retirées = 16 rejetées + 13 doublons exacts supprimés.*

**Contrôles après nettoyage** : 0 clé primaire nulle/dupliquée, 0 doublon exact résiduel, 0 référence orpheline, 0 doublon de grain, 0 note hors limite, 0 incohérence d’assiduité. `ABS` conservés : 6 (NoteTP) + 3 (NoteExamen).

## 4. Partie B — ETL Pentaho (staging)
**Transformations** (1 par source, `03_Pentaho_ETL/stg_*.ktr`) :
- Lecture Excel nettoyé (POI, feuille `Sheet1`) → validation JS (PK null, bornes notes, ABS accepté pour NoteTP/NoteExamen, numériques invalides, absences négatives/supérieures séances) → routage Valide/Rejet.
- Chargement `stg.*` avec **truncate** (idempotence/rejeu sans doublon) ; rejets vers `etl.Rejets` avec motif.
- Journalisation dans `etl.LogBatch`.

**Preuve d’exécution (Pan)** : 8/8 transformations SUCCÈS, total **14956 lues / 14956 chargées / 0 rejet** (les données étaient déjà nettoyées en Partie A ; les contrôles de rejet sont câblés dans les flux).

**Contrôle SQL staging** : comptages conformes, 0 doublon PK, 0 rejet, ABS conservés (6/3).

## 5. Partie C — Data Warehouse SQL Server
**Modèle** : constellation (2 faits, 4 dimensions partagées).

| Table | Grain | Clé métier |
|---|---|---|
| `FactInscription` | 1 inscription étudiant×période | `IDInscriptionSource` |
| `FactResultatModule` | 1 inscription×module | (`IDInscriptionSource`, `ModuleKey`) |
| `DimFiliere/Etudiant/Module/Periode` | dimension | Code métier |

**Choix de consolidation** : notes CC/TP, examen et assiduité regroupés dans `FactResultatModule` (même grain inscription×module) pour simplifier l’analyse et éviter des faits redondants ; traçabilité des IDs sources conservée.

**Règle métier** : `NoteFinaleModule = 0.30*CC + 0.20*TP + 0.50*Examen` uniquement si les 3 notes sont numériques présentes (non ABS, non NULL). Sinon NULL. `ABS` => statut ABS, note numérique NULL.

**Chargement PDI** : `dim_*.ktr`, `fact_inscription.ktr`, `fact_resultat_module.ktr` (Insert/Update, lookups clés substituts, références absentes -> rejets). Job maître `JB_Master_CampusPulse.kjb` (staging→dims→faits).

**Preuve (exécution réelle + contrôles SQL)** :
- DimFiliere 4, DimEtudiant 240, DimModule 80, DimPeriode 5, FactInscription 1200, FactResultatModule 4800.
- Réconciliation grain : Notes 4795 / Examens 3838 / Assiduite 4794 / UNION 4800 = FactResultatModule 4800.
- 0 orphelin, 0 note hors intervalle, 0 absence incohérente, 0 rejet DW.
- ABS statut : TP=6, Examen=3. S5 : 960 lignes, examen NULL=960, finale NULL=960.

**Idempotence / rejeu** : truncate staging + upsert dims/faits ; rerun = mêmes comptages. **Job maître Kitchen exécuté end-to-end** : toutes entrées `[true]`, 0 erreur (log `03_Pentaho_ETL/logs/run_master_kitchen.log`).

## 6. Partie D — Analyse OLAP (Power BI)
**Modèle sémantique** : vues `vw_Dim*`, `vw_FactInscription`, `vw_FactResultatModule` (source SQL Server `localhost,1435/CampusPulse_DW`).

**Hiérarchies** :
- Filière / Semestre / Module (`NomFiliere > CodeSemestre > CodeModule`)
- Temps académique (`AnneeUniversitaire > CodeSemestre > CodePeriode`)

**Mesures DAX** : Nb Inscriptions, Nb Étudiants, Moyennes CC/TP/Examen/Finale, Moyenne Semestre Pondérée (coefficients), Taux Absence, Taux Réussite module (finale>=12).

**Captures :**

### Modèle relationnel (Power BI)
![Modèle relationnel Power BI](../04_PowerBI/modele_relation.png)

### Hiérarchies
![Hiérarchie Filière/Module](../04_PowerBI/hierarchie_filiere_module.png)

![Hiérarchie Temps](../04_PowerBI/hierarchie_temps.png)

### Dashboard / vue globale
![Vue globale Power BI](../04_PowerBI/vue_globale.png)

**Vérification chiffres (SQL de référence)** :
| Semestre | Étudiants | Admis (moy>=12) | Moy. des moyennes |
|---|---:|---:|---:|
| S1 | 240 | 85 | 10.98 |
| S2 | 240 | 89 | 11.14 |
| S3 | 240 | 102 | 11.38 |
| S4 | 240 | 97 | 11.48 |
| S5 | 240 | 0 | NULL (en cours) |

**Lecture** : progression légère des moyennes de S1 à S4 ; S5 non évalué (pas d’examen final). Les écarts par filière/module sont à analyser via les filtres du dashboard.

## 7. Partie E — Reporting Pentaho Report Designer
**Connexion JDBC (PRD/PDI)** : `jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;encrypt=true;trustServerCertificate=true;integratedSecurity=true`, driver `com.microsoft.sqlserver.jdbc.SQLServerDriver` (instance SQL Server `CAMPUSPULSE`, port 1435).

**Requêtes SQL (testées sur le DW)** :
- `05_Pentaho_Reporting/rapport1_performance_academique.sql` : performance par année/semestre/filière (paramètres `p_annee`, `p_semestre`).
- `05_Pentaho_Reporting/rapport2_module_assiduite.sql` : résultats par module et assiduité (paramètres `p_filiere`, `p_semestre`).

**Rapports livrés (générés, rendus headless, vérifiés)** :
| Rapport | Fichiers | Format | Paramètres (dropdown SQL) | Contenu |
|---|---|---|---|---|
| Rapport 1 — Performance académique | `Rapport1_Performance_Academique.prpt` (8 440 o) / `.pdf` (70 815 o, 1 page) | A4 paysage | `p_annee` (TOUTES/2024-2025/2025-2026/2026-2027), `p_semestre` (TOUS/S1-S5) | Tableau groupé Année→Semestre (Code filière, Filière, Inscriptions, Moyenne finale, Taux absence, Modules admis/évalués, Taux réussite) + barres comparatives par filière (S1-S5) ; S5 = n.d./0 |
| Rapport 2 — Résultats par module et assiduité | `Rapport2_Module_Assiduite.prpt` (8 821 o) / `.pdf` (97 078 o, 4 pages) | A4 portrait, 1 filière/page | `p_filiere` (TOUTES/ENER/INDUS/INFO/LOG), `p_semestre` (TOUS/S1-S5) | 11 colonnes (Module, Libellé, Coef., Eff., Moy. CC/TP/exam/finale, Taux abs., Abs. exam., Taux réussite) ; graphique taux d'absence par module ; S5 = n.d. |

**Vérification SQL vs PDF (preuve `05_Pentaho_Reporting/verification_rapports.md`)** :
- Rapport 1 : **20/20 lignes conformes** (4 filières × 5 semestres). Totaux : 1 200 inscriptions, 3 815 modules évalués, 1 567 admis. Filtre 2025-2026/S3 : **4/4 conforme**.
- Rapport 2 : **80/80 lignes conformes** (720 valeurs contrôlées). 4 filières × 4 modules × 5 semestres = 4 800 lignes résultat. 8 687 absences / 72 024 séances = 12,06 %, 3 ABS examen. Filtre INFO/S4 : **4/4 conforme** (462 absences / 3 548 séances = 13,02 %, moyenne finale 11,55).
- Contrôles techniques : JDBC SQL Server + URL CampusPulse_DW (port 1435), requête embarquée identique au `.sql`, 2 paramètres dropdown SQL, graphique `BarChartExpression`, numérotation `Page $(PageofPages)`, `dataschema` vide, aucun fichier de données embarqué.
- Conclusion : **CONFORME**.

**Reproductibilité / artefacts** : génération `scripts/generer_prpt.py` ; rendu `scripts/render_prpt.py` + `scripts/PrdRender.java` ; vérification `scripts/verifier_rapports.py` ; aperçus `apercus/R1_page1.png`, `apercus/R2_page1..4.png`, `apercus/R1_filtre_page1.png`, `apercus/R2_filtre_page1.png`.

## 8. Partie F — Data Mining (classification)
**Unité statistique** : inscription (étudiant×semestre), grain `IDInscriptionSource` (cohérent avec la décision semestrielle).

**Jeu** : historique S1–S4 = 960 inscriptions labellisées ; test/prédiction cible S5 = 240.  
**Label** : `Admis` si moyenne semestrielle pondérée >= 12, sinon `Non admis` (S1–S4 uniquement).

**Features (pré-fin-semestre, sans fuite)** : TypeBac, Ville, CodeFiliere, CodeSemestre, TotalAbsences, TotalSeances, TauxAbsence, MoyCC, MoyTP, NbAbsCC, NbAbsTP, NbCCManquant, NbTPManquant, NbModules.  
**Exclus** : NoteExamen, NoteFinaleModule, MoyenneSemestrePonderee, décision.

**Protocole temporel** : Train = S1–S3 (720), Test = S4 (240).

**Comparaison modèles** :
| Modèle | Accuracy | F1 Admis | F1 Non admis |
|---|---:|---:|---:|
| Baseline_majorite | 0.5958 | 0.0000 | 0.7467 |
| DecisionTree | 0.9333 | 0.9175 | 0.9441 |
| RandomForest | 0.9333 | 0.9158 | 0.9448 |
| LogisticRegression | 0.9333 | 0.9167 | 0.9444 |

**Matrice de confusion (S4, RandomForest)** : TP=87, FN=10, FP=6, TN=137.  
**Modèle retenu** : RandomForest_v1 (robuste, bon compromis). Performance élevée cohérente avec la forte corrélation CC/TP–résultat, mais à interpréter avec prudence (données fictives).

## 9. Partie G — Prédiction S5 et réintégration
- Modèle final ré-entraîné sur S1–S4 complet (960).
- **240 inscriptions S5 prédites** : 119 Admis / 121 Non admis, avec `Score_Confiance`, modèle, date, période de référence.
- Fichier : `06_DataMining/predictions_S5.csv`.
- **Réintégration DW via PDI** : `load_predictions_s5.ktr` -> `dbo.FactPredictionResultat` (240 lignes vérifiées en SQL).
- Extension régression numérique de moyenne finale : non réalisée (option CDC).

## 10. Questions d’analyse (synthèse)
- **DW vs Excel** : centralisation, qualité contrôlée, historisation, requêtes performantes, source unique pour BI/ML.
- **Rôle Pentaho** : extraction/transformations/contrôles/chargement reproductible ; le SQL manuel d’INSERT n’a pas été utilisé pour alimenter le DW.
- **Dimension/Fait/Mesure** : dimension = axe d’analyse (qui/où/quand/quoi) ; fait = événement mesuré (grain) ; mesure = valeur numérique agrégée.
- **Power BI sur DW** : modèle stable, cohérent, performant, indépendant des fichiers sources.
- **OLAP vs ML** : OLAP décrit/agrège l’observé ; ML prédit une issue non observée.
- **Fuite d’info** : utiliser la note d’examen finale pour prédire S5 donnerait une performance trompeuse (information future/inaccessible).
- **Modèle globalement bon mais faible sur une classe** : vérifier déséquilibre, coût des erreurs, rappel/précision par classe.
- **Valeurs manquantes S5** : imputation (médiane/mode) + indicateurs de manquant, sans utiliser de données post-examen.
- **Dérive** : changement de règles, comportements, population, qualité de saisie.
- **Observé vs prédit** : colonnes/étiquettes distinctes (`Classe_Predite`, score, date, modèle) + mention “prédiction fictive”.

## 11. Limites
- Données **fictives** ; résultats à usage pédagogique uniquement. Aucune décision individuelle réelle ne doit s'appuyer sur ces prédictions.
- S5 sans vérité terrain (examen non réalisé, notes finales NULL) : les 240 prédictions ne sont pas évaluables.
- Performance ML potentiellement optimiste sur données synthétiques (corrélation CC/TP → résultat) ; scores de confiance non calibrés.
- Valeurs manquantes résiduelles conservées (14 NoteCC, 11 NoteTP, 967 NoteExamen, 985 finales NULL dont S5 ; 6 NbSeances, 9 NbAbsences NULL) ; 9 `ABS` (6 TP, 3 examen) jamais convertis en 0.
- Extension optionnelle CDC (Partie G) non réalisée : **régression numérique de la moyenne finale** (seule la classification binaire Admis/Non admis est livrée).
- Rendu PDF des rapports PRD effectué en mode headless (scripts) ; ouverture interactive possible dans l'IDE Pentaho Report Designer.

## 12. Reproductibilité
1. Scripts SQL `02_SQL_Server/scripts/01` à `09`.
2. `Kitchen.bat /file:C:\CampusPulse\03_Pentaho_ETL\JB_Master_CampusPulse.kjb /level:Basic`
3. `python 06_DataMining/campuspulse_ml.py`
4. `Pan.bat /file:C:\CampusPulse\03_Pentaho_ETL\load_predictions_s5.ktr /level:Basic`
5. Rafraîchir Power BI (`04_PowerBI/CampusPulse.pbix`).
6. (Option) Régénérer/rendre/vérifier les rapports PRD : `python 05_Pentaho_Reporting/scripts/generer_prpt.py`, puis `python 05_Pentaho_Reporting/scripts/render_prpt.py`, puis `python 05_Pentaho_Reporting/scripts/verifier_rapports.py`.

**Livrables de synthèse** : `08_Rapport/Rapport_Final_CampusPulse.pdf` (rapport final, 12 pages), `07_Integration/README.md` (flux de réintégration + pointeur rapport final), `07_Integration/Rapport_Final_CampusPulse.pdf` (copie livrable CDC).

**Dépôt** : https://github.com/maha-mrrk/CampusPulse (sources brutes/nettoyées exclues par `.gitignore`).
