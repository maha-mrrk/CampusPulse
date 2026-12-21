USE CampusPulse_DW;
SET NOCOUNT ON;

PRINT '=== COMPTAGES DW ===';
SELECT 'DimFiliere' AS t, COUNT(*) AS n FROM dbo.DimFiliere
UNION ALL SELECT 'DimEtudiant', COUNT(*) FROM dbo.DimEtudiant
UNION ALL SELECT 'DimModule', COUNT(*) FROM dbo.DimModule
UNION ALL SELECT 'DimPeriode', COUNT(*) FROM dbo.DimPeriode
UNION ALL SELECT 'FactInscription', COUNT(*) FROM dbo.FactInscription
UNION ALL SELECT 'FactResultatModule', COUNT(*) FROM dbo.FactResultatModule;

PRINT '=== RECONCILIATION GRAIN ===';
SELECT COUNT(*) AS distinct_insc_module_notes FROM (SELECT DISTINCT LTRIM(RTRIM(IDInscription)) AS i, LTRIM(RTRIM(CodeModule)) AS m FROM stg.Notes) x;
SELECT COUNT(*) AS distinct_insc_module_exam FROM (SELECT DISTINCT LTRIM(RTRIM(IDInscription)) AS i, LTRIM(RTRIM(CodeModule)) AS m FROM stg.Examens) x;
SELECT COUNT(*) AS distinct_insc_module_ass FROM (SELECT DISTINCT LTRIM(RTRIM(IDInscription)) AS i, LTRIM(RTRIM(CodeModule)) AS m FROM stg.Assiduite) x;
SELECT COUNT(*) AS distinct_insc_module_union FROM (
  SELECT LTRIM(RTRIM(IDInscription)) i, LTRIM(RTRIM(CodeModule)) m FROM stg.Notes
  UNION
  SELECT LTRIM(RTRIM(IDInscription)), LTRIM(RTRIM(CodeModule)) FROM stg.Examens
  UNION
  SELECT LTRIM(RTRIM(IDInscription)), LTRIM(RTRIM(CodeModule)) FROM stg.Assiduite
) x;

PRINT '=== ORPHELINS / LOOKUPS ===';
SELECT COUNT(*) AS inscriptions_sans_etudiant FROM dbo.FactInscription fi LEFT JOIN dbo.DimEtudiant e ON e.EtudiantKey=fi.EtudiantKey WHERE e.EtudiantKey IS NULL;
SELECT COUNT(*) AS inscriptions_sans_periode FROM dbo.FactInscription fi LEFT JOIN dbo.DimPeriode p ON p.PeriodeKey=fi.PeriodeKey WHERE p.PeriodeKey IS NULL;
SELECT COUNT(*) AS resultats_sans_module FROM dbo.FactResultatModule fr LEFT JOIN dbo.DimModule m ON m.ModuleKey=fr.ModuleKey WHERE m.ModuleKey IS NULL;
SELECT COUNT(*) AS resultats_sans_etudiant FROM dbo.FactResultatModule fr LEFT JOIN dbo.DimEtudiant e ON e.EtudiantKey=fr.EtudiantKey WHERE e.EtudiantKey IS NULL;

PRINT '=== NOTES HORS INTERVALLE ===';
SELECT COUNT(*) AS n FROM dbo.FactResultatModule
WHERE (NoteCC IS NOT NULL AND (NoteCC < 0 OR NoteCC > 20))
   OR (NoteTP IS NOT NULL AND (NoteTP < 0 OR NoteTP > 20))
   OR (NoteExamen IS NOT NULL AND (NoteExamen < 0 OR NoteExamen > 20))
   OR (NoteFinaleModule IS NOT NULL AND (NoteFinaleModule < 0 OR NoteFinaleModule > 20));

PRINT '=== ABSENCES INCOHERENTES ===';
SELECT COUNT(*) AS n FROM dbo.FactResultatModule
WHERE NbAbsences < 0 OR NbSeances < 0 OR (NbSeances IS NOT NULL AND NbAbsences > NbSeances);

PRINT '=== ABS CONSERVES (statut) ===';
SELECT SUM(CASE WHEN StatutCC='ABS' THEN 1 ELSE 0 END) AS abs_cc,
       SUM(CASE WHEN StatutTP='ABS' THEN 1 ELSE 0 END) AS abs_tp,
       SUM(CASE WHEN StatutExamen='ABS' THEN 1 ELSE 0 END) AS abs_examen
FROM dbo.FactResultatModule;

PRINT '=== S5 DOIT RESTER NULL (pas examen/finale) ===';
SELECT p.CodeSemestre, COUNT(*) AS nb,
       SUM(CASE WHEN fr.NoteExamen IS NULL THEN 1 ELSE 0 END) AS examen_null,
       SUM(CASE WHEN fr.NoteFinaleModule IS NULL THEN 1 ELSE 0 END) AS finale_null
FROM dbo.FactResultatModule fr
JOIN dbo.DimPeriode p ON p.PeriodeKey=fr.PeriodeKey
GROUP BY p.CodeSemestre
ORDER BY p.CodeSemestre;

PRINT '=== REJETS DW ===';
SELECT NomSource, MotifRejet, COUNT(*) AS n FROM etl.Rejets GROUP BY NomSource, MotifRejet;
