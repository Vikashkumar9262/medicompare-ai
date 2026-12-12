import argparse,pandas as pd
from sklearn.ensemble import IsolationForest

def detect(path,external_id,seller,pack_units):
    d=pd.read_csv(path);d=d[(d.external_id==external_id)&(d.seller==seller)&(d.pack_units==pack_units)].copy();d=d.sort_values('observed_at');d['price']=pd.to_numeric(d.price)
    if len(d)<20 or d.kind.nunique()!=1:raise ValueError('Need 20+ observations of a single price type')
    model=IsolationForest(contamination='auto',random_state=42);d['anomaly']=model.fit_predict(d[['price']])==-1;return d[['observed_at','price','anomaly']]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('external_id');p.add_argument('seller');p.add_argument('pack_units',type=int);a=p.parse_args();print(detect(a.csv,a.external_id,a.seller,a.pack_units).to_string(index=False))
