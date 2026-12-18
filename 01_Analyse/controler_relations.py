
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "01_Analyse" / "donnees_nettoyees"

FILES = {
    "Filieres": "Filieres_nettoye.xlsx",
    "Etudiants": "Etudiants_nettoye.xlsx",
    "Modules": "Modules_nettoye.xlsx",
    "Periodes": "Periodes_nettoye.xlsx",
    "Inscriptions": "Inscriptions_nettoye.xlsx",
    "Notes": "Notes_nettoye.xlsx",
    "Assiduite": "Assiduite_nettoye.xlsx",
    "Examens": "Examens_nettoye.xlsx",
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

TABLES = {
    name: pd.read_excel(DATA / filename)
    for name, filename in FILES.items()
}

results = []

print("\n=== CONTROLE DES RELATIONS ET DU GRAIN METIER ===")

# 1. Contrôle des clés étrangères
print("\n--- CLES ETRANGERES ---")

for child, relations in FK_RULES.items():
    df = TABLES[child]

    for fk, parent in relations.items():
        parent_pk = {
            "Filieres": "CodeFiliere",
            "Etudiants": "CodeEtudiant",
            "Modules": "CodeModule",
            "Periodes": "CodePeriode",
            "Inscriptions": "IDInscription",
        }[parent]

        valid_values = set(TABLES[parent][parent_pk].dropna())
        missing = int(df[fk].isna().sum())
        orphan_mask = df[fk].notna() & ~df[fk].isin(valid_values)
        orphans = int(orphan_mask.sum())

        results.append({
            "Controle": "Cle etrangere",
            "Table": child,
            "Colonne": fk,
            "Valeur": parent,
            "Valeurs_manquantes": missing,
            "References_orphelines": orphans,
        })

        print(
            f"{child}.{fk} -> {parent}.{parent_pk} | "
            f"Manquantes: {missing} | Orphelines: {orphans}"
        )

# 2. Contrôle du grain métier
print("\n--- GRAIN METIER ---")

for name in ["Notes", "Assiduite", "Examens"]:
    df = TABLES[name]

    missing_grain = int(df[["IDInscription", "CodeModule"]].isna().any(axis=1).sum())
    duplicate_grain = int(
        df.duplicated(["IDInscription", "CodeModule"], keep=False).sum()
    )

    results.append({
        "Controle": "Grain metier",
        "Table": name,
        "Colonne": "IDInscription + CodeModule",
        "Valeur": "Une ligne par inscription/module",
        "Valeurs_manquantes": missing_grain,
        "References_orphelines": duplicate_grain,
    })

    print(
        f"{name} | Couples incomplets: {missing_grain} | "
        f"Lignes appartenant à un couple dupliqué: {duplicate_grain}"
    )

# 3. Contrôle des ABS
print("\n--- ABS CONSERVES ---")

for name in ["Notes", "Examens"]:
    df = TABLES[name]

    for col in ["NoteCC", "NoteTP", "NoteExamen"]:
        if col in df.columns:
            count = int(
                df[col].astype("string").str.strip().str.upper().eq("ABS").sum()
            )

            results.append({
                "Controle": "ABS",
                "Table": name,
                "Colonne": col,
                "Valeur": "Nombre de ABS conserves",
                "Valeurs_manquantes": count,
                "References_orphelines": 0,
            })

            print(f"{name}.{col} : {count} ABS")

# 4. Export du rapport
report = pd.DataFrame(results)
output = DATA / "controle_relations_grain.xlsx"
report.to_excel(output, index=False)

print("\n=== RESULTAT FINAL ===")
print(report.to_string(index=False))
print(f"\nRapport genere : {output}")
