USE CampusPulse_DW;
GO

IF OBJECT_ID('etl.LogBatch', 'U') IS NULL
BEGIN
    CREATE TABLE etl.LogBatch (
        BatchID        INT IDENTITY(1,1) PRIMARY KEY,
        NomFlux        NVARCHAR(200) NOT NULL,
        DateDebut      DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
        DateFin        DATETIME2(0) NULL,
        Statut         NVARCHAR(30)  NOT NULL DEFAULT 'EN_COURS', -- EN_COURS / SUCCES / ECHEC
        LignesLues     INT NULL,
        LignesChargees INT NULL,
        LignesRejetees INT NULL,
        Message        NVARCHAR(1000) NULL
    );
END
GO

IF OBJECT_ID('etl.Rejets', 'U') IS NULL
BEGIN
    CREATE TABLE etl.Rejets (
        RejetID       BIGINT IDENTITY(1,1) PRIMARY KEY,
        BatchID       INT NULL,
        NomSource     NVARCHAR(200) NOT NULL,
        CleSource     NVARCHAR(200) NULL,
        Champ         NVARCHAR(200) NULL,
        Valeur        NVARCHAR(500) NULL,
        MotifRejet    NVARCHAR(500) NOT NULL,
        DateRejet     DATETIME2(0) NOT NULL DEFAULT SYSDATETIME()
    );
END
GO
