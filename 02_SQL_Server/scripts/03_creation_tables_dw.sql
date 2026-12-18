USE CampusPulse_DW;
GO

-- =============================================
-- CAMPUSPULSE - DATA WAREHOUSE
-- Dimensions
-- =============================================

CREATE TABLE dbo.DimFiliere (
    FiliereKey INT IDENTITY(1,1) PRIMARY KEY,
    CodeFiliere NVARCHAR(100) NOT NULL UNIQUE,
    NomFiliere NVARCHAR(200),
    Departement NVARCHAR(200)
);
GO

CREATE TABLE dbo.DimEtudiant (
    EtudiantKey INT IDENTITY(1,1) PRIMARY KEY,
    CodeEtudiant NVARCHAR(100) NOT NULL UNIQUE,
    LibelleEtudiant NVARCHAR(200),
    Ville NVARCHAR(100),
    TypeBac NVARCHAR(100),
    DateEntree DATE,
    CodeFiliere NVARCHAR(100)
);
GO

CREATE TABLE dbo.DimModule (
    ModuleKey INT IDENTITY(1,1) PRIMARY KEY,
    CodeModule NVARCHAR(100) NOT NULL UNIQUE,
    LibelleModule NVARCHAR(200),
    CodeSemestre NVARCHAR(50),
    Coefficient DECIMAL(8,2),
    Credits DECIMAL(8,2),
    CodeFiliere NVARCHAR(100)
);
GO

CREATE TABLE dbo.DimPeriode (
    PeriodeKey INT IDENTITY(1,1) PRIMARY KEY,
    CodePeriode NVARCHAR(100) NOT NULL UNIQUE,
    AnneeUniversitaire NVARCHAR(50),
    CodeSemestre NVARCHAR(50),
    DateDebut DATE,
    DateFin DATE,
    Statut NVARCHAR(50)
);
GO

-- =============================================
-- Tables de faits
-- =============================================

CREATE TABLE dbo.FactInscription (
    FactInscriptionKey INT IDENTITY(1,1) PRIMARY KEY,
    IDInscriptionSource NVARCHAR(100) NOT NULL UNIQUE,
    EtudiantKey INT NOT NULL,
    FiliereKey INT NOT NULL,
    PeriodeKey INT NOT NULL,
    DateInscription DATE,
    StatutInscription NVARCHAR(50),
    NombreInscriptions INT DEFAULT 1,

    FOREIGN KEY (EtudiantKey) REFERENCES dbo.DimEtudiant(EtudiantKey),
    FOREIGN KEY (FiliereKey) REFERENCES dbo.DimFiliere(FiliereKey),
    FOREIGN KEY (PeriodeKey) REFERENCES dbo.DimPeriode(PeriodeKey)
);
GO

CREATE TABLE dbo.FactResultatModule (
    FactResultatKey BIGINT IDENTITY(1,1) PRIMARY KEY,
    IDInscriptionSource NVARCHAR(100) NOT NULL,
    IDNoteSource NVARCHAR(100),
    IDExamenSource NVARCHAR(100),
    IDAssiduiteSource NVARCHAR(100),

    EtudiantKey INT NOT NULL,
    FiliereKey INT NOT NULL,
    ModuleKey INT NOT NULL,
    PeriodeKey INT NOT NULL,

    NoteCC DECIMAL(5,2),
    NoteTP DECIMAL(5,2),
    NoteExamen DECIMAL(5,2),
    NoteFinaleModule DECIMAL(5,2),

    StatutCC NVARCHAR(20),
    StatutTP NVARCHAR(20),
    StatutExamen NVARCHAR(20),

    NbSeances INT,
    NbAbsences INT,
    TauxAbsence DECIMAL(7,4),

    CONSTRAINT UQ_FactResultatModule
        UNIQUE (IDInscriptionSource, ModuleKey),

    CONSTRAINT FK_Resultat_Etudiant
        FOREIGN KEY (EtudiantKey) REFERENCES dbo.DimEtudiant(EtudiantKey),

    CONSTRAINT FK_Resultat_Filiere
        FOREIGN KEY (FiliereKey) REFERENCES dbo.DimFiliere(FiliereKey),

    CONSTRAINT FK_Resultat_Module
        FOREIGN KEY (ModuleKey) REFERENCES dbo.DimModule(ModuleKey),

    CONSTRAINT FK_Resultat_Periode
        FOREIGN KEY (PeriodeKey) REFERENCES dbo.DimPeriode(PeriodeKey),

    CONSTRAINT CK_Resultat_NoteCC
        CHECK (NoteCC IS NULL OR NoteCC BETWEEN 0 AND 20),

    CONSTRAINT CK_Resultat_NoteTP
        CHECK (NoteTP IS NULL OR NoteTP BETWEEN 0 AND 20),

    CONSTRAINT CK_Resultat_NoteExamen
        CHECK (NoteExamen IS NULL OR NoteExamen BETWEEN 0 AND 20),

    CONSTRAINT CK_Resultat_Absences
        CHECK (
            NbAbsences IS NULL OR NbSeances IS NULL
            OR (NbAbsences >= 0 AND NbAbsences <= NbSeances)
        )
);
GO