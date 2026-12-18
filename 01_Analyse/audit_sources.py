import pandas as pd, numpy as np
from pathlib import Path

SRC = Path(r"C:\CampusPulse\sources")
OUT = Path(r"C:\CampusPulse\01_Analyse"); OUT.mkdir(parents=True, exist_ok=True)

FILES = {
    "Filieres":     ("01_Filieres.xlsx",       ["CodeFiliere"]),
    "Etudiants":    ("02_Etudiants.xlsx",      ["CodeEtudiant"]),
    "Modules":      ("03_Modules.xlsx",        ["CodeModule"]),
    "Periodes":     ("04_Periodes.xlsx",       ["CodePeriode"]),
    "Inscriptions": ("05_Inscriptions.xlsx",   ["IDInscription"]),
    "Notes":        ("06_Notes_CC_TP.xlsx",    ["IDNote"]),
    "Assiduite":    ("07_Assiduite.xlsx",      ["IDAssiduite"]),
    "Examens":      ("08_Examens_Finaux.xlsx", ["IDExamen"]),
}
df = {k: pd.read_excel(SRC / f) for k, (f, _) in FILES.items()}
anom = []   # (source, anomalie, nb_lignes)
def add(src, label, n):
    anom.append((src, label, int(n)))

# ---------- 1. INVENTAIRE ----------
inv = []
for k, d in df.items():
    for c in d.columns:
        inv.append({"Source": k, "Colonne": c, "Type": str(d[c].dtype),
                    "NbLignes": len(d), "NbNuls": int(d[c].isna().sum()),
                    "NbDistincts": int(d[c].nunique(dropna=True)),
                    "EstCleMetier": c in FILES[k][1]})
inv = pd.DataFrame(inv)

# ---------- 2. DIAGNOSTIC GÉNÉRIQUE ----------
for k, d in df.items():
    key = FILES[k][1]
    add(k, "Doublons exacts (ligne entière)", d.duplicated().sum())
    add(k, f"Doublons sur la clé {key}", d.duplicated(subset=key, keep=False).sum())
    add(k, "Clé métier vide", d[key].isna().any(axis=1).sum())
    for c in d.columns:
        n = d[c].isna().sum()
        if n: add(k, f"Valeurs absentes : {c}", n)
    for c in d.select_dtypes(include=["object", "str"]).columns:
        s = d[c].dropna().astype(str)
        n = (s != s.str.strip()).sum()
        if n: add(k, f"Espaces parasites : {c}", n)

# ---------- 3. NOTES HORS BARÈME ----------
for k, cols in [("Notes", ["NoteCC", "NoteTP"]), ("Examens", ["NoteExamen"])]:
    for c in cols:
        v = pd.to_numeric(df[k][c], errors="coerce")
        add(k, f"{c} non numérique", (v.isna() & df[k][c].notna()).sum())
        add(k, f"{c} hors barème [0;20]", ((v < 0) | (v > 20)).sum())

# ---------- 4. ABSENCES ----------
a = df["Assiduite"].copy()
a["NbSeances"] = pd.to_numeric(a["NbSeances"], errors="coerce")
a["NbAbsences"] = pd.to_numeric(a["NbAbsences"], errors="coerce")
add("Assiduite", "NbSeances <= 0", (a.NbSeances <= 0).sum())
add("Assiduite", "NbAbsences < 0", (a.NbAbsences < 0).sum())
add("Assiduite", "NbAbsences > NbSeances", (a.NbAbsences > a.NbSeances).sum())

# ---------- 5. MODULES ----------
m = df["Modules"]
add("Modules", "Coefficient <= 0 ou non numérique",
    (pd.to_numeric(m.Coefficient, errors="coerce").fillna(0) <= 0).sum())

# ---------- 6. RÉFÉRENCES INCONNUES ----------
def orphans(src, col, ref, refcol):
    n = (~df[src][col].isin(df[ref][refcol]) & df[src][col].notna()).sum()
    add(src, f"Référence inconnue : {col} -> {ref}", n)
orphans("Etudiants", "CodeFiliere", "Filieres", "CodeFiliere")
orphans("Modules", "CodeFiliere", "Filieres", "CodeFiliere")
orphans("Inscriptions", "CodeEtudiant", "Etudiants", "CodeEtudiant")
orphans("Inscriptions", "CodePeriode", "Periodes", "CodePeriode")
for s in ["Notes", "Assiduite", "Examens"]:
    orphans(s, "IDInscription", "Inscriptions", "IDInscription")
    orphans(s, "CodeModule", "Modules", "CodeModule")

# ---------- 7. DOUBLONS DE GRAIN (inscription x module) ----------
for s in ["Notes", "Assiduite", "Examens"]:
    add(s, "Doublons (IDInscription, CodeModule)",
        df[s].duplicated(subset=["IDInscription", "CodeModule"], keep=False).sum())

# ---------- 8. DATES ----------
for s, c in [("Etudiants", "DateEntree"), ("Periodes", "DateDebut"), ("Periodes", "DateFin"),
             ("Inscriptions", "DateInscription"), ("Notes", "DateSaisie"),
             ("Assiduite", "DateMAJ"), ("Examens", "DateExamen")]:
    d = pd.to_datetime(df[s][c], errors="coerce")
    add(s, f"Date invalide : {c}", (d.isna() & df[s][c].notna()).sum())
p = df["Periodes"].copy()
p["DateDebut"] = pd.to_datetime(p.DateDebut, errors="coerce")
p["DateFin"] = pd.to_datetime(p.DateFin, errors="coerce")
add("Periodes", "DateFin < DateDebut", (p.DateFin < p.DateDebut).sum())

# ---------- 9. COHÉRENCE MÉTIER ----------
ins = df["Inscriptions"].merge(df["Periodes"], on="CodePeriode", how="left") \
                        .merge(df["Etudiants"][["CodeEtudiant", "CodeFiliere"]], on="CodeEtudiant", how="left")
ins["DateInscription"] = pd.to_datetime(ins.DateInscription, errors="coerce")
ins["DateFin"] = pd.to_datetime(ins.DateFin, errors="coerce")
add("Inscriptions", "DateInscription après DateFin de la période", (ins.DateInscription > ins.DateFin).sum())

ex = df["Examens"].merge(ins[["IDInscription", "CodeSemestre", "Statut"]], on="IDInscription", how="left")
add("Examens", "Examens présents pour une période non clôturée / S5",
    ((ex.CodeSemestre == "S5") | (ex.Statut.astype(str).str.lower().str.contains("cours"))).sum())

nm = df["Notes"].merge(ins[["IDInscription", "CodeFiliere"]], on="IDInscription", how="left") \
                .merge(df["Modules"][["CodeModule", "CodeFiliere"]], on="CodeModule", how="left",
                       suffixes=("_etu", "_mod"))
add("Notes", "Module d'une autre filière que l'étudiant",
    (nm.CodeFiliere_etu.notna() & nm.CodeFiliere_mod.notna() & (nm.CodeFiliere_etu != nm.CodeFiliere_mod)).sum())

# ---------- 10. VALEURS CATÉGORIELLES À VÉRIFIER À L'ŒIL ----------
print("\nStatut (Periodes):", df["Periodes"].Statut.value_counts(dropna=False).to_dict())
print("StatutInscription:", df["Inscriptions"].StatutInscription.value_counts(dropna=False).to_dict())
print("Semestres:", sorted(df["Periodes"].CodeSemestre.dropna().unique()))
print("TypeBac:", df["Etudiants"].TypeBac.value_counts(dropna=False).to_dict())
print("Villes:", df["Etudiants"].Ville.value_counts(dropna=False).head(15).to_dict())

# ---------- SORTIE ----------
res = pd.DataFrame(anom, columns=["Source", "Anomalie", "NbLignes"])
res["Total source"] = res.Source.map({k: len(v) for k, v in df.items()})
res = res[res.NbLignes > 0].sort_values(["Source", "NbLignes"], ascending=[True, False])
with pd.ExcelWriter(OUT / "audit_resultats.xlsx") as w:
    inv.to_excel(w, sheet_name="Inventaire", index=False)
    res.to_excel(w, sheet_name="Anomalies", index=False)
print("\n=== INVENTAIRE ===\n", inv.groupby("Source").NbLignes.first())
print("\n=== ANOMALIES ===\n", res.to_string(index=False))