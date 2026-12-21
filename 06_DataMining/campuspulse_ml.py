# CampusPulse - Phase 5 Data Mining
# Classification (Admis/Non admis) + prediction S5
# IMPORTANT: aucune fuite d'information (pas de note examen/finale/decision en features)

import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (classification_report, confusion_matrix, accuracy_score,
                             precision_score, recall_score, f1_score)
from sklearn.dummy import DummyClassifier
import json
import warnings
warnings.filterwarnings('ignore')

BASE = Path(r'C:\CampusPulse\06_DataMining')
BASE.mkdir(exist_ok=True)

# 1) Chargement
df = pd.read_csv(BASE / 'dataset_ml_inscriptions.csv', sep=';', encoding='cp1252')
# nettoyage lignes sqlcmd
df = df[df['CodeEtudiant'].notna()]
df = df[~df['CodeEtudiant'].astype(str).str.contains('rows affected|lignes affect', case=False, na=False)]
df = df[~df['CodeEtudiant'].astype(str).str.startswith('-')]
df = df[df['CodeSemestre'].astype(str).isin(['S1','S2','S3','S4','S5'])].copy()

# types numériques
num_cols_all = ['TotalAbsences','TotalSeances','TauxAbsence','MoyCC','MoyTP','NbAbsCC','NbAbsTP','NbCCManquant','NbTPManquant','NbModules','MoyenneSemestrePonderee','NbModulesSansFinale']
for c in num_cols_all:
    df[c] = pd.to_numeric(df[c], errors='coerce')

print('Shape:', df.shape)
print(df['CodeSemestre'].value_counts().sort_index().to_dict())

# 2) Cible (historique S1-S4 uniquement)
hist = df[df['CodeSemestre'].isin(['S1','S2','S3','S4'])].copy()
s5 = df[df['CodeSemestre'] == 'S5'].copy()

# label: Admis si moyenne semestre ponderee >= 12
# On exclut les lignes sans moyenne calculable (ne devrait pas arriver sur S1-S4)
hist = hist[hist['MoyenneSemestrePonderee'].notna()].copy()
hist['Classe'] = np.where(hist['MoyenneSemestrePonderee'] >= 12, 'Admis', 'Non admis')
print('Historique:', hist.shape, 'S5:', s5.shape)
print('Répartition classe:\n', hist['Classe'].value_counts())
print('Répartition par semestre:\n', hist.groupby(['CodeSemestre','Classe']).size().unstack(fill_value=0))

# 3) Features (pas de fuite) 
# EXCLUS: MoyenneSemestrePonderee, NbModulesSansFinale, NoteExamen/Finale/Decision (absents du dataset), IDInscriptionSource
feature_cat = ['TypeBac','Ville','CodeFiliere','CodeSemestre']
feature_num = ['TotalAbsences','TotalSeances','TauxAbsence','MoyCC','MoyTP','NbAbsCC','NbAbsTP','NbCCManquant','NbTPManquant','NbModules']
# Justification: variables connues avant fin semestre (profil + assiduité + CC/TP). Aucune note examen/finale.

X = hist[feature_cat + feature_num].copy()
y = hist['Classe'].copy()

# 4) Split temporel (train = S1-S3, test = S4) - respecte causalité temporelle
train_mask = hist['CodeSemestre'].isin(['S1','S2','S3'])
test_mask = hist['CodeSemestre'].isin(['S4'])
X_train, y_train = X[train_mask], y[train_mask]
X_test, y_test = X[test_mask], y[test_mask]
print(f'Train: {X_train.shape} (S1-S3)  Test: {X_test.shape} (S4)')

# 5) Prétraitement
preprocess = ColumnTransformer([
    ('num', SimpleImputer(strategy='median'), feature_num),
    ('cat', Pipeline([('imp', SimpleImputer(strategy='most_frequent')),
                      ('ohe', OneHotEncoder(handle_unknown='ignore'))]), feature_cat)
])

models = {
    'Baseline_majorite': DummyClassifier(strategy='most_frequent'),
    'DecisionTree': DecisionTreeClassifier(max_depth=5, min_samples_leaf=10, random_state=42),
    'RandomForest': RandomForestClassifier(n_estimators=200, max_depth=6, min_samples_leaf=5, random_state=42),
    'LogisticRegression': LogisticRegression(max_iter=1000, random_state=42)
}

rows = []
fitted = {}
for name, model in models.items():
    pipe = Pipeline([('prep', preprocess), ('model', model)])
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    fitted[name] = pipe
    rows.append({
        'Modele': name,
        'Accuracy': round(accuracy_score(y_test, pred), 4),
        'Precision_Admis': round(precision_score(y_test, pred, pos_label='Admis', zero_division=0), 4),
        'Recall_Admis': round(recall_score(y_test, pred, pos_label='Admis', zero_division=0), 4),
        'F1_Admis': round(f1_score(y_test, pred, pos_label='Admis', zero_division=0), 4),
        'Precision_NonAdmis': round(precision_score(y_test, pred, pos_label='Non admis', zero_division=0), 4),
        'Recall_NonAdmis': round(recall_score(y_test, pred, pos_label='Non admis', zero_division=0), 4),
        'F1_NonAdmis': round(f1_score(y_test, pred, pos_label='Non admis', zero_division=0), 4),
    })
    print('\n===', name)
    print(confusion_matrix(y_test, pred, labels=['Admis','Non admis']))
    print(classification_report(y_test, pred, zero_division=0))

results = pd.DataFrame(rows)
print('\n=== COMPARAISON ===')
print(results.to_string(index=False))
results.to_csv(BASE / 'comparaison_modeles.csv', index=False, encoding='utf-8-sig')

# 6) Choix du modèle (meilleur F1 Admis / équilibre) - on prend RandomForest par défaut
best_name = 'RandomForest'
best = fitted[best_name]
# évaluation sur test
pred_best = best.predict(X_test)
cm = confusion_matrix(y_test, pred_best, labels=['Admis','Non admis'])
cm_df = pd.DataFrame(cm, index=['Réel_Admis','Réel_NonAdmis'], columns=['Pred_Admis','Pred_NonAdmis'])
cm_df.to_csv(BASE / 'confusion_matrix_test_S4.csv', encoding='utf-8-sig')
print('\nMatrice confusion (test S4, RandomForest):\n', cm_df)

# 7) Entraînement final sur tout l'historique S1-S4 pour prédire S5
final_model = Pipeline([('prep', preprocess), ('model', RandomForestClassifier(n_estimators=200, max_depth=6, min_samples_leaf=5, random_state=42))])
final_model.fit(X, y)

Xs5 = s5[feature_cat + feature_num].copy()
pred_s5 = final_model.predict(Xs5)
proba_s5 = final_model.predict_proba(Xs5)
classes = list(final_model.classes_)
# probabilité de la classe prédite
proba_pred = [float(proba_s5[i, classes.index(pred_s5[i])]) for i in range(len(pred_s5))]

out = s5[['IDInscriptionSource','CodeEtudiant','CodeFiliere','CodePeriode','AnneeUniversitaire','CodeSemestre']].copy()
out['Classe_Predite'] = pred_s5
out['Score_Confiance'] = np.round(proba_pred, 4)
out['Modele'] = 'RandomForest_v1'
out['Date_Prediction'] = pd.Timestamp.now().strftime('%Y-%m-%d')
out['Periode_Reference_Train'] = 'S1-S4 (2024-2025, 2025-2026)'
out['Commentaire'] = 'Prédiction fictive - ne pas utiliser pour décision individuelle réelle'
out.to_csv(BASE / 'predictions_S5.csv', index=False, encoding='utf-8-sig')
print('\nPrédictions S5:', out['Classe_Predite'].value_counts().to_dict())
print(out.head().to_string(index=False))

# 8) Export résumé JSON
summary = {
    'unite_statistique': 'inscription (etudiant x periode/semestre)',
    'grain': '1 ligne = 1 IDInscriptionSource',
    'train': 'S1-S3 (720 inscriptions)',
    'test': 'S4 (240 inscriptions)',
    'final_train': 'S1-S4 (960 inscriptions)',
    'prediction': 'S5 (240 inscriptions)',
    'features': feature_cat + feature_num,
    'features_exclues': ['NoteExamen','NoteFinaleModule','MoyenneSemestrePonderee','decision','NbModulesSansFinale'],
    'label': 'Admis si MoyenneSemestrePonderee >= 12 sinon Non admis (historique S1-S4)',
    'modeles': rows,
    'modele_retenu': best_name,
    'predictions_S5_repartition': out['Classe_Predite'].value_counts().to_dict(),
    'note': 'Données fictives. Pas de décision individuelle réelle.'
}
(BASE / 'resume_ml.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print('\nSaved outputs to', BASE)
