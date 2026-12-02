import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-travel2'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB','Origin':'https://jersey-now.pages.dev'}
B='http://sojbuslivetimespublic.azurewebsites.net/api/Values/v1/'
U=['https://m.gov.je/harbour/arrivals','https://m.gov.je/buses/','https://m.gov.je/buses','https://m.gov.je/bus/',
   B+'GetRoutes', B+'600/49.19/-2.11/30000/300', B+'GetMin/600/49.19/-2.11/30000/300', B+'BusStop/2524', B+'0/49.1868/-2.1069/400/20',
   'https://www.condorferries.co.uk/sailing-updates','https://www.condorferries.co.uk/ferry-travel-updates','https://www.condorferries.co.uk/',
   'https://www.ports.je/','https://www.ports.je/jersey-harbours/arrivals-and-departures/','https://m.gov.je/weather/']
def strip(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>','|',t); t=re.sub(r'\s+',' ',t); return re.sub(r'(\| ?)+','|',t)
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=40); t=r.text
        d={'code':r.status_code,'len':len(t),'final':r.url,'ctype':r.headers.get('content-type',''),'cors':r.headers.get('access-control-allow-origin')}
        if 'json' in d['ctype']: d['body']=t[:3000]
        else:
            d['title']=(re.search(r'<title[^>]*>(.*?)</title>',t,re.S) or [None,''])[1].strip()[:100]
            s=strip(t); i=s.lower().find('sailing'); d['text']=s[:1500]; d['sail']=s[i-200:i+1500] if i>0 else ''
            d['links']=sorted(set(l for l in re.findall(r'href="([^"#]+)"',t) if re.search(r'(?i)sail|update|status|arriv|depart|bus|stop|route',l)))[:40]
            d['apis']=sorted(set(re.findall(r'["\'](https?://[^"\']*(?:api|json)[^"\']*)["\']',t)))[:20]
        return u,d
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
