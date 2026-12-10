"""Local classification demonstration; never for operational targeting."""
import sqlite3
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, balanced_accuracy_score, brier_score_loss

FEATURES=('household_size','displaced','food_gap_days','water_minutes','income_loss')

def evaluate(db_path: Path) -> dict:
    with sqlite3.connect(db_path) as db:
        rows=db.execute(f'SELECT {", ".join(FEATURES)}, needs_followup FROM surveys ORDER BY record_id').fetchall()
    a=np.array(rows); X,y=a[:,:-1],a[:,-1]
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
    model=make_pipeline(StandardScaler(),LogisticRegression(random_state=42,max_iter=1000))
    model.fit(Xtr,ytr); p=model.predict_proba(Xte)[:,1]
    baseline=np.full(len(yte),ytr.mean())
    return {'method':'StandardScaler + logistic regression','features':list(FEATURES),'train_rows':len(ytr),'test_rows':len(yte),'roc_auc':round(float(roc_auc_score(yte,p)),3),'balanced_accuracy':round(float(balanced_accuracy_score(yte,p>=.5)),3),'brier_score':round(float(brier_score_loss(yte,p)),3),'baseline_brier':round(float(brier_score_loss(yte,baseline)),3),'threshold':.5,'scope':'Synthetic demonstration only; no real household predictions, no operational use. Training and inference run locally.'}
