# Phase 3 — Power BI (préparation / guide pas à pas)

## 1) Prérequis
- SQL Server instance `localhost,1435` (service `MSSQL$CAMPUSPULSE`) en marche.
- Base `CampusPulse_DW` alimentée par PDI (Phases 1-2).
- Power BI Desktop installé.

## 2) Vues SQL à utiliser (modèle sémantique)
Exécuter (déjà fait) : `02_SQL_Server/scripts/08_vues_powerbi.sql`
Vues recommandées comme sources Power BI :
- `dbo.vw_DimFiliere` (dimension)
- `dbo.vw_DimEtudiant` (dimension)
- `dbo.vw_DimModule` (dimension)
- `dbo.vw_DimPeriode` (dimension)
- `dbo.vw_FactInscription` (fait inscription)
- `dbo.vw_FactResultatModule` (fait résultat module, enrichi)
- `dbo.vw_MoyenneSemestre` (vue de vérification moyenne pondérée ; optionnel en import)

> Préférer les vues aux tables brutes pour stabiliser le modèle sémantique.

## 3) Connexion Power BI (pas à pas)
1. Ouvrir **Power BI Desktop**.
2. **Accueil > Obtenir les données > SQL Server**.
3. Serveur : `localhost,1435` | Base : `CampusPulse_DW`.
4. Mode **Import** (recommandé pour le projet). Cliquer OK.
5. Sélectionner les vues `vw_DimFiliere`, `vw_DimEtudiant`, `vw_DimModule`, `vw_DimPeriode`, `vw_FactInscription`, `vw_FactResultatModule`.
6. Cliquer **Transformer les données** (Power Query) pour vérifications rapides : types (dates, décimaux), pas de lignes d'erreur. Ne pas modifier les valeurs ABS/NULL.
7. **Fermer & appliquer**.

## 4) Modèle sémantique (relations)
Créer/vérifier les relations (cardinalité 1:* , filtre sens unique) :
- `vw_DimEtudiant[EtudiantKey]` 1 --- * `vw_FactInscription[EtudiantKey]`
- `vw_DimFiliere[FiliereKey]`  1 --- * `vw_FactInscription[FiliereKey]`
- `vw_DimPeriode[PeriodeKey]`  1 --- * `vw_FactInscription[PeriodeKey]`
- `vw_DimEtudiant[EtudiantKey]` 1 --- * `vw_FactResultatModule[EtudiantKey]`
- `vw_DimFiliere[FiliereKey]`  1 --- * `vw_FactResultatModule[FiliereKey]`
- `vw_DimModule[ModuleKey]`    1 --- * `vw_FactResultatModule[ModuleKey]`
- `vw_DimPeriode[PeriodeKey]`  1 --- * `vw_FactResultatModule[PeriodeKey]`

Masquer les clés techniques (*Key) dans la vue rapport.

## 5) Hiérarchies (>=2)
- **H1 Filière / Module** (dans `vw_DimModule` ou dimension dédiée) : `CodeFiliere` (ou NomFiliere) > `CodeSemestre` > `CodeModule/LibelleModule`.
- **H2 Temps académique** (`vw_DimPeriode`) : `AnneeUniversitaire` > `CodeSemestre` > `CodePeriode`.
(Optionnel H3 : Departement > NomFiliere > LibelleEtudiant)

## 6) Mesures DAX (à créer)
Créer une table de mesures `Mesures` (Accueil > Entrer des données, table vide nommée Mesures).

```DAX
Nb Inscriptions = DISTINCTCOUNT(vw_FactInscription[IDInscriptionSource])

Nb Etudiants = DISTINCTCOUNT(vw_FactResultatModule[CodeEtudiant])

Nb Resultats Module = COUNTROWS(vw_FactResultatModule)

Moyenne Note Finale = AVERAGE(vw_FactResultatModule[NoteFinaleModule])

Moyenne CC = AVERAGE(vw_FactResultatModule[NoteCC])
Moyenne TP = AVERAGE(vw_FactResultatModule[NoteTP])
Moyenne Examen = AVERAGE(vw_FactResultatModule[NoteExamen])

Moyenne Semestre Pondérée = 
DIVIDE(
    SUMX(vw_FactResultatModule, vw_FactResultatModule[NoteFinaleModule] * RELATED(vw_DimModule[Coefficient])),
    SUMX(FILTER(vw_FactResultatModule, NOT ISBLANK(vw_FactResultatModule[NoteFinaleModule])), RELATED(vw_DimModule[Coefficient]))
)

Taux Absence = DIVIDE(SUM(vw_FactResultatModule[NbAbsences]), SUM(vw_FactResultatModule[NbSeances]))

Nb Modules Evalues = CALCULATE(COUNTROWS(vw_FactResultatModule), NOT ISBLANK(vw_FactResultatModule[NoteFinaleModule]))

Nb Modules Admis = CALCULATE(COUNTROWS(vw_FactResultatModule), vw_FactResultatModule[NoteFinaleModule] >= 12)

Taux Reussite Module = DIVIDE([Nb Modules Admis], [Nb Modules Evalues])

Nb Absences = SUM(vw_FactResultatModule[NbAbsences])
Nb Seances = SUM(vw_FactResultatModule[NbSeances])
```

> Note : la moyenne semestrielle "officielle" (niveau étudiant-semestre) se vérifie avec `vw_MoyenneSemestre`. La mesure DAX ci-dessus est une moyenne pondérée au niveau des lignes filtrées (équivalente quand le filtre identifie un étudiant+semestre). Pour un KPI global, préférer une mesure moyenne des moyennes étudiantes si demandé.

Mesure alternative (moyenne des moyennes par étudiant/semestre) :
```DAX
Moyenne Semestre (Etudiant) = 
AVERAGEX(
    SUMMARIZE(vw_FactResultatModule, vw_DimEtudiant[CodeEtudiant], vw_DimPeriode[CodeSemestre], vw_DimPeriode[AnneeUniversitaire]),
    [Moyenne Semestre Pondérée]
)
```

## 7) Visuels (>= 6) + filtres (>= 2)
Page 1 "Vue globale" :
1. **Cartes KPI** : Nb Etudiants, Nb Inscriptions, Moyenne Note Finale, Taux Absence.
2. **Histogramme groupé** : Moyenne Note Finale par `AnneeUniversitaire/CodeSemestre` (axe = hiérarchie H2).
3. **Barres** : Taux Reussite Module par `NomFiliere`.
4. **Courbe** : Moyenne Note Finale par CodeSemestre (S1-S5) pour voir la tendance.
5. **Matrice** : NomFiliere x CodeSemestre avec Moyenne Note Finale / Taux Absence (drill-down H1/H2).
6. **Donut/Barres** : répartition StatutExamen (NOTE/ABS/NULL) ou volume par filière.
7. (bonus) **Table** : top modules faible moyenne.

Filtres (segments/slicers) :
- Slicer `AnneeUniversitaire`
- Slicer `NomFiliere`
- (optionnel) Slicer `CodeSemestre`, `StatutPeriode`

## 8) Vérification des chiffres (SQL vs Power BI)
Référence SQL (déjà vérifiée) :
- S1 : 240 étudiants, 85 admis (moyenne pondérée >=12), moyenne des moyennes = 10.98
- S2 : 240, 89 admis, 11.14
- S3 : 240, 102 admis, 11.38
- S4 : 240, 97 admis, 11.48
- S5 : 240, 0 admis (pas de finale), moyenne NULL

Requêtes de contrôle :
```sql
-- total faits
SELECT COUNT(*) FROM dbo.FactResultatModule; -- 4800
SELECT COUNT(*) FROM dbo.FactInscription;    -- 1200

-- taux absence global
SELECT CAST(SUM(NbAbsences)*1.0/NULLIF(SUM(NbSeances),0) AS decimal(7,4)) FROM dbo.FactResultatModule;

-- moyenne finale globale (modules évalués)
SELECT CAST(AVG(NoteFinaleModule) AS decimal(5,2)) FROM dbo.FactResultatModule WHERE NoteFinaleModule IS NOT NULL;
```
Comparer ces chiffres aux cartes KPI Power BI (mêmes filtres = mêmes nombres).

## 9) Livrables à produire (manuel)
- `04_PowerBI/CampusPulse.pbix`
- Captures : modèle (relations), page dashboard, hiérarchies, mesures.
- Une note d'analyse écrite (tendances/écarts) dans le rapport.

## 10) Limites
- S5 : aucune note examen/finale (normal, semestre en cours). Les visuels doivent l'indiquer.
- ABS : exclu du calcul numérique (pas converti en 0).
- Données fictives (à mentionner dans le rapport).
