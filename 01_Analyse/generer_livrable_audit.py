
from pathlib import Path
import pandas as pd

# =====================================================
# CAMPUSPULSE - GENERATION DES LIVRABLES DE L'AUDIT
# =====================================================

ROOT = Path(r"C:\CampusPulse")
SOURCE_DIR = ROOT / "sources"
OUTPUT_DIR = ROOT / "01_Analyse"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------------------------------
# 1. FICHIERS SOURCES
# -----------------------------------------------------

FILES = {
    "Filieres": ("01_Filieres.xlsx", ["CodeFiliere"]),
    "Etudiants": ("02_Etudiants.xlsx", ["CodeEtudiant"]),
    "Modules": ("03_Modules.xlsx", ["CodeModule"]),
    "Periodes": ("04_Periodes.xlsx", ["CodePeriode"]),
    "Inscriptions": ("05_Inscriptions.xlsx", ["IDInscription"]),
    "Notes": ("06_Notes_CC_TP.xlsx", ["IDNote"]),
    "Assiduite": ("07_Assiduite.xlsx", ["IDAssiduite"]),
    "Examens": ("08_Examens_Finaux.xlsx", ["IDExamen"]),
}

# -----------------------------------------------------
# 2. DICTIONNAIRE DES DONNEES
# -----------------------------------------------------

DESCRIPTIONS = {
    "CodeFiliere": "Identifiant métier de la filière.",
    "NomFiliere": "Nom de la filière.",
    "Departement": "Département de rattachement.",
    "CodeEtudiant": "Identifiant métier de l'étudiant.",
    "LibelleEtudiant": "Nom ou libellé de l'étudiant fictif.",
    "Ville": "Ville associée à l'étudiant.",
    "TypeBac": "Type de baccalauréat.",
    "DateEntree": "Date d'entrée dans l'établissement.",
    "CodeModule": "Identifiant métier du module.",
    "LibelleModule": "Nom du module.",
    "CodeSemestre": "Code du semestre concerné.",
    "Coefficient": "Coefficient de pondération du module.",
    "Credits": "Nombre de crédits du module.",
    "CodePeriode": "Identifiant métier de la période.",
    "AnneeUniversitaire": "Année universitaire.",
    "DateDebut": "Date de début de la période.",
    "DateFin": "Date de fin de la période.",
    "Statut": "Statut de la période académique.",
    "IDInscription": "Identifiant de l'inscription.",
    "DateInscription": "Date d'enregistrement de l'inscription.",
    "StatutInscription": "Statut administratif de l'inscription.",
    "IDNote": "Identifiant de l'enregistrement de notes.",
    "NoteCC": "Note du contrôle continu sur 20.",
    "NoteTP": "Note des travaux pratiques sur 20.",
    "DateSaisie": "Date de saisie des notes.",
    "IDAssiduite": "Identifiant de l'enregistrement d'assiduité.",
    "NbSeances": "Nombre de séances.",
    "NbAbsences": "Nombre d'absences.",
    "DateMAJ": "Date de mise à jour.",
    "IDExamen": "Identifiant de l'examen.",
    "NoteExamen": "Note de l'examen final sur 20.",
    "DateExamen": "Date de l'examen final.",
}

# -----------------------------------------------------
# 3. REGLES DE QUALITE
# -----------------------------------------------------

RULES = [
    (
        "Doublon exact",
        "Conserver une seule occurrence.",
        "Les lignes sont strictement identiques."
    ),
    (
        "Doublon conflictuel sur identifiant",
        "Mettre les lignes concernées en rejet pour arbitrage.",
        "Éviter une suppression arbitraire."
    ),
    (
        "Doublon inscription-module",
        "Vérifier le groupe avant toute suppression.",
        "Le grain attendu est inscription × module."
    ),
    (
        "Note hors barème [0,20]",
        "Mettre la ligne en rejet et tracer la valeur.",
        "Une note doit respecter le barème."
    ),
    (
        "Valeur ABS",
        "Conserver comme indicateur d'absence.",
        "Ne jamais convertir automatiquement ABS en zéro."
    ),
    (
        "Note manquante",
        "Conserver NULL et tracer l'anomalie.",
        "Ne pas inventer de valeur."
    ),
    (
        "Note non numérique",
        "Mettre en rejet pour vérification.",
        "La valeur doit être interprétable."
    ),
    (
        "Nombre d'absences négatif",
        "Mettre la ligne en rejet.",
        "Un nombre d'absences ne peut pas être négatif."
    ),
    (
        "Absences supérieures aux séances",
        "Mettre en rejet pour vérification.",
        "Les absences ne peuvent dépasser les séances."
    ),
    (
        "Nombre de séances nul ou négatif",
        "Mettre en rejet pour vérification.",
        "Le calcul du taux d'absence serait invalide."
    ),
    (
        "Référence étrangère inconnue",
        "Mettre en rejet et tracer la référence.",
        "Préserver l'intégrité référentielle."
    ),
    (
        "Espaces parasites",
        "Supprimer les espaces en début et fin.",
        "Uniformiser les identifiants et libellés."
    ),
    (
        "Date invalide",
        "Mettre en rejet pour vérification.",
        "Éviter les conversions silencieuses."
    ),
]

# -----------------------------------------------------
# 4. GENERATION DU DICTIONNAIRE
# -----------------------------------------------------

def generate_dictionary():

    records = []

    for source, (filename, primary_keys) in FILES.items():

        filepath = SOURCE_DIR / filename

        if not filepath.exists():
            raise FileNotFoundError(
                f"Fichier source introuvable : {filepath}"
            )

        df = pd.read_excel(filepath)

        for column in df.columns:

            records.append({
                "Source": source,
                "Fichier": filename,
                "Colonne": column,
                "Type détecté": str(df[column].dtype),
                "Nb lignes source": len(df),
                "Valeurs manquantes": int(df[column].isna().sum()),
                "Valeurs distinctes": int(
                    df[column].nunique(dropna=True)
                ),
                "Identifiant métier": (
                    "Oui" if column in primary_keys else "Non"
                ),
                "Description": DESCRIPTIONS.get(
                    column,
                    "Description métier à compléter."
                )
            })

    return pd.DataFrame(records)


# -----------------------------------------------------
# 5. EXPORT DES LIVRABLES
# -----------------------------------------------------

def main():

    print("\n=== CAMPUSPULSE : AUDIT DES SOURCES ===\n")

    dictionary = generate_dictionary()

    rules = pd.DataFrame(
        RULES,
        columns=[
            "Anomalie",
            "Règle de traitement",
            "Justification"
        ]
    )

    # Dictionnaire de données
    dictionary_path = OUTPUT_DIR / "dictionnaire_donnees.xlsx"

    with pd.ExcelWriter(
        dictionary_path,
        engine="openpyxl"
    ) as writer:

        dictionary.to_excel(
            writer,
            sheet_name="Dictionnaire",
            index=False
        )

        for source in FILES:

            subset = dictionary[
                dictionary["Source"] == source
            ]

            subset.to_excel(
                writer,
                sheet_name=source,
                index=False
            )

    # Règles de qualité
    rules_path = OUTPUT_DIR / "regles_qualite.xlsx"

    with pd.ExcelWriter(
        rules_path,
        engine="openpyxl"
    ) as writer:

        rules.to_excel(
            writer,
            sheet_name="Regles",
            index=False
        )

    print("Livrables générés avec succès !\n")

    print(f"1. {dictionary_path}")
    print(f"2. {rules_path}")

    print("\n=== STATISTIQUES ===")

    print(f"Sources analysées : {len(FILES)}")
    print(f"Champs documentés : {len(dictionary)}")
    print(f"Règles de qualité : {len(rules)}")

    print("\n=== FIN DU TRAITEMENT ===")


if __name__ == "__main__":
    main()
