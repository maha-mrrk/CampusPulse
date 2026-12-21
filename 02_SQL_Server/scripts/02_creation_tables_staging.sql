
USE CampusPulse_DW;
GO

CREATE TABLE stg.Filieres (
    CodeFiliere NVARCHAR(100),
    NomFiliere NVARCHAR(200),
    Departement NVARCHAR(200),
    BatchID INT
);

CREATE TABLE stg.Etudiants (
    CodeEtudiant NVARCHAR(100),
    LibelleEtudiant NVARCHAR(200),
    CodeFiliere NVARCHAR(100),
    Ville NVARCHAR(100),
    TypeBac NVARCHAR(100),
    DateEntree NVARCHAR(100),
    BatchID INT
);

CREATE TABLE stg.Modules (
    CodeModule NVARCHAR(100),
    LibelleModule NVARCHAR(200),
    CodeFiliere NVARCHAR(100),
    CodeSemestre NVARCHAR(50),
    Coefficient NVARCHAR(50),
    Credits NVARCHAR(50),
    BatchID INT
);

CREATE TABLE stg.Periodes (
    CodePeriode NVARCHAR(100),
    AnneeUniversitaire NVARCHAR(50),
    CodeSemestre NVARCHAR(50),
    DateDebut NVARCHAR(100),
    DateFin NVARCHAR(100),
    Statut NVARCHAR(50),
    BatchID INT
);

CREATE TABLE stg.Inscriptions (
    IDInscription NVARCHAR(100),
    CodeEtudiant NVARCHAR(100),
    CodePeriode NVARCHAR(100),
    DateInscription NVARCHAR(100),
    StatutInscription NVARCHAR(50),
    BatchID INT
);

CREATE TABLE stg.Notes (
    IDNote NVARCHAR(100),
    IDInscription NVARCHAR(100),
    CodeModule NVARCHAR(100),
    NoteCC NVARCHAR(50),
    NoteTP NVARCHAR(50),
    DateSaisie NVARCHAR(100),
    BatchID INT
);

CREATE TABLE stg.Assiduite (
    IDAssiduite NVARCHAR(100),
    IDInscription NVARCHAR(100),
    CodeModule NVARCHAR(100),
    NbSeances NVARCHAR(50),
    NbAbsences NVARCHAR(50),
    DateMAJ NVARCHAR(100),
    BatchID INT
);

CREATE TABLE stg.Examens (
    IDExamen NVARCHAR(100),
    IDInscription NVARCHAR(100),
    CodeModule NVARCHAR(100),
    NoteExamen NVARCHAR(50),
    DateExamen NVARCHAR(100),
    BatchID INT
);
GO
