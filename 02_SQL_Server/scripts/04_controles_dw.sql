USE CampusPulse_DW;
GO

-- 1. Inventaire des tables
SELECT
    TABLE_SCHEMA,
    TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME;
GO

-- 2. Vérification des clés primaires et étrangères
SELECT
    OBJECT_SCHEMA_NAME(parent_object_id) AS SchemaName,
    OBJECT_NAME(parent_object_id) AS TableName,
    name AS ConstraintName,
    type_desc AS ConstraintType
FROM sys.objects
WHERE type IN ('PK', 'F', 'UQ', 'C')
ORDER BY TableName, ConstraintType;
GO

-- 3. Vérification des relations orphelines
SELECT COUNT(*) AS EtudiantsSansFiliere
FROM dbo.DimEtudiant e
LEFT JOIN dbo.DimFiliere f
    ON e.CodeFiliere = f.CodeFiliere
WHERE e.CodeFiliere IS NOT NULL
  AND f.CodeFiliere IS NULL;
GO

SELECT COUNT(*) AS ModulesSansFiliere
FROM dbo.DimModule m
LEFT JOIN dbo.DimFiliere f
    ON m.CodeFiliere = f.CodeFiliere
WHERE m.CodeFiliere IS NOT NULL
  AND f.CodeFiliere IS NULL;
GO

-- 4. Vérification des notes hors intervalle
SELECT COUNT(*) AS NotesHorsIntervalle
FROM dbo.FactResultatModule
WHERE (NoteCC IS NOT NULL AND NoteCC NOT BETWEEN 0 AND 20)
   OR (NoteTP IS NOT NULL AND NoteTP NOT BETWEEN 0 AND 20)
   OR (NoteExamen IS NOT NULL AND NoteExamen NOT BETWEEN 0 AND 20);
GO

-- 5. Vérification de la cohérence des absences
SELECT COUNT(*) AS AbsencesIncoherentes
FROM dbo.FactResultatModule
WHERE NbAbsences < 0
   OR NbSeances < 0
   OR NbAbsences > NbSeances;
GO

-- 6. Comptage des lignes dans les tables DW
SELECT 'DimFiliere' AS TableName, COUNT(*) AS NombreLignes FROM dbo.DimFiliere
UNION ALL
SELECT 'DimEtudiant', COUNT(*) FROM dbo.DimEtudiant
UNION ALL
SELECT 'DimModule', COUNT(*) FROM dbo.DimModule
UNION ALL
SELECT 'DimPeriode', COUNT(*) FROM dbo.DimPeriode
UNION ALL
SELECT 'FactInscription', COUNT(*) FROM dbo.FactInscription
UNION ALL
SELECT 'FactResultatModule', COUNT(*) FROM dbo.FactResultatModule;
GO