from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"
OUT = ROOT / "01_Analyse" / "donnees_nettoyees"
OUT.mkdir(parents=True, exist_ok=True)

FILES = {
    "Filieres": ("01_Filieres.xlsx", "CodeFiliere"),
    "Etudiants": ("02_Etudiants.xlsx", "CodeEtudiant"),
    "Modules": ("03_Modules.xlsx", "CodeModule"),
    "Periodes": ("04_Periodes.xlsx", "CodePeriode"),
    "Inscriptions": ("05_Inscriptions.xlsx", "IDInscription"),
    "Notes": ("06_Notes_CC_TP.xlsx", "IDNote"),
    "Assiduite": ("07_Assiduite.xlsx", "IDAssiduite"),
    "Examens": ("08_Examens_Finaux.xlsx", "IDExamen"),
}

FK_RULES = {
    "Etudiants": {"CodeFiliere": "Filieres"},
    "Modules": {"CodeFiliere": "Filieres"},
    "Inscriptions": {
        "CodeEtudiant": "Etudiants",
        "CodePeriode": "Periodes",
    },
    "Notes": {
        "IDInscription": "Inscriptions",
        "CodeModule": "Modules",
    },
    "Assiduite": {
        "IDInscription": "Inscriptions",
        "CodeModule": "Modules",
    },
    "Examens": {
        "IDInscription": "Inscriptions",
        "CodeModule": "Modules",
    },
}

GRAIN = ["IDInscription", "CodeModule"]
SCORE_COLUMNS = ["NoteCC", "NoteTP", "NoteExamen"]

cleaned = {}
rejected = {}
stats = []

def reject_rows(df, mask, reason, rejects):
    if mask.any():
        bad = df.loc[mask].copy()
        bad["MotifRejet"] = reason
        rejects.append(bad)
        return df.loc[~mask].copy()
    return df.copy()

def clean_table(name, filename, pk):
    df = pd.read_excel(SRC / filename)
    initial = len(df)
    rejects = []

    # Normaliser les espaces sur les colonnes texte.
    for col in df.select_dtypes(include=["str", "object"]).columns:
        df[col] = df[col].map(
            lambda x: x.strip() if isinstance(x, str) else x
        )

    # Supprimer les doublons strictement identiques.
    before = len(df)
    df = df.drop_duplicates().copy()
    exact_duplicates = before - len(df)

    # Rejeter toutes les lignes portant une clé primaire en conflit.
    if pk in df.columns:
        duplicated = df[pk].notna() & df[pk].duplicated(keep=False)
        df = reject_rows(df, duplicated, f"Clé primaire dupliquée : {pk}", rejects)

    # Contrôler le grain métier des tables de faits.
    if name in ["Notes", "Assiduite", "Examens"] and all(c in df.columns for c in GRAIN):
        duplicated = df[GRAIN].notna().all(axis=1) & df.duplicated(GRAIN, keep=False)
        df = reject_rows(df, duplicated, "Couple IDInscription/CodeModule dupliqué", rejects)

    # Valider les références étrangères.
    for fk, parent in FK_RULES.get(name, {}).items():
        if fk in df.columns and parent in cleaned:
            valid_keys = set(cleaned[parent][FILES[parent][1]].dropna())
            invalid = df[fk].notna() & ~df[fk].isin(valid_keys)
            df = reject_rows(df, invalid, f"Référence inconnue : {fk}", rejects)

    # Contrôler les notes.
    for col in SCORE_COLUMNS:
        if col not in df.columns:
            continue

        values = df[col].astype("string").str.strip()
        is_abs = values.str.upper().eq("ABS").fillna(False)
        numeric = pd.to_numeric(df[col].where(~is_abs), errors="coerce")

        invalid_text = df[col].notna() & ~is_abs & numeric.isna()
        df = reject_rows(df, invalid_text, f"Valeur non numérique : {col}", rejects)

        out_of_range = numeric.notna() & ~numeric.between(0, 20)
        df = reject_rows(df, out_of_range, f"Note hors intervalle [0,20] : {col}", rejects)

        # ABS reste une valeur textuelle ; les notes valides deviennent numériques.
        if col in df.columns:
            current = df[col].astype("string").str.strip()
            abs_mask = current.str.upper().eq("ABS").fillna(False)
            converted = pd.to_numeric(
                df[col].where(~abs_mask), errors="coerce"
            ).astype("object")
            converted.loc[abs_mask] = "ABS"
            df[col] = converted

    # Contrôler l'assiduité si les colonnes existent.
    if "NbAbsences" in df.columns:
        absences = pd.to_numeric(df["NbAbsences"], errors="coerce")
        invalid = absences.notna() & (absences < 0)
        df = reject_rows(df, invalid, "Nombre d'absences négatif", rejects)

    if "NbAbsences" in df.columns and "NbSeances" in df.columns:
        absences = pd.to_numeric(df["NbAbsences"], errors="coerce")
        sessions = pd.to_numeric(df["NbSeances"], errors="coerce")
        invalid = absences.notna() & sessions.notna() & (absences > sessions)
        df = reject_rows(df, invalid, "Absences supérieures aux séances", rejects)

    # Sauvegarder les données nettoyées et les rejets.
    df.to_excel(OUT / f"{name}_nettoye.xlsx", index=False)

    if rejects:
        pd.concat(rejects, ignore_index=True).to_excel(
            OUT / f"{name}_rejets.xlsx", index=False
        )

    cleaned[name] = df

    stats.append({
        "Source": filename,
        "Lignes_initiales": initial,
        "Doublons_exacts_supprimes": exact_duplicates,
        "Lignes_nettoyees": len(df),
        "Lignes_rejetees": sum(len(r) for r in rejects),
    })

    print(f"{name}: {initial} -> {len(df)} lignes | {sum(len(r) for r in rejects)} rejetées")

# Respecter l'ordre des dépendances pour contrôler les clés étrangères.
for name in FILES:
    filename, pk = FILES[name]
    clean_table(name, filename, pk)

pd.DataFrame(stats).to_excel(OUT / "rapport_nettoyage.xlsx", index=False)

print("\nNettoyage terminé.")
print(f"Résultats : {OUT}")