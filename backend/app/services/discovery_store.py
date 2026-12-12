"""Persistent unverified medicine leads, never inserted into the fitted index."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .marketplace_search import tokens
from .catalogue_comparison import key
from urllib.parse import urlsplit

DB = Path(__file__).resolve().parents[3] / 'data/processed/discovered_medicines.sqlite3'

def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS discoveries (id TEXT PRIMARY KEY, brand TEXT NOT NULL, brand_key TEXT NOT NULL, payload TEXT NOT NULL)')
    return db

def matching_hits(brand, hits):
    # Whole normalized brand tokens; a similar spelling is not a match.
    needle = tokens(brand)
    if not needle: return []
    out = []
    for h in hits or []:
        try:
            u = urlsplit(h['url'])
            if u.scheme != 'https' or not u.hostname or u.username or u.password or u.path.startswith('/go/v1/'): continue
            if ' '+needle+' ' not in ' '+tokens(h['title'])+' ': continue
            out.append({'url':h['url'], 'title':str(h['title'])[:300], 'snippet':str(h.get('snippet',''))[:700]})
        except (KeyError, ValueError, TypeError, AttributeError): continue
    return out[:8]

def save(brand, manufacturer, ingredients, form, hits):
    evidence = matching_hits(brand, hits)
    if not evidence or not key(ingredients): return None
    identity = json.dumps([tokens(brand),tokens(manufacturer),key(ingredients),form], sort_keys=True)
    ident = 'web-'+hashlib.sha256(identity.encode()).hexdigest()[:24]
    with connect() as db:
        previous = db.execute('SELECT payload FROM discoveries WHERE id=?',(ident,)).fetchone()
        old = json.loads(previous[0]) if previous else {}
        merged = {h['url']:h for h in old.get('sources',[]) + evidence}
        record = {'id':ident,'brand':brand,'manufacturer':manufacturer,'ingredients':ingredients,'dosage_form':form,
                  'status':'pending_review','label_origin':'user_checked_label_not_source_verified',
                  'sources':list(merged.values())[:12], 'first_seen':old.get('first_seen',datetime.now(timezone.utc).isoformat()),
                  'last_seen':datetime.now(timezone.utc).isoformat()}
        db.execute('INSERT INTO discoveries VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',
                   (ident,brand,tokens(brand),json.dumps(record,ensure_ascii=False)))
    db.close()
    return record

def find(brand):
    db=connect()
    try:
        rows=db.execute('SELECT payload FROM discoveries WHERE brand_key=? LIMIT 20',(tokens(brand),)).fetchall()
        return [json.loads(r[0]) for r in rows]
    finally: db.close()
