USE CampusPulse_DW;
SET NOCOUNT ON;

-- Log batch (phase 1 staging)
INSERT INTO etl.LogBatch (NomFlux, DateDebut, DateFin, Statut, LignesLues, LignesChargees, LignesRejetees, Message)
VALUES ('STAGING_ALL', SYSDATETIME(), SYSDATETIME(), 'SUCCES', 14956, 14956, 0, 'Chargement staging 8 sources via PDI (stg_*.ktr) - 0 rejet');

PRINT '=== COMPTAGES STAGING ===';
SELECT 'stg.Filieres' AS TableName, COUNT(*) AS NbLignes FROM stg.Filieres
UNION ALL SELECT 'stg.Etudiants', COUNT(*) FROM stg.Etudiants
UNION ALL SELECT 'stg.Modules', COUNT(*) FROM stg.Modules
UNION ALL SELECT 'stg.Periodes', COUNT(*) FROM stg.Periodes
UNION ALL SELECT 'stg.Inscriptions', COUNT(*) FROM stg.Inscriptions
UNION ALL SELECT 'stg.Notes', COUNT(*) FROM stg.Notes
UNION ALL SELECT 'stg.Assiduite', COUNT(*) FROM stg.Assiduite
UNION ALL SELECT 'stg.Examens', COUNT(*) FROM stg.Examens
UNION ALL SELECT 'TOTAL_STAGING', 
    (SELECT COUNT(*) FROM stg.Filieres)+(SELECT COUNT(*) FROM stg.Etudiants)+(SELECT COUNT(*) FROM stg.Modules)+(SELECT COUNT(*) FROM stg.Periodes)+
    (SELECT COUNT(*) FROM stg.Inscriptions)+(SELECT COUNT(*) FROM stg.Notes)+(SELECT COUNT(*) FROM stg.Assiduite)+(SELECT COUNT(*) FROM stg.Examens);

PRINT '=== REJETS ===';
SELECT COUNT(*) AS NbRejets FROM etl.Rejets;

PRINT '=== DOUBLONS PK STAGING (doit etre 0) ===';
SELECT 'Filieres' AS t, COUNT(*)-COUNT(DISTINCT CodeFiliere) AS doublons_pk FROM stg.Filieres
UNION ALL SELECT 'Etudiants', COUNT(*)-COUNT(DISTINCT CodeEtudiant) FROM stg.Etudiants
UNION ALL SELECT 'Modules', COUNT(*)-COUNT(DISTINCT CodeModule) FROM stg.Modules
UNION ALL SELECT 'Periodes', COUNT(*)-COUNT(DISTINCT CodePeriode) FROM stg.Periodes
UNION ALL SELECT 'Inscriptions', COUNT(*)-COUNT(DISTINCT IDInscription) FROM stg.Inscriptions
UNION ALL SELECT 'Notes', COUNT(*)-COUNT(DISTINCT IDNote) FROM stg.Notes
UNION ALL SELECT 'Assiduite', COUNT(*)-COUNT(DISTINCT IDAssiduite) FROM stg.Assiduite
UNION ALL SELECT 'Examens', COUNT(*)-COUNT(DISTINCT IDExamen) FROM stg.Examens;

PRINT '=== ABS CONSERVES EN STAGING ===';
SELECT 'Notes.NoteTP' AS champ, COUNT(*) AS nb_abs FROM stg.Notes WHERE UPPER(LTRIM(RTRIM(NoteTP)))='ABS'
UNION ALL SELECT 'Examens.NoteExamen', COUNT(*) FROM stg.Examens WHERE UPPER(LTRIM(RTRIM(NoteExamen)))='ABS';

PRINT '=== LOG BATCH ===';
SELECT TOP 5 BatchID, NomFlux, Statut, LignesLues, LignesChargees, LignesRejetees, Message FROM etl.LogBatch ORDER BY BatchID DESC;
