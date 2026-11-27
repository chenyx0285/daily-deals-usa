#!/usr/bin/env python3
"""Import manually verified Amazon offers into incoming_deals.json.

No scraping, no fabricated pricing, no API credentials.
CSV fields: title,category,price,reference_price,url,verified_at,price_basis,condition,membership
"""
import csv, json, sys, datetime as dt
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent

def main(source, destination):
    now=dt.datetime.now(dt.timezone.utc)
    records=[]; rejected=[]
    with open(source,encoding='utf-8-sig',newline='') as f:
        for line,row in enumerate(csv.DictReader(f),2):
            try:
                title=row['title'].strip(); category=row['category'].strip()
                price=float(row['price']); reference=float(row['reference_price'])
                url=row['url'].strip(); parsed=urlparse(url)
                host=(parsed.hostname or '').lower()
                verified=row['verified_at'].strip()
                stamp=dt.datetime.fromisoformat(verified.replace('Z','+00:00'))
                basis=row['price_basis'].strip(); condition=row['condition'].strip()
                if not title or not category or not basis or condition.lower()!='new':raise ValueError('missing details or not new')
                if parsed.scheme!='https' or not (host=='amazon.com' or host.endswith('.amazon.com')):raise ValueError('not amazon.com HTTPS')
                if not (price>0 and reference>price and price/reference<=.70):raise ValueError('discount below 30%')
                if stamp.tzinfo is None or not 0 <= (now-stamp.astimezone(dt.timezone.utc)).total_seconds() <= 36*3600:raise ValueError('unverified/stale timestamp')
                records.append({'title':title,'store':'Amazon','category':category,'price':round(price,2),'reference_price':round(reference,2),'url':url,'verified_at':verified,'price_basis':basis,'condition':'New','membership':row.get('membership','').strip()})
            except (KeyError,ValueError,TypeError,OverflowError) as e:
                rejected.append((line,str(e)))
    # Merge with existing incoming records; dedupe by URL. Preserve other stores.
    dest=Path(destination)
    old=json.loads(dest.read_text(encoding='utf-8')) if dest.exists() else {'products':[]}
    combined={p['url']:p for p in old.get('products',[]) if isinstance(p,dict) and 'url' in p}
    for p in records:combined[p['url']]=p
    dest.write_text(json.dumps({'products':list(combined.values())},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Imported {len(records)} Amazon records; rejected {len(rejected)}; total feed {len(combined)}')
    for line,reason in rejected:print(f'  row {line}: {reason}')

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: python import_amazon.py verified_amazon.csv incoming_deals.json')
    main(sys.argv[1],sys.argv[2])
