USE CampusPulse_DW;
GO
IF OBJECT_ID('dbo.FactPredictionResultat', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactPredictionResultat (
        PredictionKey INT IDENTITY(1,1) PRIMARY KEY,
        IDInscriptionSource NVARCHAR(100) NOT NULL,
        CodeEtudiant NVARCHAR(100),
        CodeFiliere NVARCHAR(100),
        CodePeriode NVARCHAR(100),
        AnneeUniversitaire NVARCHAR(50),
        CodeSemestre NVARCHAR(50),
        Classe_Predite NVARCHAR(20),
        Score_Confiance DECIMAL(6,4),
        Modele NVARCHAR(100),
        Date_Prediction DATE,
        Periode_Reference_Train NVARCHAR(200),
        Commentaire NVARCHAR(500),
        DateChargement DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()
    );
END
GO
