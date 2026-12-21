# Vérification des rapports Pentaho Report Designer vs Data Warehouse

Date de vérification : 21/12/2026 — base `CampusPulse_DW` (SQL Server 2022 Express, instance `CAMPUSPULSE`, port 1435), connexion ODBC Driver 17 (authentification Windows).

Méthode : la requête SQL embarquée dans chaque `.prpt` (fichier `datasources/sql-ds.xml`) est exécutée directement sur le DW avec les mêmes paramètres que le rendu PDF ; le texte du PDF exporté est ensuite extrait (pymupdf) et chaque ligne du tableau est comparée colonne par colonne à la valeur SQL. Le rendu des `.prpt` est produit par le moteur Pentaho Reporting 9.4 en mode headless (`scripts/PrdRender.java`).

## 1. Rapport 1 — Performance académique par année, semestre et filière

- Fichiers : `Rapport1_Performance_Academique.prpt` (8 440 octets) → `Rapport1_Performance_Academique.pdf` (70 815 octets  **1 page(s)**  A4 portrait  producteur PDF : iText 2.1.7 by 1T3XT)
- Paramètres par défaut : `p_annee = TOUTES`, `p_semestre = TOUS` (listes déroulantes alimentées par `SELECT 'TOUTES' UNION ALL SELECT DISTINCT AnneeUniversitaire FROM dbo.DimPeriode`, idem pour les semestres).
- Lignes attendues par la requête SQL : **20** (4 filières × 5 semestres) — lignes lues dans le PDF : **20** — lignes conformes : **20 / 20**.

| Semestre | Code | Filière | Inscrits | Moyenne finale | Taux d'absence | Modules admis | Modules évalués | Taux de réussite | PDF = SQL |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|
| S1 | ENER | Énergie et environnement | 60 | 11,56 | 11,97 % | 110 | 235 | 46,81 % | OK |
| S1 | INDUS | Génie industriel | 60 | 10,43 | 13,41 % | 72 | 238 | 30,25 % | OK |
| S1 | INFO | Informatique et données | 60 | 10,71 | 13,18 % | 80 | 239 | 33,47 % | OK |
| S1 | LOG | Logistique et systèmes | 60 | 11,11 | 12,75 % | 94 | 237 | 39,66 % | OK |
| S2 | ENER | Énergie et environnement | 60 | 11,62 | 11,72 % | 111 | 240 | 46,25 % | OK |
| S2 | INDUS | Génie industriel | 60 | 10,72 | 13,64 % | 86 | 240 | 35,83 % | OK |
| S2 | INFO | Informatique et données | 60 | 11,04 | 12,57 % | 94 | 238 | 39,50 % | OK |
| S2 | LOG | Logistique et systèmes | 60 | 11,24 | 12,10 % | 96 | 238 | 40,34 % | OK |
| S3 | ENER | Énergie et environnement | 60 | 11,92 | 10,77 % | 115 | 237 | 48,52 % | OK |
| S3 | INDUS | Génie industriel | 60 | 10,92 | 11,99 % | 87 | 240 | 36,25 % | OK |
| S3 | INFO | Informatique et données | 60 | 11,12 | 12,44 % | 100 | 238 | 42,02 % | OK |
| S3 | LOG | Logistique et systèmes | 60 | 11,52 | 11,40 % | 105 | 239 | 43,93 % | OK |
| S4 | ENER | Énergie et environnement | 60 | 11,88 | 11,41 % | 115 | 240 | 47,92 % | OK |
| S4 | INDUS | Génie industriel | 60 | 10,91 | 13,67 % | 92 | 239 | 38,49 % | OK |
| S4 | INFO | Informatique et données | 60 | 11,55 | 13,02 % | 102 | 239 | 42,68 % | OK |
| S4 | LOG | Logistique et systèmes | 60 | 11,58 | 10,75 % | 108 | 238 | 45,38 % | OK |
| S5 | ENER | Énergie et environnement | 60 | n.d. | 9,82 % | 0 | 0 | n.d. | OK |
| S5 | INDUS | Génie industriel | 60 | n.d. | 12,67 % | 0 | 0 | n.d. | OK |
| S5 | INFO | Informatique et données | 60 | n.d. | 11,67 % | 0 | 0 | n.d. | OK |
| S5 | LOG | Logistique et systèmes | 60 | n.d. | 10,32 % | 0 | 0 | n.d. | OK |

- Contrôles d'agrégation : somme des inscriptions = **1200** (20 lignes × 60 inscriptions : chaque filière compte 20 étudiants inscrits à 3 modules par semestre, soit 60 inscriptions-semestre, × 4 filières × 5 semestres = 1200 inscriptions × 4 modules = 4800 lignes de faits) ; somme des modules évalués = **3815** (4800 lignes de `FactResultatModule` moins 985 notes finales NULL, toutes en S5) ; somme des modules admis = **1567**.
- Lecture S5 : la moyenne finale, le taux de réussite et les modules admis/évalués sont à `n.d.` / `0` car l'examen final n'est pas encore saisi (S5 en cours) ; le taux d'absence est renseigné.

**Test de filtre R1** (`p_annee = 2025-2026`, `p_semestre = S3`) : 4 lignes attendues, 4 lues dans `apercus/Test_R1_filtre_2025-2026_S3.pdf`, **4 / 4** conformes (ENER 11,92 / 10,77 %; INDUS 10,92 / 11,99 %; INFO 11,12 / 12,44 %; LOG 11,52 / 11,40 %).

## 2. Rapport 2 — Résultats par module et assiduité

- Fichiers : `Rapport2_Module_Assiduite.prpt` (8 821 octets) → `Rapport2_Module_Assiduite.pdf` (97 078 octets  **4 page(s)**  une filière par page  producteur PDF : iText 2.1.7 by 1T3XT)
- Paramètres par défaut : `p_filiere = TOUTES`, `p_semestre = TOUS` (listes : `TOUTES` + `SELECT CodeFiliere FROM dbo.DimFiliere` ; `TOUS` + `SELECT DISTINCT CodeSemestre FROM dbo.DimPeriode`).
- Lignes attendues par la requête SQL : **80** (4 filières × 4 modules × 5 semestres) — lignes lues dans le PDF : **80** — lignes conformes : **80 / 80**.

Extrait (10 premières lignes, ENER) :

| Filière | Sem. | Module | Libellé | Coef. | Eff. | CC | TP | Exam. | Finale | Taux abs. | Abs. exam. | Taux réussite | PDF = SQL |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| ENER | S1 | M_ENER_S1_01 | Mathématiques appliquées | 2,00 | 60 | 11,74 | 12,36 | 11,74 | 11,86 | 12,50 % | 0 | 50,00 % | OK |
| ENER | S1 | M_ENER_S1_02 | Algorithmique - ENER | 3,00 | 60 | 11,78 | 12,19 | 11,63 | 11,82 | 12,17 % | 0 | 49,15 % | OK |
| ENER | S1 | M_ENER_S1_03 | Communication professionnelle | 2,00 | 60 | 11,46 | 11,97 | 10,88 | 11,26 | 11,66 % | 0 | 42,11 % | OK |
| ENER | S1 | M_ENER_S1_04 | Méthodologie | 3,00 | 60 | 11,34 | 12,30 | 10,90 | 11,29 | 11,48 % | 0 | 45,76 % | OK |
| ENER | S2 | M_ENER_S2_01 | Statistiques | 2,00 | 60 | 11,75 | 12,61 | 11,75 | 11,92 | 10,62 % | 0 | 53,33 % | OK |
| ENER | S2 | M_ENER_S2_02 | Programmation - ENER | 3,00 | 60 | 11,43 | 12,00 | 11,33 | 11,50 | 11,85 % | 0 | 46,67 % | OK |
| ENER | S2 | M_ENER_S2_03 | Bases de données | 2,00 | 60 | 11,76 | 11,97 | 11,37 | 11,61 | 11,54 % | 0 | 43,33 % | OK |
| ENER | S2 | M_ENER_S2_04 | Gestion de projet | 3,00 | 60 | 11,07 | 12,17 | 11,37 | 11,44 | 12,89 % | 0 | 41,67 % | OK |
| ENER | S3 | M_ENER_S3_01 | Probabilités | 2,00 | 60 | 11,94 | 12,36 | 11,82 | 11,99 | 10,04 % | 0 | 44,07 % | OK |
| ENER | S3 | M_ENER_S3_02 | Systèmes d’information - ENER | 3,00 | 60 | 11,66 | 12,39 | 11,47 | 11,71 | 11,09 % | 0 | 50,00 % | OK |

Aucun écart sur les 80 lignes × 9 colonnes = **720 valeurs contrôlées**.

- Agrégats R2 (calculés sur les 80 lignes du rapport) : total absences = **8687**, total séances = **72024**, taux d'absence global = **12.06 %**, absences à l'examen (statut ABS) = **3**, somme des effectifs = **4800** (= 4800 lignes de faits).
- S5 : colonnes Examen, Finale, Taux de réussite et Abs. exam. à `n.d.` pour les 16 modules (examen non saisi) ; CC, TP et taux d'absence sont renseignés.

**Test de filtre R2** (`p_filiere = INFO`, `p_semestre = S4`) : 4 lignes attendues, 4 lues dans `apercus/Test_R2_filtre_INFO_S4.pdf`, **4 / 4** conformes. Totaux du filtre : 462 absences / 3548 séances = 13.02 % ; moyenne des moyennes finales des 4 modules = 11.55 / 20.

## 3. Contrôle technique des bundles `.prpt` (lisibilité / absence de saisie manuelle)

| Contrôle | Rapport 1 | Rapport 2 |
|---|:---:|:---:|
| Driver JDBC `com.microsoft.sqlserver.jdbc.SQLServerDriver` présent dans `datasources/sql-ds.xml` | OK | OK |
| URL JDBC `jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;encrypt=true;trustServerCertificate=true;integratedSecurity=true` | OK | OK |
| Requête SQL identique au `.sql` de référence (comparaison stricte) | OK | OK |
| Paramètres déclarés (`list-parameter`, listes déroulantes SQL) | OK (2 paramètres) | OK (2 paramètres) |
| Graphique à barres natif (`BarChartExpression` + `CategorySetDataCollector`) | OK | OK |
| Numérotation `Page $(PageofPages)` dans `styles.xml` | OK | OK |
| Dataschema vide : aucun champ alimenté manuellement | OK | OK |
| Aucun fichier de données embarqué (CSV/XLS/JSON/SQLite) dans le bundle | OK | OK |

- Entrées du bundle R1 : `mimetype, META-INF/manifest.xml, meta.xml, content.xml, datadefinition.xml, dataschema.xml, datasources/compound-ds.xml, datasources/sql-ds.xml, layout.xml, settings.xml, styles.xml`
- Entrées du bundle R2 : `mimetype, META-INF/manifest.xml, meta.xml, content.xml, datadefinition.xml, dataschema.xml, datasources/compound-ds.xml, datasources/sql-ds.xml, layout.xml, settings.xml, styles.xml`
- Les bundles ne contiennent que des fichiers XML de définition (layout, styles, requêtes SQL, paramètres) ; toutes les valeurs affichées proviennent de l'exécution JDBC sur `CampusPulse_DW`.

## 4. Aperçus PNG des PDF exportés

- `apercus/R1_page1.png` (page 1 / 1 de Rapport1_Performance_Academique.pdf)
- `apercus/R2_page1.png` (page 1 / 4 de Rapport2_Module_Assiduite.pdf)
- `apercus/R2_page2.png` (page 2 / 4 de Rapport2_Module_Assiduite.pdf)
- `apercus/R2_page3.png` (page 3 / 4 de Rapport2_Module_Assiduite.pdf)
- `apercus/R2_page4.png` (page 4 / 4 de Rapport2_Module_Assiduite.pdf)
- `apercus/R1_filtre_page1.png` (page 1 / 1 de Test_R1_filtre_2025-2026_S3.pdf)
- `apercus/R2_filtre_page1.png` (page 1 / 1 de Test_R2_filtre_INFO_S4.pdf)

## 5. Conclusion

**Résultat global : CONFORME** — R1 : 20/20 lignes conformes (défaut) + 4/4 (filtre) ; R2 : 80/80 lignes conformes (défaut) + 4/4 (filtre). Les chiffres des PDF exportés correspondent exactement aux requêtes SQL exécutées sur le Data Warehouse.

*Données fictives — usage pédagogique uniquement (ENSA Fès, projet BI & Data Mining CampusPulse).*
