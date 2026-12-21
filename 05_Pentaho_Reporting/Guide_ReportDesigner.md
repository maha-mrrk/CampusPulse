# Pentaho Report Designer — Rapports CampusPulse (Partie E)

## Statut : LIVRÉ ET VÉRIFIÉ
- `Rapport1_Performance_Academique.prpt` + `.pdf` (1 page A4 paysage) — **CONFORME** (20/20 lignes, filtre 4/4).
- `Rapport2_Module_Assiduite.prpt` + `.pdf` (4 pages A4 portrait, 1 filière/page) — **CONFORME** (80/80 lignes, 720 valeurs, filtre 4/4).
- Preuve détaillée : `verification_rapports.md`. Aperçus : dossier `apercus/`.

## Connexion JDBC (dans PRD / scripts)
- Nom : `CampusPulse_SQL2022`
- Driver : `com.microsoft.sqlserver.jdbc.SQLServerDriver`
- URL : `jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;encrypt=true;trustServerCertificate=true;integratedSecurity=true`
- Prérequis : driver `mssql-jdbc` disponible (classpath PRD `lib/*` / PDI `lib`). Instance SQL Server `PC-MAHA\CAMPUSPULSE` (port TCP 1435).

## Rapport 1 — Performance académique (par année/semestre/filière)
- Dataset : `rapport1_performance_academique.sql`
- Paramètres (listes déroulantes SQL) : `p_annee` (TOUTES, 2024-2025, 2025-2026, 2026-2027), `p_semestre` (TOUS, S1-S5)
- Structure : groupement Année universitaire → Semestre ; colonnes Code filière, Filière, Nb inscriptions, Moyenne finale, Taux absence, Modules admis, Modules évalués, Taux réussite ; graphique barres comparatif par filière/semestre ; total général.
- S5 : moyenne/finale `n.d.`, modules évalués/admis = 0 (semestre en cours, aucune finale). Attendu.

## Rapport 2 — Résultats par module et assiduité
- Dataset : `rapport2_module_assiduite.sql`
- Paramètres : `p_filiere` (TOUTES, ENER, INDUS, INFO, LOG), `p_semestre` (TOUS, S1-S5)
- Structure : saut de page par filière ; groupement Filière → Semestre ; 11 colonnes (Module, Libellé, Coef., Eff., Moy. CC/TP/exam/finale, Taux abs., Abs. exam., Taux réussite) ; graphique barres taux d'absence par module (20 modules, code court `Sx_0y`).
- S5 : Examen/Finale/Taux réussite/Abs. exam. = `n.d.` (16 modules). Attendu.

## Reproductibilité (génération / rendu / vérification)
Environnement de référence : PRD 9.4 `D:\Pentaho\report-designer`, Java 21 `D:\Java\bin\java.exe`, Python 3.12.

```powershell
# 1) (Re)générer les bundles .prpt (XML PRD)
python C:\CampusPulse\05_Pentaho_Reporting\scripts\generer_prpt.py

# 2) Rendre les PDF headless (PRD classpath)
python C:\CampusPulse\05_Pentaho_Reporting\scripts\render_prpt.py

# 3) Vérifier SQL vs PDF (requêtes de référence exécutées sur le DW)
python C:\CampusPulse\05_Pentaho_Reporting\scripts\verifier_rapports.py
```

Sorties : `.prpt`/`.pdf` mis à jour dans `05_Pentaho_Reporting/`, rapport `verification_rapports.md`, aperçus PNG dans `apercus/`.

## Vérification manuelle (optionnelle, dans l'IDE PRD)
1. Ouvrir le `.prpt` dans Pentaho Report Designer.
2. Vérifier la connexion `CampusPulse_SQL2022` (Data > JDBC) et tester.
3. Exécuter le rapport, tester les paramètres (ex. 2025-2026/S3 et INFO/S4).
4. Exporter en PDF et comparer aux totaux SQL (`SELECT COUNT(*) FROM dbo.FactResultatModule; -- 4800`, `SELECT COUNT(*) FROM dbo.FactInscription; -- 1200`).

## Livrables déposés
- `Rapport1_Performance_Academique.prpt` / `.pdf`
- `Rapport2_Module_Assiduite.prpt` / `.pdf`
- `rapport1_performance_academique.sql` / `rapport2_module_assiduite.sql`
- `verification_rapports.md` + `apercus/` (captures/PNGs/PDF de test de filtre)
- `scripts/` (`generer_prpt.py`, `render_prpt.py`, `PrdRender.java`, `verifier_rapports.py`)
