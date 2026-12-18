
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "01_Analyse" / "donnees_nettoyees"

FILES = {
    "Filieres": ("Filieres_nettoye.xlsx", "CodeFiliere"),
    "Etudiants": ("Etudiants_nettoye.xlsx", "CodeEtudiant"),
    "Modules": ("Modules_nettoye.xlsx", "CodeModule"),
    "Periodes": ("Periodes_nettoye.xlsx", "CodePeriode"),
    "Inscriptions": ("Inscriptions_nettoye.xlsx", "IDInscription"),
    "Notes": ("Notes_nettoye.xlsx", "IDNote"),
    "Assiduite": ("Assiduite_nettoye.xlsx", "IDAssiduite"),
    "Examens": ("Examens_nettoye.xlsx", "IDExamen"),
}

results = []

for name, (filename, pk) in FILES.items():
    df = pd.read_excel(DATA / filename)

    results.append({
        "Table": name,
        "Lignes": len(df),
        "Clés primaires nulles": int(df[pk].isna().sum()),
        "Clés primaires dupliquées": int(df[pk].duplicated().sum()),
        "Lignes entièrement dupliquées": int(df.duplicated().sum()),
    })

    if name in ["Notes", "Examens"]:
        for col in ["NoteCC", "NoteTP", "NoteExamen"]:
            if col in df.columns:
                numeric = pd.to_numeric(df[col], errors="coerce")
                invalid = numeric.notna() & ~numeric.between(0, 20)
                results[-1][f"{col} hors limites"] = int(invalid.sum())

    if name == "Assiduite":
        if "NbAbsences" in df.columns and "NbSeances" in df.columns:
            a = pd.to_numeric(df["NbAbsences"], errors="coerce")
            s = pd.to_numeric(df["NbSeances"], errors="coerce")
            results[-1]["Absences négatives"] = int((a < 0).sum())
            results[-1]["Absences > séances"] = int((a > s).sum())

report = pd.DataFrame(results)
report.to_excel(DATA / "controle_qualite_apres.xlsx", index=False)

print("\n=== CONTROLE QUALITE APRES NETTOYAGE ===")
print(report.to_string(index=False))
print(f"\nRapport : {DATA / 'controle_qualite_apres.xlsx'}")
