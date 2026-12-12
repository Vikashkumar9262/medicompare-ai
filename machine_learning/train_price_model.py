"""Forecast research: one product/seller/pack series, chronological holdout, lagged observations only."""
import argparse,json,joblib,pandas as pd
from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error,root_mean_squared_error

def train(path,external_id,seller,pack_units,out):
    d=pd.read_csv(path);d=d[(d.external_id==external_id)&(d.seller==seller)&(d.pack_units==pack_units)].copy();d['observed_at']=pd.to_datetime(d.observed_at);d=d.sort_values('observed_at');
    if d.observed_at.duplicated().any() or len(d)<40 or d.kind.nunique()!=1 or d.kind.iloc[0]=='demo':raise ValueError('Need >=40 distinct dated observations of one non-demo price type')
    d['price']=pd.to_numeric(d.price);d['lag1']=d.price.shift(1);d['lag2']=d.price.shift(2);d['lag3']=d.price.shift(3);d['rolling']=d.price.shift(1).rolling(5).mean();d=d.dropna();X=d[['lag1','lag2','lag3','rolling']];y=d.price;split=int(len(d)*.8);model=XGBRegressor(n_estimators=100,max_depth=3,random_state=42,n_jobs=2);model.fit(X.iloc[:split],y.iloc[:split]);pred=model.predict(X.iloc[split:]);metrics={'mae':mean_absolute_error(y.iloc[split:],pred),'rmse':root_mean_squared_error(y.iloc[split:],pred),'naive_mae':mean_absolute_error(y.iloc[split:],X.lag1.iloc[split:]),'evaluation':'one-step observed-history holdout'};joblib.dump(model,out);print(json.dumps(metrics,indent=2));return metrics
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('external_id');p.add_argument('seller');p.add_argument('pack_units',type=int);p.add_argument('--out',default='models/price.joblib');a=p.parse_args();train(a.csv,a.external_id,a.seller,a.pack_units,a.out)
