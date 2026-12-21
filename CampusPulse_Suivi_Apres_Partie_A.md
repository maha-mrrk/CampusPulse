# CampusPulse --- Suivi du projet après la Partie A (Audit)

> Ce document complète le fichier Markdown consacré à la Partie A ---
> Audit des sources.\
> Il récapitule les travaux réalisés ensuite sur SQL Server, le Data
> Warehouse et la préparation de l'ETL Pentaho, ainsi que les
> difficultés rencontrées et l'état actuel.

## 1. Contexte et objectif

Le projet CampusPulse vise à construire une chaîne décisionnelle et de
Data Mining à partir de huit fichiers Excel : - intégration et
transformation des données avec Pentaho Data Integration (PDI / Spoon)
; - stockage dans un Data Warehouse SQL Server ; - exploitation dans
Power BI et Pentaho Report Designer ; - classification et prédiction des
résultats des étudiants.

La Partie A --- Audit, inventaire, qualité, nettoyage et contrôles ---
est documentée séparément. Le présent document couvre les travaux
réalisés après cette partie.

## 2. Environnement technique

  ----------------------------------------------------------------------------
  Élément                             Configuration
  ----------------------------------- ----------------------------------------
  Système                             Windows 10 Professionnel 64 bits, build
                                      19045

  Projet local                        `C:\CampusPulse`

  SQL Server historique               SQL Server 2008 R2, instance par défaut
                                      `MSSQLSERVER`

  Nouveau serveur                     SQL Server 2022 Express, instance nommée
                                      `CAMPUSPULSE`

  Base cible                          `CampusPulse_DW`

  Pentaho PDI                         `9.4.0.0-343`

  Installation Pentaho                `D:\Pentaho\data-integration`

  Pilote JDBC Microsoft               `mssql-jdbc-13.6.3.jre11.jar`

  Java                                Java 21 installé en complément de Java
                                      25 ; Pentaho doit être lancé avec une
                                      version Java compatible

  Dossier des scripts SQL             `C:\CampusPulse\02_SQL_Server\scripts`
  ----------------------------------------------------------------------------

Le dépôt Git du projet est `https://github.com/maha-mrrk/CampusPulse`.
Les sources brutes et les données nettoyées locales sont exclues du
dépôt.

## 3. SQL Server : installation d'une nouvelle instance

### 3.1 Problème initial

La connexion Pentaho vers l'ancien SQL Server 2008 R2 échouait avec une
erreur TLS :

``` text
The server selected protocol version TLS10 is not accepted by client preferences [TLS13, TLS12]
```

L'ancien moteur SQL Server 2008 R2 négociait TLS 1.0, alors que le
pilote JDBC récent et l'environnement Java refusaient ce protocole.

Il a donc été décidé de conserver SQL Server 2008 R2 et d'installer SQL
Server 2022 Express en parallèle, sans désinstaller l'ancienne instance.

### 3.2 Installation de SQL Server 2022 Express

-   Téléchargement de SQL Server 2022 Express depuis le site Microsoft.
-   Installation en mode **Custom**.
-   Dossier de téléchargement choisi : `D:\sqlQerver2022`.
-   Fonctionnalité sélectionnée : **Services du moteur de base de
    données**.
-   Installation en **instance nommée**.
-   Nom de l'instance et ID : `CAMPUSPULSE`.
-   Authentification : **Windows Authentication**.
-   Ajout de l'utilisateur Windows actuel comme administrateur SQL
    Server.
-   Les autres composants non nécessaires au projet n'ont pas été
    sélectionnés.

L'installation s'est terminée avec succès.

### 3.3 Connexion à la nouvelle instance dans SSMS

Dans SQL Server Management Studio, la connexion a été établie avec :

``` text
Server name: localhost\CAMPUSPULSE
Authentication: Windows Authentication
```

La version a été vérifiée avec :

``` sql
SELECT @@SERVERNAME AS Serveur, @@VERSION AS Version;
```

Résultat confirmé :

``` text
Microsoft SQL Server 2022 (RTM) - 16.0.1000.6 (X64)
Express Edition (64-bit)
```

### 3.4 Création de la base et recréation du schéma

La base `CampusPulse_DW` a été créée sur la nouvelle instance SQL Server
2022 :

``` sql
CREATE DATABASE CampusPulse_DW;
GO
```

Les quatre scripts SQL existants ont ensuite été exécutés dans SSMS,
connecté à `localhost\CAMPUSPULSE`, dans cet ordre :

1.  `01_creation_schemas.sql`
2.  `02_creation_tables_staging.sql`
3.  `03_creation_tables_dw.sql`
4.  `04_controles_dw.sql`

Les scripts sont enregistrés dans :

``` text
C:\CampusPulse\02_SQL_Server\scripts\
```

La vérification des tables a été effectuée avec :

``` sql
USE CampusPulse_DW;
SELECT TABLE_SCHEMA, TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
ORDER BY TABLE_SCHEMA, TABLE_NAME;
```

Le résultat attendu et constaté était : - 6 tables dans le schéma `dbo`
; - 8 tables dans le schéma `stg` ; - 2 tables dans le schéma `etl`.

La base de données créée sur SQL Server 2008 et celle créée sur SQL
Server 2022 sont deux bases indépendantes. Les scripts ont servi à
recréer la structure sur la nouvelle instance ; il ne s'agissait pas
d'une migration automatique des données.

## 4. Structure SQL créée

### 4.1 Schémas techniques

-   `dbo` : tables du Data Warehouse.
-   `stg` : tables de staging destinées à recevoir les données sources
    avant intégration.
-   `etl` : suivi des chargements et rejets.

### 4.2 Tables de staging

Les huit tables suivantes ont été créées :

-   `stg.Filieres`
-   `stg.Etudiants`
-   `stg.Modules`
-   `stg.Periodes`
-   `stg.Inscriptions`
-   `stg.Notes`
-   `stg.Assiduite`
-   `stg.Examens`

### 4.3 Tables techniques ETL

-   `etl.LogBatch` : journalisation des exécutions/chargements.
-   `etl.Rejets` : conservation des lignes rejetées et des informations
    associées.

### 4.4 Tables du Data Warehouse

Six tables ont été créées dans `dbo` :

1.  `dbo.DimFiliere`
2.  `dbo.DimEtudiant`
3.  `dbo.DimModule`
4.  `dbo.DimPeriode`
5.  `dbo.FactInscription`
6.  `dbo.FactResultatModule`

Les dimensions utilisent des clés techniques de type identité, par
exemple `FiliereKey`, `EtudiantKey`, `ModuleKey` et `PeriodeKey`, tout
en conservant les identifiants métier des sources.

`FactInscription` relie notamment l'étudiant, la filière et la période.
`FactResultatModule` porte les informations au grain inscription ×
module, notamment les notes, les informations d'examen et d'assiduité.

Des contraintes ont été prévues dans le schéma : clés primaires, clés
étrangères, unicité du couple inscription/module et contrôles de
cohérence sur les notes et l'assiduité. Les valeurs finales et les notes
d'examen du semestre S5 en cours doivent rester NULL lorsqu'elles ne
sont pas encore disponibles.

**Point d'architecture à garder en tête :** le modèle créé regroupe
notes et assiduité dans `FactResultatModule`. Le modèle conceptuel
initial envisageait aussi des faits séparés (`Fact_Notes`,
`Fact_Assiduite`), un fait de résultat semestriel et une dimension date.
Il faudra vérifier la cohérence du modèle final avec les exigences du
cahier des charges et justifier les choix de granularité dans le
rapport. Ne pas supprimer ou recréer les tables sans préparer une
migration contrôlée.

## 5. Configuration de la connexion réseau SQL Server 2022

### 5.1 Conflit de port identifié

Au départ, le port TCP `1434` avait été configuré dans les propriétés
TCP/IP de l'instance `CAMPUSPULSE`. Cependant, la vérification a montré
que le processus qui écoutait sur ce port était l'ancienne instance SQL
Server 2008 R2.

Commande utilisée :

``` powershell
Get-NetTCPConnection -LocalPort 1434 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess
```

Le PID `5484` a été identifié comme :

``` text
C:\Program Files\Microsoft SQL Server\MSSQL10_50.MSSQLSERVER\MSSQL\Binn\sqlservr.exe
```

Il s'agissait donc de SQL Server 2008 R2, et non de SQL Server 2022.

Les services ont été identifiés avec :

``` powershell
Get-CimInstance Win32_Service | Where-Object {$_.Name -like "MSSQL*" -or $_.Name -eq "SQLBrowser"} | Select-Object Name,State,PathName
```

Les deux instances sont présentes et fonctionnelles : - `MSSQLSERVER` :
ancienne instance SQL Server 2008 R2 ; - `MSSQL$CAMPUSPULSE` : nouvelle
instance SQL Server 2022.

### 5.2 Port TCP final

Le processus SQL Server 2022 a été identifié dans :

``` text
C:\Program Files\Microsoft SQL Server\MSSQL16.CAMPUSPULSE\MSSQL\Binn\sqlservr.exe
```

Le port TCP `1435` a ensuite été configuré dans :

**SQL Server Configuration Manager → Configuration du réseau SQL Server
→ Protocoles pour CAMPUSPULSE → TCP/IP → Propriétés → Adresses IP →
IPAll**

Paramètres : - Ports TCP dynamiques : vide ; - Port TCP : `1435`.

Après redémarrage du service **SQL Server (CAMPUSPULSE)**, le port a été
vérifié :

``` powershell
Get-NetTCPConnection -LocalPort 1435 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess
```

Le port `1435` était en écoute. Le PID `7400` a été identifié comme le
processus SQL Server 2022 :

``` text
C:\Program Files\Microsoft SQL Server\MSSQL16.CAMPUSPULSE\MSSQL\Binn\sqlservr.exe
```

### 5.3 Test TCP dans SSMS

Une connexion SSMS a finalement été établie avec :

``` text
Server name: tcp:localhost,1435
Authentication: Windows Authentication
```

Cela confirme que l'instance SQL Server 2022 accepte les connexions TCP
sur le port 1435.

## 6. Configuration du pilote JDBC dans Pentaho Spoon

### 6.1 Pilote

Le pilote Microsoft JDBC a été téléchargé et extrait. Le fichier utilisé
est :

``` text
mssql-jdbc-13.6.3.jre11.jar
```

Il a été copié dans le dossier `lib` de Pentaho :

``` text
D:\Pentaho\data-integration\lib
```

La classe du pilote est :

``` text
com.microsoft.sqlserver.jdbc.SQLServerDriver
```

### 6.2 Type de connexion

Dans Spoon, une connexion de type **Generic database** a été créée, car
le type Microsoft SQL Server proposé initialement utilisait un ancien
pilote jTDS qui n'était pas disponible.

Nom de la connexion :

``` text
CampusPulse_SQL2022
```

Paramètres configurés :

  --------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Champ                               Valeur
  ----------------------------------- --------------------------------------------------------------------------------------------------------------------------------
  Type                                Generic database

  Accès                               Native (JDBC)

  Classe pilote                       `com.microsoft.sqlserver.jdbc.SQLServerDriver`

  URL personnalisée                   `jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;encrypt=true;trustServerCertificate=true;integratedSecurity=true`

  Authentification                    Windows intégrée
  --------------------------------------------------------------------------------------------------------------------------------------------------------------------

URL complète :

``` text
jdbc:sqlserver://localhost:1435;databaseName=CampusPulse_DW;encrypt=true;trustServerCertificate=true;integratedSecurity=true
```

### 6.3 Résultat

La connexion a finalement réussi. Spoon a affiché :

``` text
Connecté à la Base de données [CampusPulse_SQL2022].
```

La connexion Pentaho ↔ SQL Server 2022 est donc opérationnelle.

## 7. Début de la préparation de l'ETL Pentaho

### 7.1 Première transformation

Dans Spoon : - création d'une nouvelle transformation ; - ouverture de
la palette de créations ; - recherche de l'étape de lecture Excel ; -
ajout de **Microsoft Excel Input**.

Le premier fichier prévu pour le test était le fichier nettoyé des
filières.

Le chemin exact du fichier est :

``` text
C:\CampusPulse\01_Analyse\donnees_nettoyees\Filieres_nettoye.xlsx
```

Attention : le fichier s'appelle `Filieres_nettoye.xlsx`, sans préfixe
`01_`.

### 7.2 Erreur du composant Excel Input

Dans l'étape **Microsoft Excel Input**, le type de fichier était
initialement réglé sur `Excel 97`. Il a été modifié vers :

``` text
Excel 2007 XLSX
```

Lors de l'ouverture de l'onglet **Feuilles** ou de la récupération des
noms de feuilles, Spoon a rencontré l'erreur :

``` text
Index -1 out of bounds for length 4
```

L'erreur s'est reproduite après redémarrage de Spoon et après saisie
manuelle du nom de feuille `Sheet1`.

La version de Pentaho installée est :

``` text
9.4.0.0-343
```

### 7.3 Vérification indépendante du fichier Excel

Le fichier a été testé avec Python et pandas :

``` powershell
python -c "import pandas as pd; f=r'C:\CampusPulse\01_Analyse\donnees_nettoyees\Filieres_nettoye.xlsx'; x=pd.ExcelFile(f); print('Feuilles :',x.sheet_names); print(pd.read_excel(f).head())"
```

Résultat :

``` text
Feuilles : ['Sheet1']
  CodeFiliere                NomFiliere               Departement
0        INFO   Informatique et données  Sciences et technologies
1       INDUS          Génie industriel  Sciences et technologies
2         LOG    Logistique et systèmes  Sciences économiques
3        ENER  Énergie et environnement  Sciences et technologies
```

Conclusion : le fichier Excel est lisible par pandas et contient bien la
feuille `Sheet1` et les trois colonnes attendues. Le problème rencontré
est lié au composant Spoon ou à son environnement, et non à une absence
de feuille dans le fichier.

## 8. Contournement envisagé : CSV

Pour éviter de perdre du temps avec le composant Microsoft Excel Input,
une solution de contournement a été proposée : convertir les huit
fichiers nettoyés Excel en CSV, puis utiliser **CSV File Input** dans
Pentaho.

Dossier de sortie prévu :

``` text
C:\CampusPulse\01_Analyse\donnees_csv
```

Commande de conversion proposée :

``` powershell
python -c "from pathlib import Path; import pandas as pd; src=Path(r'C:\CampusPulse\01_Analyse\donnees_nettoyees'); out=Path(r'C:\CampusPulse\01_Analyse\donnees_csv'); out.mkdir(exist_ok=True); files=list(src.glob('*_nettoye.xlsx')); [(pd.read_excel(f).to_csv(out/(f.stem+'.csv'),sep=';',index=False,encoding='utf-8-sig'),print('Converti :',f.name)) for f in files]; print('Total :',len(files),'fichiers')"
```

**Important :** cette conversion a été proposée, mais son exécution n'a
pas encore été confirmée. Le dossier `donnees_csv` et les fichiers CSV
ne doivent donc pas être considérés comme déjà créés.

Le séparateur prévu est le point-virgule (`;`) et l'encodage
`utf-8-sig`, afin de préserver les caractères accentués et de faciliter
la lecture des CSV.

## 9. État d'avancement actuel

  -----------------------------------------------------------------------
  Élément                             État
  ----------------------------------- -----------------------------------
  Partie A --- Audit et nettoyage     Terminée et documentée séparément

  Installation SQL Server 2022        Terminée
  Express                             

  Instance `CAMPUSPULSE`              Fonctionnelle

  Base `CampusPulse_DW` sur SQL       Créée
  Server 2022                         

  Scripts SQL 01 à 04                 Exécutés sur la nouvelle instance

  Tables `dbo`, `stg` et `etl`        Créées et vérifiées

  Configuration TCP de SQL Server     Port 1435 configuré
  2022                                

  Connexion TCP dans SSMS             Réussie

  Pilote JDBC Microsoft dans Pentaho  Installé

  Connexion Pentaho → SQL Server 2022 Réussie

  Première transformation Pentaho     Créée

  Lecture Excel avec Microsoft Excel  Bloquée par une exception Spoon
  Input                               

  Conversion des fichiers nettoyés en Solution proposée, exécution à
  CSV                                 confirmer

  Chargement des données dans les     Pas encore réalisé
  tables `stg`                        

  Chargement des dimensions et faits  Pas encore réalisé
  DW via PDI                          

  Power BI, rapports Pentaho et Data  À réaliser
  Mining                              
  -----------------------------------------------------------------------

## 10. Prochaines étapes recommandées

1.  Exécuter la conversion des huit fichiers nettoyés Excel en CSV.
2.  Vérifier que les huit CSV sont présents dans
    `01_Analyse\donnees_csv`.
3.  Dans Spoon, créer une transformation de test avec **CSV File Input**
    sur `Filieres_nettoye.csv`.
4.  Vérifier la détection des trois champs : `CodeFiliere`,
    `NomFiliere`, `Departement`.
5.  Ajouter une étape de sortie **Table Output** connectée à
    `CampusPulse_SQL2022`, vers `stg.Filieres`.
6.  Tester le chargement des quatre filières et contrôler le contenu de
    la table staging dans SSMS.
7.  Répéter le principe pour les sept autres fichiers, en vérifiant les
    types, les valeurs `ABS`, les dates et les règles de qualité.
8.  Construire ensuite les chargements des dimensions et des faits, en
    respectant les clés métier et les clés substituts.
9.  Ajouter la journalisation des lots et le traitement des rejets avec
    les tables du schéma `etl`.
10. Poursuivre avec Power BI, Pentaho Report Designer et la partie
    classification/prédiction.

## 11. Points de vigilance

-   Toujours vérifier que SSMS est connecté à `localhost\CAMPUSPULSE` ou
    `tcp:localhost,1435`, et non à l'ancienne instance SQL Server 2008.
-   Ne pas réutiliser le port 1434 pour SQL Server 2022 : il est occupé
    par l'ancienne instance sur cette machine.
-   L'URL JDBC actuellement validée utilise le port `1435`.
-   Ne pas supprimer les fichiers Excel nettoyés : ils restent les
    sources de référence pour l'ETL.
-   Les fichiers de rejet et les valeurs `ABS` doivent être traités
    explicitement ; ne pas les convertir arbitrairement en zéro.
-   Le chargement du Data Warehouse doit être réalisé par les
    transformations/jobs PDI, conformément à l'objectif du projet.
-   Ne pas déclarer la Partie B terminée tant que les données n'ont pas
    été chargées et contrôlées dans les tables de staging puis dans le
    DW.

------------------------------------------------------------------------

*Document de suivi --- CampusPulse. À mettre à jour au fur et à mesure
de l'avancement des parties B à G.*
