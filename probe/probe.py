import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-travel'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB'}
U=['http://sojbuslivetimespublic.azurewebsites.net/Help','https://sojbuslivetimespublic.azurewebsites.net/Help',
   'http://sojbuslivetimespublic.azurewebsites.net/api/Values/v1/BusStops','http://sojbuslivetimespublic.azurewebsites.net/api/Values/v1/0',
   'https://m.gov.je/airport/departures','https://m.gov.je/airport/arrivals','https://m.gov.je/airport/',
   'https://m.gov.je/harbours/','https://m.gov.je/Harbour/Arrivals','https://m.gov.je/harbour/departures','https://m.gov.je/',
   'https://m.gov.je/roadworks/','https://gov.je/Travel/Roads/RoadClosures/Pages/ClosuresDelays.aspx',
   'https://www.ports.je/jersey-airport/','https://www.ports.je/jersey-harbours/','https://www.condorferries.co.uk/travel-updates',
   'https://www.libertybus.je/','https://www.libertybus.je/routes','https://www.libertybus.je/timetables']
def strip(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>','|',t); t=re.sub(r'\s+',' ',t); return re.sub(r'(\| ?)+','|',t)
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=40); t=r.text
        d={'code':r.status_code,'len':len(t),'final':r.url,'ctype':r.headers.get('content-type','')}
        if 'json' in d['ctype']: d['body']=t[:2500]
        else:
            s=strip(t); d['title']=(re.search(r'<title[^>]*>(.*?)</title>',t,re.S) or [None,''])[1].strip()[:100]
            d['text']=s[:2500]
            d['links']=sorted(set(re.findall(r'href="([^"#]+)"',t)))[:60]
            d['apis']=sorted(set(re.findall(r'["\'](/?api/[^"\']+|https?://[^"\']*api[^"\']*)["\']',t)))[:20]
        return u,d
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
