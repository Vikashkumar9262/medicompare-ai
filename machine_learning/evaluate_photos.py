"""CSV manifest: image_path,record_id; record IDs independently verified from package."""
import argparse,csv,json
from pathlib import Path
from machine_learning.real_catalog import load,retrieve
from deep_learning.medicine_ocr import extract_text

def main():
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);a=p.parse_args();art=load();valid={r['id'] for r in art['records']}
    n=top1=top5=fail=ood=ood_hits=0;rr=0;details=[]
    with a.manifest.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            ident=row['record_id'].strip();path=a.manifest.parent/row['image_path'];error=None
            if ident!='OUT_OF_CATALOGUE' and ident not in valid:raise ValueError(f'Unknown ground-truth record ID: {ident}; use OUT_OF_CATALOGUE only when checked')
            try:
                if path.stat().st_size>5*1024*1024:raise ValueError('oversize')
                hits=retrieve(extract_text(path.read_bytes()),art)
            except Exception as e:hits=[];error=type(e).__name__
            if ident=='OUT_OF_CATALOGUE':ood+=1;ood_hits+=bool(hits)
            else:
                n+=1;fail+=bool(error);rank=next((i+1 for i,r in enumerate(hits) if r['id']==ident),None);top1+=rank==1;top5+=rank is not None;rr+=1/rank if rank else 0
            details.append({'image':row['image_path'],'expected':ident,'retrieved':[r['id'] for r in hits],'error':error})
    print(json.dumps({'in_catalogue_images':n,'top1_accuracy':top1/n if n else None,'recall_at_5':top5/n if n else None,'mrr_at_5':rr/n if n else None,'ocr_errors':fail,'out_of_catalogue_images':ood,'out_of_catalogue_with_candidates':ood_hits,'details':details},indent=2))
if __name__=='__main__':main()
