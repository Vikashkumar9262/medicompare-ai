"""Train on independently labelled pairs: a_composition,...,b_release,label,group.
Group must isolate formulation families across splits; labels are catalogue matches, not clinical equivalence.
"""
import argparse,json,joblib,pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import classification_report,confusion_matrix
from xgboost import XGBClassifier
from machine_learning.feature_engineering import features

def train(path,out):
    d=pd.read_csv(path).fillna(''); keys=('composition','form','route','release'); X=[features({k:r['a_'+k] for k in keys},{k:r['b_'+k] for k in keys}) for _,r in d.iterrows()]; y=d.label.astype(int).to_numpy()
    if not set(y)=={0,1}:raise ValueError('Need positive and negative labels')
    tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(X,y,d.group));
    if len(set(y[tr]))<2 or len(set(y[te]))<2:raise ValueError('Both classes required in each grouped split')
    model=XGBClassifier(n_estimators=100,max_depth=3,random_state=42,n_jobs=2);import numpy as np; X=np.asarray(X); model.fit(X[tr],y[tr]); pred=model.predict(X[te]); metrics={'report':classification_report(y[te],pred,output_dict=True,zero_division=0),'confusion_matrix':confusion_matrix(y[te],pred,labels=[0,1]).tolist()};joblib.dump(model,out);print(json.dumps(metrics,indent=2));return metrics
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='models/matcher.joblib');a=p.parse_args();train(a.csv,a.out)
