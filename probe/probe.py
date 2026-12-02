import requests, os, json, concurrent.futures as cf
out='probe/out/je-cdn'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0','Origin':'https://jersey-now.pages.dev'}
names=['airportArrivals48h','airportDepartures48h','airportArrivals','airportDepartures','harbourArrivals48h','harbourDepartures48h','harbourArrivals','harbourDepartures',
 'seaArrivals48h','seaDepartures48h','ferryArrivals48h','ferryDepartures48h','harbourArrivals72h','harbourDepartures72h','shippingArrivals','shippingDepartures','vesselArrivals48h','vesselDepartures48h']
def get(n):
    u=f'https://cdn.ports.je/data/{n}.json'
    try:
        r=requests.get(u,headers=H,timeout=30); return n,{'code':r.status_code,'cors':r.headers.get('access-control-allow-origin'),'len':len(r.text),'head':r.text[:1500]}
    except Exception as e: return n,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,names))
# also find harbour page js references to cdn.ports.je
import re
from urllib.parse import urljoin
t=requests.get('https://www.ports.je/jerseyharbours/arrivals-departures/',headers=H,timeout=60).text
found=set(re.findall(r'cdn\.ports\.je/data/[A-Za-z0-9_]+\.json',t))
for s in sorted(set(re.findall(r'(?:src|href)="([^"]+\.js[^"]*)"',t))):
    try: js=requests.get(urljoin('https://www.ports.je/',s),headers=H,timeout=30).text
    except Exception: continue
    found|=set(re.findall(r'cdn\.ports\.je/data/[A-Za-z0-9_]+\.json',js)); found|=set(re.findall(r'/data/[A-Za-z0-9_]*(?:arbour|essel|ail|hip)[A-Za-z0-9_]*\.json',js))
res['_found']=sorted(found)
json.dump(res,open(out+'/r.json','w'),indent=1)
