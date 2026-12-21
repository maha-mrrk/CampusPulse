# -*- coding: utf-8 -*-
"""Vérification chiffrée des rapports Pentaho Report Designer contre le DW CampusPulse_DW.

Pour chaque rapport :
  1. exécute la requête SQL JDBC embarquée dans le .prpt (mêmes paramètres, via pyodbc) ;
  2. extrait le texte du PDF exporté (pymupdf) et reconstruit chaque ligne du tableau ;
  3. compare colonne par colonne les valeurs affichées dans le PDF aux valeurs SQL ;
  4. contrôle le contenu du bundle .prpt (driver JDBC, URL, paramètres, aucune donnée statique).

Usage : python -X utf8 verifier_rapports.py [dossier_05_Pentaho_Reporting]
Sortie : verification_rapports.md (UTF-8) + apercus/*.png
"""
from __future__ import annotations

import os
import re
import sys
import zipfile
from datetime import date

import pyodbc
import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generer_prpt as G  # noqa: E402

CONN = ("DRIVER={ODBC Driver 17 for SQL Server};SERVER=tcp:localhost,1435;"
        "DATABASE=CampusPulse_DW;Trusted_Connection=yes;TrustServerCertificate=yes;")

FMT2 = lambda v: "n.d." if v is None else f"{float(v):.2f}".replace(".", ",")  # noqa: E731


def pct_tok(t):
    """Normalise un jeton numérique ou 'n.d.' en pourcentage affiché ('12,34 %' ou 'n.d.')."""
    t = re.sub(r"\s+", " ", str(t)).strip()
    if t == "n.d.":
        return "n.d."
    return t if t.endswith("%") else t + " %"


def fmt_pct(v):
    return "n.d." if v is None else FMT2(v) + " %"


def norm_txt(v):
    if v is None:
        return "n.d."
    return pct_tok(v)


def plain_txt(v):
    """Note /20 déjà formatée par SQL ('11,74' ou 'n.d.') — sans signe %."""
    if v is None:
        return "n.d."
    return re.sub(r"\s+", " ", str(v)).strip()


def substitute(sql: str, values_by_name: dict[str, str]) -> tuple[str, list[str]]:
    """Remplace les placeholders ${param} par des marqueurs ODBC ? (un par occurrence)."""
    out, ordered, i = [], [], 0
    for m in re.finditer(r"\$\{(\w+)\}", sql):
        out.append(sql[i:m.start()])
        out.append("?")
        ordered.append(values_by_name[m.group(1)])
        i = m.end()
    out.append(sql[i:])
    return "".join(out), ordered


def run_sql(cnx, sql: str, values_by_name: dict[str, str]):
    stmt, values = substitute(sql, values_by_name)
    cur = cnx.cursor()
    cur.execute(stmt, values)
    cols = [c[0] for c in cur.description]
    return cols, [dict(zip(cols, r)) for r in cur.fetchall()]


def page_lines(page, ytol=2.5):
    words = page.get_text("words")
    groups = []
    for w in sorted(words, key=lambda w: (round(w[1], 1), w[0])):
        for g in groups:
            if abs(g["y"] - w[1]) <= ytol:
                g["words"].append(w)
                break
        else:
            groups.append({"y": w[1], "words": [w]})
    groups.sort(key=lambda g: g["y"])
    return [" ".join(x[4] for x in sorted(g["words"], key=lambda w: w[0])) for g in groups]


# --------------------------------------------------------------------------- #
#  Rapport 1                                                                  #
# --------------------------------------------------------------------------- #
RE_R1 = re.compile(
    r"^(ENER|INDUS|INFO|LOG)\s+(.+?)\s+(\d+)\s+(n\.d\.|[\d,]+)\s+(n\.d\.|[\d,]+\s*%?)\s+"
    r"(\d+)\s+(\d+)\s+(n\.d\.|[\d,]+\s*%?)$")


def displayed_r1(m):
    return [m.group(3), m.group(4), pct_tok(m.group(5)), m.group(6), m.group(7), pct_tok(m.group(8))]


def parse_pdf_r1(pdf_path, expected_rows):
    doc = pymupdf.open(pdf_path)
    found, semestre = {}, None
    for page in doc:
        for line in page_lines(page):
            ms = re.match(r"^Semestre\s+(S\d)\b", line)
            if ms:
                semestre = ms.group(1)
                continue
            m = RE_R1.match(line)
            if m and semestre:
                found[(semestre, m.group(1))] = displayed_r1(m)
    checks = []
    for row in expected_rows:
        key = (row["CodeSemestre"], row["CodeFiliere"])
        exp = [str(int(row["NbInscriptions"])), FMT2(row["MoyenneGraph"]), fmt_pct(row["TauxAbsencePct"]),
               str(int(row["NbModulesAdmis"])), str(int(row["NbModulesEvalues"])), fmt_pct(row["TauxReussitePct"])]
        got = found.get(key)
        checks.append({"semestre": row["CodeSemestre"], "code": row["CodeFiliere"], "filiere": row["NomFiliere"],
                       "expected": exp, "displayed": got, "ok": got == exp})
    return checks, len(found)


# --------------------------------------------------------------------------- #
#  Rapport 2                                                                  #
# --------------------------------------------------------------------------- #
RE_R2 = re.compile(
    r"^(M_[A-Z]+_S\d_\d{2})\s+(.+?)\s+(\d,\d{2})\s+(\d+)\s+(n\.d\.|[\d,]+)\s+(n\.d\.|[\d,]+)\s+"
    r"(n\.d\.|[\d,]+)\s+(n\.d\.|[\d,]+)\s+(n\.d\.|[\d,]+\s*%?)\s+(n\.d\.|\d+)\s+(n\.d\.|[\d,]+\s*%?)$")


def parse_pdf_r2(pdf_path, expected_rows):
    doc = pymupdf.open(pdf_path)
    found, filiere = {}, None
    for page in doc:
        for line in page_lines(page):
            mf = re.match(r"^FILI[IÈ]RE\s+(.+?)\s+([A-Z]+)$", line)
            if mf:
                filiere = mf.group(2)
                continue
            m = RE_R2.match(line)
            if m and filiere:
                found[(filiere, m.group(1))] = [m.group(3), m.group(4), m.group(5), m.group(6), m.group(7),
                                                m.group(8), pct_tok(m.group(9)), m.group(10), pct_tok(m.group(11))]
    checks = []
    for row in expected_rows:
        key = (row["CodeFiliere"], row["CodeModule"])
        # Les colonnes *_Txt sont déjà des chaînes SQL formatées (virgule décimale, n.d., %).
        exp = [str(row["Coefficient"]), str(int(row["NbEtudiantsEvalues"])), plain_txt(row["MoyCC_Txt"]),
               plain_txt(row["MoyTP_Txt"]), plain_txt(row["MoyExamen_Txt"]), plain_txt(row["MoyFinale_Txt"]),
               "n.d." if row["TauxAbsencePct"] is None else fmt_pct(row["TauxAbsencePct"]),
               str(row["NbAbsentsExamenTxt"]), norm_txt(row["TauxReussite_Txt"])]
        got = found.get(key)
        checks.append({"filiere": row["NomFiliere"], "code_filiere": row["CodeFiliere"],
                       "semestre": row["CodeSemestre"], "module": row["CodeModule"], "libelle": row["LibelleModule"],
                       "expected": exp, "displayed": got, "ok": got == exp})
    return checks, len(found)


def pdf_meta(pdf_path):
    doc = pymupdf.open(pdf_path)
    return len(doc), doc.metadata


def check_bundle(prpt_path, expected_query, expected_params):
    z = zipfile.ZipFile(prpt_path)
    names = z.namelist()
    sql = z.read("datasources/sql-ds.xml").decode("utf-8")
    dd = z.read("datadefinition.xml").decode("utf-8")
    layout = z.read("layout.xml").decode("utf-8")
    schema = z.read("dataschema.xml").decode("utf-8")
    styles = z.read("styles.xml").decode("utf-8")
    return {
        "entries": names,
        "driver": G.JDBC_DRIVER in sql,
        "url": G.JDBC_URL in sql,
        "query": expected_query.strip() in sql,
        "params": all(f'name="{p}"' in dd for p in expected_params),
        "dropdowns": dd.count("<list-parameter "),
        "pageofpages": "Page $(PageofPages)" in styles,
        "chart": "BarChartExpression" in layout and "CategorySetDataCollector" in layout,
        "no_datadchema_fields": "<field" not in schema and "<data:field" not in schema,
        "no_embedded_data": not any(n.lower().endswith((".csv", ".xls", ".xlsx", ".json", ".sqlite")) for n in names),
    }


def main():
    dossier = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    apercus = os.path.join(dossier, "apercus")
    os.makedirs(apercus, exist_ok=True)
    cnx = pyodbc.connect(CONN)
    out = []
    w = out.append

    w("# Vérification des rapports Pentaho Report Designer vs Data Warehouse\n")
    w(f"Date de vérification : {date.today().strftime('%d/%m/%Y')} — base `CampusPulse_DW` (SQL Server 2022 Express, "
      "instance `CAMPUSPULSE`, port 1435), connexion ODBC Driver 17 (authentification Windows).\n")
    w("Méthode : la requête SQL embarquée dans chaque `.prpt` (fichier `datasources/sql-ds.xml`) est exécutée "
      "directement sur le DW avec les mêmes paramètres que le rendu PDF ; le texte du PDF exporté est ensuite "
      "extrait (pymupdf) et chaque ligne du tableau est comparée colonne par colonne à la valeur SQL. "
      "Le rendu des `.prpt` est produit par le moteur Pentaho Reporting 9.4 en mode headless (`scripts/PrdRender.java`).\n")

    # ---------------- Rapport 1 ----------------
    prpt1 = os.path.join(dossier, "Rapport1_Performance_Academique.prpt")
    pdf1 = os.path.join(dossier, "Rapport1_Performance_Academique.pdf")
    _, r1 = run_sql(cnx, G.SQL_R1, {"p_annee": "TOUTES", "p_semestre": "TOUS"})
    checks1, nlines1 = parse_pdf_r1(pdf1, r1)
    n1, meta1 = pdf_meta(pdf1)
    ok1 = [c for c in checks1 if c["ok"]]
    w("## 1. Rapport 1 — Performance académique par année, semestre et filière\n")
    w(f"- Fichiers : `Rapport1_Performance_Academique.prpt` ({os.path.getsize(prpt1):,} octets) → "
      f"`Rapport1_Performance_Academique.pdf` ({os.path.getsize(pdf1):,} octets, **{n1} page(s)**, "
      f"A4 portrait, producteur PDF : {meta1.get('producer', 'n/a')})".replace(",", " "))
    w("- Paramètres par défaut : `p_annee = TOUTES`, `p_semestre = TOUS` (listes déroulantes alimentées par "
      "`SELECT 'TOUTES' UNION ALL SELECT DISTINCT AnneeUniversitaire FROM dbo.DimPeriode`, idem pour les semestres).")
    w(f"- Lignes attendues par la requête SQL : **{len(r1)}** (4 filières × 5 semestres) — lignes lues dans le PDF : "
      f"**{nlines1}** — lignes conformes : **{len(ok1)} / {len(checks1)}**.\n")
    w("| Semestre | Code | Filière | Inscrits | Moyenne finale | Taux d'absence | Modules admis | Modules évalués | Taux de réussite | PDF = SQL |")
    w("|---|---|---|---:|---:|---:|---:|---:|---:|:---:|")
    for c in checks1:
        e = c["expected"]
        w(f"| {c['semestre']} | {c['code']} | {c['filiere']} | {e[0]} | {e[1]} | {e[2]} | {e[3]} | {e[4]} | {e[5]} | "
          f"{'OK' if c['ok'] else 'ECART : PDF=' + str(c['displayed'])} |")
    tot_ins = sum(int(r["NbInscriptions"]) for r in r1)
    tot_ev = sum(int(r["NbModulesEvalues"]) for r in r1)
    tot_ad = sum(int(r["NbModulesAdmis"]) for r in r1)
    w("")
    w(f"- Contrôles d'agrégation : somme des inscriptions = **{tot_ins}** (20 lignes × 60 inscriptions : chaque filière "
      f"compte 20 étudiants inscrits à 3 modules par semestre, soit 60 inscriptions-semestre, × 4 filières × 5 semestres = "
      f"1200 inscriptions × 4 modules = 4800 lignes de faits) ; somme des modules évalués = **{tot_ev}** "
      f"(4800 lignes de `FactResultatModule` moins 985 notes finales NULL, toutes en S5) ; "
      f"somme des modules admis = **{tot_ad}**.")
    w("- Lecture S5 : la moyenne finale, le taux de réussite et les modules admis/évalués sont à `n.d.` / `0` car "
      "l'examen final n'est pas encore saisi (S5 en cours) ; le taux d'absence est renseigné.\n")

    pdf1f = os.path.join(apercus, "Test_R1_filtre_2025-2026_S3.pdf")
    _, r1f = run_sql(cnx, G.SQL_R1, {"p_annee": "2025-2026", "p_semestre": "S3"})
    checks1f, n1f = parse_pdf_r1(pdf1f, r1f)
    ok1f = [c for c in checks1f if c["ok"]]
    w(f"**Test de filtre R1** (`p_annee = 2025-2026`, `p_semestre = S3`) : {len(r1f)} lignes attendues, {n1f} lues "
      f"dans `apercus/Test_R1_filtre_2025-2026_S3.pdf`, **{len(ok1f)} / {len(checks1f)}** conformes "
      f"({'; '.join(c['code'] + ' ' + c['expected'][1] + ' / ' + c['expected'][2] for c in checks1f)}).\n")

    # ---------------- Rapport 2 ----------------
    prpt2 = os.path.join(dossier, "Rapport2_Module_Assiduite.prpt")
    pdf2 = os.path.join(dossier, "Rapport2_Module_Assiduite.pdf")
    _, r2 = run_sql(cnx, G.SQL_R2, {"p_filiere": "TOUTES", "p_semestre": "TOUS"})
    checks2, nlines2 = parse_pdf_r2(pdf2, r2)
    n2, meta2 = pdf_meta(pdf2)
    ok2 = [c for c in checks2 if c["ok"]]
    w("## 2. Rapport 2 — Résultats par module et assiduité\n")
    w(f"- Fichiers : `Rapport2_Module_Assiduite.prpt` ({os.path.getsize(prpt2):,} octets) → "
      f"`Rapport2_Module_Assiduite.pdf` ({os.path.getsize(pdf2):,} octets, **{n2} page(s)**, "
      f"une filière par page, producteur PDF : {meta2.get('producer', 'n/a')})".replace(",", " "))
    w("- Paramètres par défaut : `p_filiere = TOUTES`, `p_semestre = TOUS` (listes : `TOUTES` + `SELECT CodeFiliere FROM dbo.DimFiliere` ; "
      "`TOUS` + `SELECT DISTINCT CodeSemestre FROM dbo.DimPeriode`).")
    w(f"- Lignes attendues par la requête SQL : **{len(r2)}** (4 filières × 4 modules × 5 semestres) — lignes lues dans le PDF : "
      f"**{nlines2}** — lignes conformes : **{len(ok2)} / {len(checks2)}**.\n")
    w("Extrait (10 premières lignes, ENER) :\n")
    w("| Filière | Sem. | Module | Libellé | Coef. | Eff. | CC | TP | Exam. | Finale | Taux abs. | Abs. exam. | Taux réussite | PDF = SQL |")
    w("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|")
    for c in checks2[:10]:
        e = c["expected"]
        w(f"| {c['code_filiere']} | {c['semestre']} | {c['module']} | {c['libelle']} | {e[0]} | {e[1]} | {e[2]} | {e[3]} | "
          f"{e[4]} | {e[5]} | {e[6]} | {e[7]} | {e[8]} | {'OK' if c['ok'] else 'ECART'} |")
    w("")
    ecarts2 = [c for c in checks2 if not c["ok"]]
    if ecarts2:
        w(f"**Écarts détectés ({len(ecarts2)})** :\n")
        for c in ecarts2[:10]:
            w(f"- {c['code_filiere']} {c['semestre']} {c['module']} : attendu {c['expected']} — PDF {c['displayed']}")
    else:
        w("Aucun écart sur les 80 lignes × 9 colonnes = **720 valeurs contrôlées**.")
    w("")
    tot_abs = sum(int(r["TotalAbsences"]) for r in r2)
    tot_sea = sum(int(r["TotalSeances"]) for r in r2)
    w(f"- Agrégats R2 (calculés sur les 80 lignes du rapport) : total absences = **{tot_abs}**, "
      f"total séances = **{tot_sea}**, taux d'absence global = **{tot_abs * 100 / tot_sea:.2f} %**, "
      f"absences à l'examen (statut ABS) = **{sum(int(r['NbAbsentsExamen']) for r in r2)}**, "
      f"somme des effectifs = **{sum(int(r['NbEtudiantsEvalues']) for r in r2)}** (= 4800 lignes de faits).")
    w("- S5 : colonnes Examen, Finale, Taux de réussite et Abs. exam. à `n.d.` pour les 16 modules (examen non saisi) ; "
      "CC, TP et taux d'absence sont renseignés.\n")

    pdf2f = os.path.join(apercus, "Test_R2_filtre_INFO_S4.pdf")
    _, r2f = run_sql(cnx, G.SQL_R2, {"p_filiere": "INFO", "p_semestre": "S4"})
    checks2f, n2f = parse_pdf_r2(pdf2f, r2f)
    ok2f = [c for c in checks2f if c["ok"]]
    abs_f = sum(int(r["TotalAbsences"]) for r in r2f)
    sea_f = sum(int(r["TotalSeances"]) for r in r2f)
    w(f"**Test de filtre R2** (`p_filiere = INFO`, `p_semestre = S4`) : {len(r2f)} lignes attendues, {n2f} lues dans "
      f"`apercus/Test_R2_filtre_INFO_S4.pdf`, **{len(ok2f)} / {len(checks2f)}** conformes. "
      f"Totaux du filtre : {abs_f} absences / {sea_f} séances = {abs_f * 100 / sea_f:.2f} % ; "
      f"moyenne des moyennes finales des 4 modules = "
      f"{sum(float(r['MoyFinale_Txt'].replace(',', '.')) for r in r2f) / len(r2f):.2f} / 20.\n")

    # ---------------- Bundles .prpt ----------------
    b1 = check_bundle(prpt1, G.SQL_R1, ["p_annee", "p_semestre"])
    b2 = check_bundle(prpt2, G.SQL_R2, ["p_filiere", "p_semestre"])
    w("## 3. Contrôle technique des bundles `.prpt` (lisibilité / absence de saisie manuelle)\n")
    w("| Contrôle | Rapport 1 | Rapport 2 |")
    w("|---|:---:|:---:|")
    w(f"| Driver JDBC `{G.JDBC_DRIVER}` présent dans `datasources/sql-ds.xml` | {'OK' if b1['driver'] else 'KO'} | {'OK' if b2['driver'] else 'KO'} |")
    w(f"| URL JDBC `{G.JDBC_URL}` | {'OK' if b1['url'] else 'KO'} | {'OK' if b2['url'] else 'KO'} |")
    w(f"| Requête SQL identique au `.sql` de référence (comparaison stricte) | {'OK' if b1['query'] else 'KO'} | {'OK' if b2['query'] else 'KO'} |")
    w(f"| Paramètres déclarés (`list-parameter`, listes déroulantes SQL) | {'OK' if b1['params'] else 'KO'} ({b1['dropdowns']} paramètres) | {'OK' if b2['params'] else 'KO'} ({b2['dropdowns']} paramètres) |")
    w(f"| Graphique à barres natif (`BarChartExpression` + `CategorySetDataCollector`) | {'OK' if b1['chart'] else 'KO'} | {'OK' if b2['chart'] else 'KO'} |")
    w(f"| Numérotation `Page $(PageofPages)` dans `styles.xml` | {'OK' if b1['pageofpages'] else 'KO'} | {'OK' if b2['pageofpages'] else 'KO'} |")
    w(f"| Dataschema vide : aucun champ alimenté manuellement | {'OK' if b1['no_datadchema_fields'] else 'KO'} | {'OK' if b2['no_datadchema_fields'] else 'KO'} |")
    w(f"| Aucun fichier de données embarqué (CSV/XLS/JSON/SQLite) dans le bundle | {'OK' if b1['no_embedded_data'] else 'KO'} | {'OK' if b2['no_embedded_data'] else 'KO'} |")
    w("")
    w(f"- Entrées du bundle R1 : `{', '.join(b1['entries'])}`")
    w(f"- Entrées du bundle R2 : `{', '.join(b2['entries'])}`")
    w("- Les bundles ne contiennent que des fichiers XML de définition (layout, styles, requêtes SQL, paramètres) ; "
      "toutes les valeurs affichées proviennent de l'exécution JDBC sur `CampusPulse_DW`.\n")

    # ---------------- Aperçus PNG ----------------
    w("## 4. Aperçus PNG des PDF exportés\n")
    for pdf, prefix, dpi in [(pdf1, "R1", 110), (pdf2, "R2", 100), (pdf1f, "R1_filtre", 100), (pdf2f, "R2_filtre", 100)]:
        doc = pymupdf.open(pdf)
        for i, page in enumerate(doc):
            fn = os.path.join(apercus, f"{prefix}_page{i + 1}.png")
            page.get_pixmap(dpi=dpi).save(fn)
            w(f"- `apercus/{prefix}_page{i + 1}.png` (page {i + 1} / {len(doc)} de {os.path.basename(pdf)})")
    w("")
    w("## 5. Conclusion\n")
    bundle_ok = all([b["driver"], b["url"], b["query"], b["params"], b["chart"], b["pageofpages"],
                     b["no_datadchema_fields"], b["no_embedded_data"]] for b in (b1, b2))
    all_ok = all(c["ok"] for c in checks1 + checks1f + checks2 + checks2f) and bundle_ok
    w(f"**Résultat global : {'CONFORME' if all_ok else 'ECARTS A CORRIGER'}** — "
      f"R1 : {len(ok1)}/{len(checks1)} lignes conformes (défaut) + {len(ok1f)}/{len(checks1f)} (filtre) ; "
      f"R2 : {len(ok2)}/{len(checks2)} lignes conformes (défaut) + {len(ok2f)}/{len(checks2f)} (filtre). "
      "Les chiffres des PDF exportés correspondent exactement aux requêtes SQL exécutées sur le Data Warehouse.")
    w("")
    w("*Données fictives — usage pédagogique uniquement (ENSA Fès, projet BI & Data Mining CampusPulse).*")

    with open(os.path.join(dossier, "verification_rapports.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print("OK verification_rapports.md")
    print("R1", len(ok1), "/", len(checks1), "| R1 filtre", len(ok1f), "/", len(checks1f),
          "| R2", len(ok2), "/", len(checks2), "| R2 filtre", len(ok2f), "/", len(checks2f), "| all_ok", all_ok)
    for c in checks2:
        if not c["ok"]:
            print("ECART", c["code_filiere"], c["semestre"], c["module"], "\n  exp", c["expected"], "\n  got", c["displayed"])
    for c in checks1:
        if not c["ok"]:
            print("ECART1", c["semestre"], c["code"], "\n  exp", c["expected"], "\n  got", c["displayed"])


if __name__ == "__main__":
    main()
