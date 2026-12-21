USE CampusPulse_DW;
GO

CREATE OR ALTER VIEW dbo.vw_DimFiliere AS
SELECT FiliereKey, CodeFiliere, NomFiliere, Departement
FROM dbo.DimFiliere;
GO

CREATE OR ALTER VIEW dbo.vw_DimEtudiant AS
SELECT EtudiantKey, CodeEtudiant, LibelleEtudiant, Ville, TypeBac, DateEntree, CodeFiliere
FROM dbo.DimEtudiant;
GO

CREATE OR ALTER VIEW dbo.vw_DimModule AS
SELECT ModuleKey, CodeModule, LibelleModule, CodeSemestre, Coefficient, Credits, CodeFiliere
FROM dbo.DimModule;
GO

CREATE OR ALTER VIEW dbo.vw_DimPeriode AS
SELECT PeriodeKey, CodePeriode, AnneeUniversitaire, CodeSemestre, DateDebut, DateFin, Statut,
       CASE WHEN CodeSemestre IN ('S1','S2') THEN 1 WHEN CodeSemestre IN ('S3','S4') THEN 2 ELSE 3 END AS NiveauSemestre
FROM dbo.DimPeriode;
GO

CREATE OR ALTER VIEW dbo.vw_FactInscription AS
SELECT fi.FactInscriptionKey, fi.IDInscriptionSource, fi.EtudiantKey, fi.FiliereKey, fi.PeriodeKey,
       fi.DateInscription, fi.StatutInscription, fi.NombreInscriptions,
       e.CodeEtudiant, e.LibelleEtudiant, f.CodeFiliere, f.NomFiliere, p.CodePeriode, p.AnneeUniversitaire, p.CodeSemestre
FROM dbo.FactInscription fi
JOIN dbo.DimEtudiant e ON e.EtudiantKey = fi.EtudiantKey
JOIN dbo.DimFiliere f  ON f.FiliereKey  = fi.FiliereKey
JOIN dbo.DimPeriode p  ON p.PeriodeKey  = fi.PeriodeKey;
GO

CREATE OR ALTER VIEW dbo.vw_FactResultatModule AS
SELECT
    fr.FactResultatKey,
    fr.IDInscriptionSource,
    fr.EtudiantKey, e.CodeEtudiant, e.LibelleEtudiant,
    fr.FiliereKey, fil.CodeFiliere, fil.NomFiliere, fil.Departement,
    fr.ModuleKey, m.CodeModule, m.LibelleModule, m.CodeSemestre AS CodeSemestreModule, m.Coefficient, m.Credits,
    fr.PeriodeKey, p.CodePeriode, p.AnneeUniversitaire, p.CodeSemestre AS CodeSemestrePeriode, p.Statut AS StatutPeriode,
    fr.NoteCC, fr.NoteTP, fr.NoteExamen, fr.NoteFinaleModule,
    fr.StatutCC, fr.StatutTP, fr.StatutExamen,
    fr.NbSeances, fr.NbAbsences, fr.TauxAbsence,
    CASE WHEN fr.NoteFinaleModule IS NULL THEN NULL
         WHEN fr.NoteFinaleModule >= 12 THEN 'Admis module'
         ELSE 'Non admis module' END AS StatutModuleIndicatif
FROM dbo.FactResultatModule fr
JOIN dbo.DimEtudiant e ON e.EtudiantKey = fr.EtudiantKey
JOIN dbo.DimFiliere fil ON fil.FiliereKey = fr.FiliereKey
JOIN dbo.DimModule m ON m.ModuleKey = fr.ModuleKey
JOIN dbo.DimPeriode p ON p.PeriodeKey = fr.PeriodeKey;
GO

-- Vue moyenne semestrielle pondérée (calcul SQL de référence pour vérification Power BI)
CREATE OR ALTER VIEW dbo.vw_MoyenneSemestre AS
SELECT
    fr.EtudiantKey, e.CodeEtudiant, e.LibelleEtudiant,
    fr.FiliereKey, fil.CodeFiliere, fil.NomFiliere,
    fr.PeriodeKey, p.CodePeriode, p.AnneeUniversitaire, p.CodeSemestre,
    SUM(fr.NoteFinaleModule * m.Coefficient) / NULLIF(SUM(m.Coefficient),0) AS MoyenneSemestrePonderee,
    SUM(m.Coefficient) AS SommeCoefficients,
    SUM(CASE WHEN fr.NoteFinaleModule IS NULL THEN 1 ELSE 0 END) AS NbModulesSansFinale,
    COUNT(*) AS NbModules
FROM dbo.FactResultatModule fr
JOIN dbo.DimEtudiant e ON e.EtudiantKey = fr.EtudiantKey
JOIN dbo.DimFiliere fil ON fil.FiliereKey = fr.FiliereKey
JOIN dbo.DimModule m ON m.ModuleKey = fr.ModuleKey
JOIN dbo.DimPeriode p ON p.PeriodeKey = fr.PeriodeKey
GROUP BY fr.EtudiantKey, e.CodeEtudiant, e.LibelleEtudiant, fr.FiliereKey, fil.CodeFiliere, fil.NomFiliere,
         fr.PeriodeKey, p.CodePeriode, p.AnneeUniversitaire, p.CodeSemestre;
GO
