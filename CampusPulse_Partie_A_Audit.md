# CampusPulse --- Partie A : Audit et préparation des sources

**Projet :** CampusPulse --- Business Intelligence & Data Mining\
**Périmètre de cette partie :** inventaire des sources, audit qualité,
stratégie de traitement, nettoyage exploratoire et contrôles de
validation.\
**Répertoire du projet :** `C:\CampusPulse`\
**Dépôt GitHub :** `https://github.com/maha-mrrk/CampusPulse`\
**Branche :** `main`

------------------------------------------------------------------------

## 1. Objectif de la partie A

La première partie du projet consiste à comprendre les huit fichiers
Excel fournis, identifier leur structure et leurs anomalies, définir des
règles de qualité explicites, puis préparer les données pour les étapes
ETL et Data Warehouse.

Cette phase ne constitue pas encore le pipeline ETL final. Le nettoyage
Python réalisé ici sert à l'analyse, à la préparation et à la validation
initiale. Le pipeline d'intégration définitif sera construit avec
**Pentaho Data Integration (PDI)** et chargé dans **SQL Server**.

## 2. Environnement et organisation

-   Système de travail : Windows / PowerShell.
-   Projet local : `C:\CampusPulse`.
-   Python utilisé pour l'audit et les contrôles : Python 3.12.
-   Bibliothèques principales : Pandas et OpenPyXL.
-   Les données sources sont conservées dans `sources/`.
-   Les scripts et rapports d'audit sont rangés dans `01_Analyse/`.
-   Les fichiers nettoyés et les rapports de contrôle sont générés dans
    `01_Analyse/donnees_nettoyees/`.

### Structure concernée

``` text
CampusPulse/
├── sources/                         # 8 fichiers Excel originaux
├── 01_Analyse/
│   ├── audit_sources.py
│   ├── generer_livrable_audit.py
│   ├── generer_strategie_qualite.py
│   ├── nettoyer_sources.py
│   ├── controler_nettoyage.py
│   ├── controler_relations.py
│   ├── audit_resultats.xlsx
│   ├── dictionnaire_donnees.xlsx
│   ├── regles_qualite.xlsx
│   ├── strategie_qualite_donnees.xlsx
│   └── donnees_nettoyees/            # Généré localement, exclu de Git
└── .gitignore
```

## 3. Inventaire des sources

Huit fichiers Excel ont été audités :

  Fichier                    Entité                            Clé primaire identifiée
  -------------------------- --------------------------------- -------------------------
  `01_Filieres.xlsx`         Filières                          `CodeFiliere`
  `02_Etudiants.xlsx`        Étudiants                         `CodeEtudiant`
  `03_Modules.xlsx`          Modules                           `CodeModule`
  `04_Periodes.xlsx`         Périodes                          `CodePeriode`
  `05_Inscriptions.xlsx`     Inscriptions                      `IDInscription`
  `06_Notes_CC_TP.xlsx`      Notes de contrôle continu et TP   `IDNote`
  `07_Assiduite.xlsx`        Assiduité                         `IDAssiduite`
  `08_Examens_Finaux.xlsx`   Examens finaux                    `IDExamen`

### Volumétrie initiale

L'audit a identifié **14 985 lignes** et **43 champs** répartis sur les
huit sources.

  Source           Nombre initial de lignes
  -------------- --------------------------
  Filières                                4
  Étudiants                             240
  Modules                                80
  Périodes                                5
  Inscriptions                        1 206
  Notes                               4 805
  Assiduité                           4 803
  Examens                             3 842
  **Total**                      **14 985**

Les périodes comprennent quatre semestres clôturés et un semestre en
cours. Les inscriptions recensées ont le statut `Inscrit`. Les données
d'examens finaux concernent les semestres clôturés ; le semestre S5 est
en cours et ne doit pas disposer de résultats finaux utilisés comme
variables explicatives pour la prédiction.

## 4. Modèle relationnel identifié

Les clés et relations candidates identifiées pendant l'audit sont :

  Table enfant   Clé étrangère     Table parent   Clé référencée
  -------------- ----------------- -------------- -----------------
  Étudiants      `CodeFiliere`     Filières       `CodeFiliere`
  Modules        `CodeFiliere`     Filières       `CodeFiliere`
  Inscriptions   `CodeEtudiant`    Étudiants      `CodeEtudiant`
  Inscriptions   `CodePeriode`     Périodes       `CodePeriode`
  Notes          `IDInscription`   Inscriptions   `IDInscription`
  Notes          `CodeModule`      Modules        `CodeModule`
  Assiduité      `IDInscription`   Inscriptions   `IDInscription`
  Assiduité      `CodeModule`      Modules        `CodeModule`
  Examens        `IDInscription`   Inscriptions   `IDInscription`
  Examens        `CodeModule`      Modules        `CodeModule`

Relations principales : - Une filière peut concerner plusieurs
étudiants. - Une filière peut proposer plusieurs modules. - Un étudiant
peut avoir plusieurs inscriptions. - Une période peut contenir plusieurs
inscriptions. - Une inscription et un module peuvent être associés à des
enregistrements de notes, d'assiduité et d'examens.

**Grain métier candidat** des tables `Notes`, `Assiduite` et `Examens` :
une ligne par couple `(IDInscription, CodeModule)`. Les doublons de ce
grain ont été contrôlés après nettoyage.

## 5. Règles métier importantes

Les règles métier à respecter dans les traitements ultérieurs sont :

-   Note finale d'un module : `30 % CC + 20 % TP + 50 % examen`.
-   Moyenne semestrielle : moyenne pondérée par les coefficients des
    modules.
-   Décision : `Admis` si la moyenne semestrielle est supérieure ou
    égale à 12/20 ; sinon `Non admis`.
-   Les semestres S1 à S4 sont clôturés.
-   S5 est le semestre en cours pour l'année universitaire 2026--2027.
-   Les informations de fin de semestre (examen final, moyenne finale,
    décision finale) ne doivent pas être utilisées comme variables
    explicatives pour prédire les résultats de S5.
-   La valeur `ABS` doit être distinguée d'une note égale à zéro. Elle
    ne doit jamais être convertie automatiquement en 0.

## 6. Anomalies repérées lors de l'audit initial

L'audit initial a signalé notamment :

  -----------------------------------------------------------------------
  Source                              Anomalies observées
  ----------------------------------- -----------------------------------
  Assiduité                           6 identifiants dupliqués, 6
                                      doublons du couple
                                      inscription/module, 4 cas
                                      d'absences supérieures aux séances,
                                      3 lignes entièrement dupliquées, 3
                                      valeurs `NbAbsences` manquantes, 2
                                      nombres d'absences négatifs

  Examens                             4 identifiants dupliqués, 4
                                      doublons du couple
                                      inscription/module, 3 valeurs non
                                      numériques dans `NoteExamen`, 2
                                      lignes entièrement dupliquées, 2
                                      notes manquantes, 2 notes hors de
                                      \[0,20\]

  Inscriptions                        8 identifiants dupliqués, 4 lignes
                                      entièrement dupliquées, 2
                                      références étudiantes inconnues

  Notes                               9 valeurs `NoteCC` manquantes, 8
                                      identifiants dupliqués, 8 doublons
                                      du couple inscription/module, 6
                                      valeurs `NoteTP` non numériques, 4
                                      lignes entièrement dupliquées, 3
                                      notes `NoteCC` hors de \[0,20\], 2
                                      notes `NoteTP` hors de \[0,20\]
  -----------------------------------------------------------------------

Ces anomalies sont les constats de l'audit initial. Elles ne doivent pas
être confondues avec les lignes rejetées lors du script de nettoyage :
certaines anomalies se chevauchent, et les doublons strictement
identiques ont été supprimés séparément.

## 7. Stratégie de qualité définie

Un livrable Excel `strategie_qualite_donnees.xlsx` a été généré. Il
documente les règles, les traitements et les contrôles attendus.

Principes appliqués :

1.  **Doublons exacts :** supprimer les répétitions strictement
    identiques et conserver une occurrence.
2.  **Clé primaire dupliquée :** mettre en quarantaine les lignes
    portant une clé conflictuelle.
3.  **Grain métier dupliqué :** traiter les couples
    `(IDInscription, CodeModule)` dupliqués ; ne pas choisir
    arbitrairement une ligne conflictuelle.
4.  **Notes hors intervalle :** rejeter les notes numériques hors de
    \[0,20\].
5.  **Absence (`ABS`) :** conserver explicitement cette modalité, sans
    conversion en zéro.
6.  **Notes manquantes :** conserver la valeur manquante et la tracer.
7.  **Valeurs non numériques :** rejeter les valeurs non reconnues, à
    l'exception de `ABS`.
8.  **Absences négatives :** rejeter les enregistrements invalides.
9.  **Absences supérieures aux séances :** rejeter les enregistrements
    invalides.
10. **Références étrangères inconnues :** rejeter les lignes
    dépendantes.
11. **Espaces superflus :** normaliser les champs textuels en supprimant
    les espaces en début et fin.
12. **Dates invalides :** mettre les enregistrements concernés en
    quarantaine.
13. **Traçabilité :** conserver les motifs de rejet et produire des
    contrôles après traitement.

## 8. Nettoyage exploratoire réalisé avec Python

Le script `nettoyer_sources.py` lit les fichiers originaux depuis
`sources/` et écrit les résultats dans `01_Analyse/donnees_nettoyees/`.
Les fichiers originaux ne sont pas modifiés.

Fichiers produits : - Un fichier nettoyé par source :
`*_nettoye.xlsx`. - Des fichiers de rejets `*_rejets.xlsx` lorsqu'il y a
des lignes rejetées. - `rapport_nettoyage.xlsx`.

### Résultats affichés par le script

  -----------------------------------------------------------------------
  Source           Lignes initiales  Lignes conservées    Lignes rejetées
                                                                annoncées
  -------------- ------------------ ------------------ ------------------
  Filières                        4                  4                  0

  Étudiants                     240                240                  0

  Modules                        80                 80                  0

  Périodes                        5                  5                  0

  Inscriptions                1 206              1 200                  2

  Notes                       4 805              4 795                  6

  Assiduité                   4 803              4 794                  6

  Examens                     3 842              3 838                  2

  **Total**              **14 985**         **14 956**             **16**
  -----------------------------------------------------------------------

**Attention à l'interprétation des chiffres :** 14 985 lignes initiales
moins 14 956 lignes conservées donne une différence de 29 lignes. Le
script annonce 16 lignes rejetées et supprime également 13 doublons
strictement identiques. Il faut garder ces deux catégories séparées dans
le bilan. Les lignes annoncées comme rejetées ne représentent donc pas
toutes les lignes retirées.

## 9. Contrôle qualité après nettoyage

Le script `controler_nettoyage.py` a produit
`controle_qualite_apres.xlsx`.

Résultats :

  --------------------------------------------------------------------------
  Source                 Lignes Clés primaires Clés primaires       Doublons
                     contrôlées         nulles     dupliquées         exacts
                                                                   résiduels
  -------------- -------------- -------------- -------------- --------------
  Filières                    4              0              0              0

  Étudiants                 240              0              0              0

  Modules                    80              0              0              0

  Périodes                    5              0              0              0

  Inscriptions            1 200              0              0              0

  Notes                   4 795              0              0              0

  Assiduité               4 794              0              0              0

  Examens                 3 838              0              0              0
  --------------------------------------------------------------------------

Autres contrôles : - Notes `NoteCC` hors limites : 0. - Notes `NoteTP`
hors limites : 0. - Notes `NoteExamen` hors limites : 0. - Absences
négatives : 0. - Absences supérieures aux séances : 0.

Les cellules `NaN` du tableau de contrôle indiquent que la mesure ne
s'applique pas à la table concernée.

## 10. Contrôle des relations, du grain métier et des ABS

Le script `controler_relations.py` a produit
`controle_relations_grain.xlsx`.

### Clés étrangères

Les dix relations contrôlées ont chacune : - 0 valeur étrangère
manquante ; - 0 référence orpheline.

### Grain métier

  Table         Couples incomplets   Lignes appartenant à un couple dupliqué
  ----------- -------------------- -----------------------------------------
  Notes                          0                                         0
  Assiduité                      0                                         0
  Examens                        0                                         0

### Valeurs `ABS` conservées

  Table     Colonne          Nombre de `ABS`
  --------- -------------- -----------------
  Notes     `NoteCC`                       0
  Notes     `NoteTP`                       6
  Examens   `NoteExamen`                   3

Les valeurs `ABS` repérées dans les fichiers nettoyés sont toujours
présentes sous forme textuelle et ne sont pas assimilées à des notes
égales à zéro.

## 11. Scripts et livrables de la partie A

Scripts Python : - `audit_sources.py` : inventaire et audit initial des
huit sources. - `generer_livrable_audit.py` : génération des livrables
d'audit. - `generer_strategie_qualite.py` : génération de la stratégie
qualité. - `nettoyer_sources.py` : nettoyage exploratoire et export des
rejets. - `controler_nettoyage.py` : contrôles après nettoyage. -
`controler_relations.py` : contrôles des relations, du grain métier et
des `ABS`.

Livrables Excel : - `audit_resultats.xlsx` -
`dictionnaire_donnees.xlsx` - `regles_qualite.xlsx` -
`strategie_qualite_donnees.xlsx` - `rapport_nettoyage.xlsx` (dans
`donnees_nettoyees/`) - `controle_qualite_apres.xlsx` (dans
`donnees_nettoyees/`) - `controle_relations_grain.xlsx` (dans
`donnees_nettoyees/`)

## 12. Git et gestion des données

Le dépôt GitHub du projet est initialisé sur la branche `main` et
synchronisé avec le dépôt distant.

Les scripts et les livrables documentaires de la partie A sont
versionnés. Les données sensibles ou volumineuses ne doivent pas être
poussées dans le dépôt : - `sources/` est ignoré par Git. -
`01_Analyse/donnees_nettoyees/` est également ignoré par Git.

Le fichier `.gitignore` doit conserver ces exclusions. Les données
originales restent disponibles localement pour les futurs chargements
ETL.

## 13. Limites et points de vigilance

-   Le nettoyage Python est une préparation exploratoire ; il ne
    remplace pas le pipeline Pentaho exigé pour le projet.
-   Le contrôle des relations et des grains porte sur les colonnes et
    règles explicitement testées.
-   Les contrôles affichés ne prouvent pas à eux seuls que toutes les
    règles qualité possibles sont satisfaites.
-   Le bilan de nettoyage doit distinguer les doublons exacts supprimés
    des lignes rejetées.
-   Les fichiers de rejet doivent être conservés et examinés pour
    justifier les exclusions.
-   Les valeurs manquantes de notes doivent rester distinctes de `ABS`
    et de zéro.
-   La logique métier des moyennes et décisions doit être implémentée et
    testée dans les étapes ultérieures, pas déduite uniquement des
    fichiers d'audit.

## 14. État d'avancement et prochaine étape

### Partie A --- Audit et préparation

**État : audit initial, stratégie qualité, nettoyage exploratoire et
contrôles principaux réalisés.**

Les contrôles exécutés montrent : - aucune clé primaire nulle ou
dupliquée dans les fichiers nettoyés ; - aucun doublon exact résiduel
; - aucune référence étrangère manquante ou orpheline parmi les
relations contrôlées ; - aucun doublon du grain métier dans les trois
tables concernées ; - aucune note hors limites parmi les colonnes
contrôlées ; - aucune anomalie d'assiduité parmi les contrôles exécutés
; - conservation des neuf valeurs `ABS` recensées dans les colonnes
vérifiées.

### Partie B/C --- À commencer : SQL Server, SSMS et Pentaho

SQL Server et SQL Server Management Studio (SSMS) sont déjà installés
sur le poste.

Étapes suivantes : 1. Vérifier la connexion à l'instance SQL Server
depuis SSMS. 2. Créer la base `CampusPulse_DW`. 3. Concevoir les tables
de staging correspondant aux huit fichiers sources. 4. Configurer la
connexion JDBC entre Pentaho PDI et SQL Server. 5. Construire les
transformations PDI : extraction Excel, normalisation, contrôles,
dédoublonnage, routage des rejets et chargement. 6. Mettre en place un
job maître pour orchestrer les transformations. 7. Concevoir ensuite le
schéma dimensionnel du Data Warehouse (dimensions et tables de faits).

**Important :** les fichiers nettoyés par Python ne doivent pas être
considérés comme le chargement ETL final. Le traitement reproductible et
documenté demandé pour l'intégration sera réalisé avec Pentaho PDI et
SQL Server.
