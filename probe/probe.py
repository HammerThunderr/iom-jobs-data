import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-travel3'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB','Origin':'https://jersey-now.pages.dev'}
B='https://sojbuslivetimespublic.azurewebsites.net/api/Values/v1/'
U=['https://www.ports.je/jerseyharbours/arrivals-departures/', B+'GetRoutes', B+'BusStop/3895', B+'BusStop/2462',
   'https://www.condorferries.co.uk/sailing-updates','https://www.jerseyairport.com/flight/arrivals','https://www.jerseyairport.com/flight/departures']
def strip(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>','|',t); t=re.sub(r'\s+',' ',t); return re.sub(r'(\| ?)+','|',t)
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=60); t=r.text
        d={'code':r.status_code,'len':len(t),'final':r.url,'ctype':r.headers.get('content-type',''),'cors':r.headers.get('access-control-allow-origin')}
        if 'json' in d['ctype']: d['body']=t[:2500]
        else:
            s=strip(t)
            for kw in ['Arrivals','Sailing update','Cancel','Delay','Liberation','Clipper','Departures']:
                i=s.find(kw)
                if i>0: d.setdefault('snips',[]).append(s[max(0,i-150):i+900])
            d['scripts']=sorted(set(re.findall(r'<script[^>]+src="([^"]+)"',t)))[:15]
            d['apis']=sorted(set(re.findall(r'["\']((?:https?:)?//[^"\']*(?:api|json|graphql)[^"\']*|/api/[^"\']+)["\']',t)))[:20]
            d['jsondata']=[m[:400] for m in re.findall(r'(\{[^{}]*"(?:vessel|Vessel|sailing|flight|Flight)[^{}]*\})',t)][:5]
        return u,d
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
