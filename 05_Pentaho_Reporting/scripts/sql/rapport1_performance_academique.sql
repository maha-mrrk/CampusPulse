-- Requête JDBC embarquée dans le fichier .prpt correspondant (générée par generer_prpt.py).
-- Paramètres Pentaho : ${p_annee}, ${p_semestre} / ${p_filiere}, ${p_semestre} (valeurs par défaut TOUTES / TOUS).
-- Source : CampusPulse_DW (SQL Server, JDBC). Données fictives, usage pédagogique.
SELECT p.AnneeUniversitaire, p.CodeSemestre, f.CodeFiliere, f.NomFiliere,
       COUNT(DISTINCT fr.IDInscriptionSource) AS NbInscriptions,
       CAST(AVG(fr.NoteFinaleModule) AS DECIMAL(5,2)) AS MoyenneGraph,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteFinaleModule) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyFinaleTxt,
       CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS TauxAbsencePct,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS VARCHAR(12)), '.', ',') + ' %', 'n.d.') AS VARCHAR(16)) AS TauxAbsencePctTxt,
       SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) AS NbModulesAdmis,
       SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END) AS NbModulesEvalues,
       CAST(SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS TauxReussitePct,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ',') + ' %', 'n.d.') AS VARCHAR(14)) AS TauxReussiteTxt
FROM dbo.vw_FactResultatModule fr
JOIN dbo.DimPeriode p ON p.PeriodeKey = fr.PeriodeKey
JOIN dbo.DimFiliere f ON f.FiliereKey = fr.FiliereKey
JOIN dbo.FactInscription fi ON fi.IDInscriptionSource = fr.IDInscriptionSource
WHERE (${p_annee} = 'TOUTES' OR p.AnneeUniversitaire = ${p_annee})
  AND (${p_semestre} = 'TOUS' OR p.CodeSemestre = ${p_semestre})
GROUP BY p.AnneeUniversitaire, p.CodeSemestre, f.CodeFiliere, f.NomFiliere
ORDER BY p.AnneeUniversitaire, p.CodeSemestre, f.NomFiliere;

-- Requêtes des listes déroulantes des paramètres
SELECT 'TOUTES' AS Annee, 0 AS Ordre UNION ALL SELECT DISTINCT AnneeUniversitaire, 1 AS Ordre FROM dbo.DimPeriode ORDER BY Ordre, Annee;

SELECT 'TOUS' AS Semestre, 0 AS Ordre UNION ALL SELECT DISTINCT CodeSemestre, 1 AS Ordre FROM dbo.DimPeriode ORDER BY Ordre, Semestre;
