# CampusPulse — Modèle dimensionnel (DW)

## Choix de modèle
- **Constellation (schéma en flocon/constellation simple)** : 2 tables de faits partageant les mêmes dimensions conformes (`DimEtudiant`, `DimFiliere`, `DimModule`, `DimPeriode`).
- Justification : les analyses demandent des vues par étudiant, filière, module, période/semestre/année (CDC Partie C/D). Deux processus métier distincts -> deux faits :
  1. **Inscription** (processus administratif)
  2. **Résultat module** (processus pédagogique : CC/TP/examen/assiduité)

## Grains
| Table | Grain (1 ligne =) | Clé métier / unicité |
|---|---|---|
| `dbo.FactInscription` | une inscription d'un étudiant à une période | `IDInscriptionSource` (UNIQUE) |
| `dbo.FactResultatModule` | un résultat d'un étudiant (inscription) pour un module | (`IDInscriptionSource`, `ModuleKey`) UNIQUE |

## Dimensions
| Dimension | Clé substitut | Clé métier | Attributs |
|---|---|---|---|
| `DimFiliere` | `FiliereKey` (IDENTITY) | `CodeFiliere` | NomFiliere, Departement |
| `DimEtudiant` | `EtudiantKey` | `CodeEtudiant` | LibelleEtudiant, Ville, TypeBac, DateEntree, CodeFiliere |
| `DimModule` | `ModuleKey` | `CodeModule` | LibelleModule, CodeSemestre, Coefficient, Credits, CodeFiliere |
| `DimPeriode` | `PeriodeKey` | `CodePeriode` | AnneeUniversitaire, CodeSemestre, DateDebut, DateFin, Statut |

## Faits et mesures
### FactInscription
- FK : EtudiantKey, FiliereKey, PeriodeKey
- Mesures/attributs : NombreInscriptions (1), DateInscription, StatutInscription

### FactResultatModule
- FK : EtudiantKey, FiliereKey, ModuleKey, PeriodeKey
- Mesures : NoteCC, NoteTP, NoteExamen, NoteFinaleModule, NbSeances, NbAbsences, TauxAbsence
- Attributs : StatutCC/TP/Examen (NOTE/ABS/NULL), IDs sources (traçabilité)
- Règle métier : `NoteFinaleModule = 0.30*NoteCC + 0.20*NoteTP + 0.50*NoteExamen` uniquement si les 3 notes sont numériques présentes (non ABS, non NULL). Sinon NULL.
- `ABS` : conservé en statut (`Statut*=ABS`), la note numérique reste NULL (jamais converti en 0).

## Décision de consolidation (note d'architecture)
Le CDC mentionne notes CC/TP, assiduité et examens finaux. Le modèle regroupe ces informations dans **une seule fact** `FactResultatModule` (grain inscription×module) plutôt que 3 facts séparées (Fact_Notes/Fact_Assiduite/Fact_Examens), car :
- même grain (inscription × module),
- simplifie les jointures Power BI / rapports,
- évite la multiplication de faits à grain identique.
Les examens finaux S5 sont absents (NULL) conformément à la règle métier. Aucun "résultat semestriel" n'est matérialisé en fact séparée : la moyenne semestrielle se calcule (vue SQL / mesure DAX) à partir de `FactResultatModule` pondérée par `DimModule.Coefficient`.

## Schéma (texte)
DimFiliere 1---N FactInscription N---1 DimEtudiant
DimPeriode 1---N FactInscription
DimFiliere 1---N FactResultatModule N---1 DimEtudiant
DimPeriode 1---N FactResultatModule N---1 DimModule

## DDL
- `02_SQL_Server/scripts/01_creation_schemas.sql`
- `02_SQL_Server/scripts/02_creation_tables_staging.sql`
- `02_SQL_Server/scripts/03_creation_tables_dw.sql` (dimensions + faits)
- `02_SQL_Server/scripts/05_creation_tables_etl.sql` (LogBatch/Rejets)
