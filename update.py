"""Validate retailer offers already supplied by a trusted feed; does not scrape stores."""
import datetime as dt
import json
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
NOW = dt.datetime.now(dt.timezone.utc)
NY = ZoneInfo('America/New_York')
HOSTS = {'Amazon':'amazon.com','Walmart':'walmart.com','Target':'target.com','Best Buy':'bestbuy.com','eBay':'ebay.com'}

def check(item):
    try:
        price = float(item['price']); reference = float(item['reference_price'])
        store = item['store']; hostname = (urlparse(item['url']).hostname or '').lower()
        if store not in HOSTS or urlparse(item['url']).scheme != 'https': return None
        domain = HOSTS[store]
        if hostname != domain and not hostname.endswith('.' + domain): return None
        if not (price > 0 and reference > price and price/reference <= .70): return None
        if not all(isinstance(item.get(k),str) and item[k].strip() for k in ('title','category','verified_at','price_basis','condition')): return None
        timestamp = dt.datetime.fromisoformat(item['verified_at'].replace('Z','+00:00'))
        if timestamp.tzinfo is None: return None
        age = (NOW - timestamp.astimezone(dt.timezone.utc)).total_seconds()
        if not (0 <= age <= 36*3600): return None
        return {**item,'price':price,'reference_price':reference}
    except (ValueError,TypeError,KeyError,OverflowError):
        return None

out_path = ROOT / 'deals.json'
feed_path = ROOT / 'incoming_deals.json'
existing = json.loads(out_path.read_text(encoding='utf-8')) if out_path.exists() else {'products':[]}
# Use incoming feed when present; otherwise revalidate existing records to expire old quotes.
source = json.loads(feed_path.read_text(encoding='utf-8')) if feed_path.exists() else existing
verified = [p for item in source.get('products',[]) if (p := check(item)) is not None]
if verified != existing.get('products',[]):
    output = {'updated_at': NOW.astimezone(NY).isoformat(timespec='minutes'), 'products': verified}
    out_path.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Updated verified records:',len(verified))
else:
    print('No changes. Verified records:',len(verified))
if not feed_path.exists(): print('No retailer feed configured; only existing data was checked.')
