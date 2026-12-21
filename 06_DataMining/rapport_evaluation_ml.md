# Rapport d'évaluation — Data Mining CampusPulse (Parties F & G)

## 1. Unité statistique
- **Grain choisi : inscription (étudiant × période/semestre)** = 1 ligne par `IDInscriptionSource`.
- Justification : la décision académique (Admis/Non admis) est portée au niveau semestre ; les features (CC/TP/assiduité) sont agrégées par inscription à partir des résultats module. Le S5 est disponible au même grain.

## 2. Jeu de données
- Source : `CampusPulse_DW` (vues/faits alimentés par PDI).
- Historique labellisé : **S1-S4 uniquement** (semestres clôturés), 960 inscriptions.
- Jeu de prédiction : **S5** (2026-2027, semestre en cours), 240 inscriptions.
- Répartition historique : S1 85/155 (Admis/Non admis), S2 89/151, S3 102/138, S4 97/143.

## 3. Variable cible (label)
- `Classe = Admis` si `MoyenneSemestrePonderee >= 12`, sinon `Non admis`.
- Moyenne semestrielle pondérée par coefficients (règle CDC) calculée sur les modules avec note finale disponible.
- **La cible n'est jamais utilisée comme feature.**

## 4. Features (autorisées avant fin de semestre) — aucune fuite
Features utilisées :
- Profil : `TypeBac`, `Ville`, `CodeFiliere`, `CodeSemestre`
- Assiduité (agrégée inscription) : `TotalAbsences`, `TotalSeances`, `TauxAbsence`
- Contrôle continu / TP (avant examen final) : `MoyCC`, `MoyTP`, `NbAbsCC`, `NbAbsTP`, `NbCCManquant`, `NbTPManquant`, `NbModules`

Features **exclues** (fuite / fin de semestre) : `NoteExamen`, `NoteFinaleModule`, `MoyenneSemestrePonderee`, décision finale, toute variable post-examen.

## 5. Prétraitement
- Numériques : imputation médiane.
- Catégorielles : imputation mode + OneHotEncoder (`handle_unknown=ignore`).
- Pas de mise à l'échelle obligatoire pour arbres ; pipeline sklearn utilisé.

## 6. Protocole d'évaluation temporel
- **Train = S1+S2+S3** (720 inscriptions, périodes antérieures)
- **Test = S4** (240 inscriptions, période postérieure)
- Justification : simule un déploiement réel (apprendre sur passé, tester sur futur). Pas de split aléatoire comme référence principale.

## 7. Modèles comparés (>=2, dont arbre/RF)
| Modèle | Accuracy | Precision Admis | Recall Admis | F1 Admis | Precision NonAdmis | Recall NonAdmis | F1 NonAdmis |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline_majorite | 0.5958 | 0.0000 | 0.0000 | 0.0000 | 0.5958 | 1.0000 | 0.7467 |
| DecisionTree | 0.9333 | 0.9175 | 0.9175 | 0.9175 | 0.9441 | 0.9441 | 0.9441 |
| RandomForest | 0.9333 | 0.9355 | 0.8969 | 0.9158 | 0.9320 | 0.9580 | 0.9448 |
| LogisticRegression | 0.9333 | 0.9263 | 0.9072 | 0.9167 | 0.9379 | 0.9510 | 0.9444 |

## 8. Matrice de confusion (test S4, RandomForest)
|  | Pred Admis | Pred NonAdmis |
|---|---:|---:|
| Réel Admis | 87 | 10 |
| Réel NonAdmis | 6 | 137 |

- Faux négatifs (Admis prédits Non admis) : 10 — risque de sous-estimer des étudiants admis.
- Faux positifs (Non admis prédits Admis) : 6 — risque de manquer des étudiants en difficulté.

## 9. Modèle retenu
- **RandomForest_v1** (200 arbres, max_depth=6). Bon compromis précision/rappel, robuste.
- Modèle final ré-entraîné sur tout l'historique S1-S4 (960 lignes) pour prédire S5.

## 10. Prédictions S5 (Partie G)
- 240 inscriptions S5 prédites.
- Résultat : **119 Admis / 121 Non admis**.
- Chaque ligne contient : `IDInscriptionSource`, classe prédite, `Score_Confiance`, modèle, date, période de référence.
- Fichier : `06_DataMining/predictions_S5.csv`
- Chargement DW via PDI : `03_Pentaho_ETL/load_predictions_s5.ktr` -> table `dbo.FactPredictionResultat` (240 lignes chargées, vérifié).

## 11. Limites / biais
- Données **fictives** : les performances ne garantissent pas un comportement identique en production.
- Corrélation forte CC/TP ↔ résultat final (attendue par la règle métier) : performance élevée mais à interpréter avec prudence.
- Pas de variable socio-économique fine ; Ville/TypeBac peuvent introduire des biais.
- S5 : prédiction réalisée avant examen final ; la vérité terrain n'existe pas encore.
- Les scores de confiance ne sont pas des probabilités calibrées.
- **Usage interdit pour décision individuelle réelle.**

## 12. Reproductibilité
- Script : `06_DataMining/campuspulse_ml.py`
- Sorties : `comparaison_modeles.csv`, `confusion_matrix_test_S4.csv`, `predictions_S5.csv`, `resume_ml.json`
- Dépendances : pandas, numpy, scikit-learn.
