
from pathlib import Path
import pandas as pd

ROOT = Path(r"C:\CampusPulse")
OUT = ROOT / "01_Analyse"
AUDIT = OUT / "audit_resultats.xlsx"

# 1. STRATEGIE DE QUALITE
rules = [
    ["Q01", "Doublons exacts", "Supprimer les répétitions en conservant une occurrence.", "Correction automatique", "Les lignes sont strictement identiques."],
    ["Q02", "Doublons sur clé primaire", "Mettre les lignes conflictuelles en quarantaine pour arbitrage.", "Rejet / quarantaine", "Éviter de choisir arbitrairement une valeur."],
    ["Q03", "Doublons inscription + module", "Conserver une seule ligne si elle est identique ; sinon mettre en quarantaine.", "Contrôle métier", "Le grain attendu est inscription × module."],
    ["Q04", "Notes hors barème [0;20]", "Rejeter la valeur et conserver la valeur source dans le journal.", "Rejet", "Le barème académique est sur 20."],
    ["Q05", "Valeur ABS", "Conserver ABS comme information distincte, sans conversion en zéro.", "Conservation", "Une absence n'est pas une note nulle."],
    ["Q06", "Note manquante", "Conserver NULL et tracer le champ manquant.", "Conservation / traçabilité", "Ne pas inventer une note."],
    ["Q07", "Note non numérique", "Rejeter la valeur pour vérification, sauf ABS explicitement reconnu.", "Rejet / quarantaine", "Une valeur doit être interprétable."],
    ["Q08", "Nombre d'absences négatif", "Mettre la ligne en quarantaine.", "Rejet / quarantaine", "Une absence ne peut pas être négative."],
    ["Q09", "Absences supérieures aux séances", "Mettre la ligne en quarantaine.", "Rejet / quarantaine", "Les absences ne peuvent dépasser les séances."],
    ["Q10", "Nombre de séances nul ou négatif", "Mettre la ligne en quarantaine.", "Rejet / quarantaine", "Le suivi d'assiduité doit être calculable."],
    ["Q11", "Référence étrangère inconnue", "Rejeter la ligne dépendante et journaliser la référence inconnue.", "Rejet", "Préserver l'intégrité référentielle."],
    ["Q12", "Espaces parasites", "Supprimer les espaces en début et fin des champs texte.", "Correction automatique", "Uniformiser les libellés et les clés."],
    ["Q13", "Date invalide", "Mettre la ligne en quarantaine pour vérification.", "Rejet / quarantaine", "Ne pas transformer silencieusement une date."]
]

df_rules = pd.DataFrame(
    rules,
    columns=["ID_Regle", "Anomalie", "Action", "Traitement", "Justification"]
)

# 2. RELATIONS ET GRAIN
relations = [
    ["Filieres", "CodeFiliere", "-", "Une ligne par filière"],
    ["Etudiants", "CodeEtudiant", "CodeFiliere", "Une ligne par étudiant"],
    ["Modules", "CodeModule", "CodeFiliere", "Une ligne par module"],
    ["Periodes", "CodePeriode", "-", "Une ligne par période académique"],
    ["Inscriptions", "IDInscription", "CodeEtudiant, CodePeriode", "Une ligne par inscription"],
    ["Notes", "IDNote", "IDInscription, CodeModule", "Une ligne par inscription et module"],
    ["Assiduite", "IDAssiduite", "IDInscription, CodeModule", "Une ligne par inscription et module"],
    ["Examens", "IDExamen", "IDInscription, CodeModule", "Une ligne par inscription et module"]
]

df_rel = pd.DataFrame(
    relations,
    columns=["Source", "Cle_Primaire", "Cles_Etrangeres", "Grain_Attendu"]
)

# 3. CONTROLES APRES NETTOYAGE
controls = [
    ["C01", "Unicité des clés primaires", "Aucun doublon sur les clés primaires"],
    ["C02", "Unicité du grain métier", "Une seule ligne par inscription et module"],
    ["C03", "Valeurs obligatoires", "Aucune clé primaire vide"],
    ["C04", "Intégrité référentielle", "Aucune référence étrangère inconnue"],
    ["C05", "Validité des notes", "Toutes les notes numériques comprises entre 0 et 20"],
    ["C06", "Valeurs ABS", "ABS conservé distinctement de zéro"],
    ["C07", "Valeurs manquantes", "NULL conservé et documenté"],
    ["C08", "Validité de l'assiduité", "0 <= NbAbsences <= NbSeances"],
    ["C09", "Validité des dates", "Toutes les dates exploitables sont valides"],
    ["C10", "Espaces parasites", "Aucun espace inutile en début ou fin"],
    ["C11", "Traçabilité", "Toutes les lignes rejetées sont journalisées"],
    ["C12", "Conservation des données", "Les fichiers sources restent inchangés"],
    ["C13", "Reproductibilité", "Le traitement peut être rejoué sans doublonner les données"]
]

df_controls = pd.DataFrame(
    controls,
    columns=["ID_Controle", "Controle", "Resultat_Attendu"]
)

df_controls["Resultat_Observe"] = "A mesurer après ETL"
df_controls["Statut"] = "En attente"

# 4. EXPORT EXCEL
with pd.ExcelWriter(OUT / "strategie_qualite_donnees.xlsx", engine="openpyxl") as writer:
    df_rules.to_excel(writer, sheet_name="Strategie_Qualite", index=False)
    df_rel.to_excel(writer, sheet_name="Relations_Grain", index=False)
    df_controls.to_excel(writer, sheet_name="Controles_Apres", index=False)

    for ws in writer.book.worksheets:
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for column in ws.columns:
            max_length = max(len(str(cell.value or "")) for cell in column)
            ws.column_dimensions[column[0].column_letter].width = min(max_length + 3, 65)

print("=== CAMPUSPULSE : STRATEGIE QUALITE ===")
print("Regles documentees :", len(df_rules))
print("Sources documentees :", len(df_rel))
print("Controles apres nettoyage :", len(df_controls))
print("Livrable :", OUT / "strategie_qualite_donnees.xlsx")
print("Traitement termine avec succes.")
