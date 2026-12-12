"""Offline experimental retrieval. Never used to authorize matching."""
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline
from sklearn.metrics.pairwise import cosine_similarity

def retrieve(csv_path,query,k=10):
    df=pd.read_csv(csv_path).drop_duplicates('external_id'); text=(df.brand.fillna('')+' '+df.composition.fillna('')).tolist()
    if not text:return []
    model=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,5)); matrix=model.fit_transform(text); scores=cosine_similarity(model.transform([query]),matrix)[0]
    return [{'brand':str(df.iloc[i].brand),'score':float(scores[i])} for i in scores.argsort()[::-1][:k]]
if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('query');a=p.parse_args();print(json.dumps(retrieve(a.csv,a.query),indent=2))
