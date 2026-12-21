-- Requête JDBC embarquée dans le fichier .prpt correspondant (générée par generer_prpt.py).
-- Paramètres Pentaho : ${p_annee}, ${p_semestre} / ${p_filiere}, ${p_semestre} (valeurs par défaut TOUTES / TOUS).
-- Source : CampusPulse_DW (SQL Server, JDBC). Données fictives, usage pédagogique.
SELECT f.NomFiliere, f.CodeFiliere, p.AnneeUniversitaire, p.CodeSemestre,
       m.CodeModule, m.LibelleModule, REPLACE(CAST(CAST(m.Coefficient AS DECIMAL(4,2)) AS VARCHAR(8)), '.', ',') AS Coefficient,
       COUNT(*) AS NbEtudiantsEvalues,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteCC) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyCC_Txt,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteTP) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyTP_Txt,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteExamen) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyExamen_Txt,
       CAST(COALESCE(REPLACE(CAST(CAST(AVG(fr.NoteFinaleModule) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ','), 'n.d.') AS VARCHAR(12)) AS MoyFinale_Txt,
       SUM(fr.NbAbsences) AS TotalAbsences, SUM(fr.NbSeances) AS TotalSeances,
       CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS TauxAbsencePct,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(fr.NbAbsences) * 100.0 / NULLIF(SUM(fr.NbSeances), 0) AS DECIMAL(7,2)) AS VARCHAR(12)), '.', ',') + ' %', 'n.d.') AS VARCHAR(16)) AS TauxAbsencePctTxt,
       SUM(CASE WHEN fr.StatutExamen = 'ABS' THEN 1 ELSE 0 END) AS NbAbsentsExamen,
       CASE WHEN COUNT(fr.NoteExamen) = 0 THEN 'n.d.'
            ELSE CAST(SUM(CASE WHEN fr.StatutExamen = 'ABS' THEN 1 ELSE 0 END) AS VARCHAR(6)) END AS NbAbsentsExamenTxt,
       CAST(COALESCE(REPLACE(CAST(CAST(SUM(CASE WHEN fr.NoteFinaleModule >= 12 THEN 1 ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN fr.NoteFinaleModule IS NOT NULL THEN 1 ELSE 0 END), 0) AS DECIMAL(5,2)) AS VARCHAR(10)), '.', ',') + ' %', 'n.d.') AS VARCHAR(14)) AS TauxReussite_Txt,
       CAST('Taux d''absence' AS VARCHAR(30)) AS SerieUnique,
       RIGHT(m.CodeModule, 5) AS ModuleCourt
FROM dbo.vw_FactResultatModule fr
JOIN dbo.DimModule m ON m.ModuleKey = fr.ModuleKey
JOIN dbo.DimFiliere f ON f.FiliereKey = fr.FiliereKey
JOIN dbo.DimPeriode p ON p.PeriodeKey = fr.PeriodeKey
WHERE (${p_filiere} = 'TOUTES' OR f.CodeFiliere = ${p_filiere})
  AND (${p_semestre} = 'TOUS' OR p.CodeSemestre = ${p_semestre})
GROUP BY f.NomFiliere, f.CodeFiliere, p.AnneeUniversitaire, p.CodeSemestre, m.CodeModule, m.LibelleModule, m.Coefficient
ORDER BY f.NomFiliere, p.AnneeUniversitaire, p.CodeSemestre, m.CodeModule;

-- Requêtes des listes déroulantes des paramètres
SELECT 'TOUTES' AS CodeFiliere, 0 AS Ordre UNION ALL SELECT CodeFiliere, 1 AS Ordre FROM dbo.DimFiliere ORDER BY Ordre, CodeFiliere;

SELECT 'TOUS' AS Semestre, 0 AS Ordre UNION ALL SELECT DISTINCT CodeSemestre, 1 AS Ordre FROM dbo.DimPeriode ORDER BY Ordre, Semestre;
