"""Evaluate deterministic formulation matcher against independent labelled CSV pairs."""
import argparse,csv,json
from backend.app.services.composition_matcher import signature,match

def evaluate(path):
    tp=tn=fp=fn=0; keys=('composition','form','route','release')
    with open(path,encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            pred=match(signature(*(r['a_'+k] for k in keys)),signature(*(r['b_'+k] for k in keys))); y=int(r['label']);
            if y not in (0,1):raise ValueError('label must be 0 or 1')
            if pred and y:tp+=1
            elif pred:fp+=1
            elif y:fn+=1
            else:tn+=1
    p=tp/max(1,tp+fp);rec=tp/max(1,tp+fn);return {'tp':tp,'tn':tn,'fp':fp,'fn':fn,'precision':p,'recall':rec,'f1':2*p*rec/max(1e-12,p+rec),'false_match_rate':fp/max(1,fp+tn)}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');a=p.parse_args();print(json.dumps(evaluate(a.csv),indent=2))
