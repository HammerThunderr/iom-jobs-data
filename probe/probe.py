import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-daily'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB','Origin':'https://jersey-now.pages.dev'}
U=['https://www.gov.je/Environment/WasteReduceReuseRecycle/WhyRecycle/Pages/RubbishCollections.aspx',
   'https://www.gov.je/Health/DoctorDentist/PharmacistsChemists/Pages/PharmacyOpeningHours.aspx',
   'https://m.gov.je/weather/24hour','https://m.gov.je/weather/24-hour','https://m.gov.je/weather/5day','https://m.gov.je/weather/tides','https://m.gov.je/weather/tidetimes',
   'https://www.jersey.com/jersey-beach-cam','https://jersey.com/plan-your-break/before-you-visit/st-aubin-bay-cam',
   'https://www.gov.je/weather/','https://www.gov.je/Weather/Pages/Jersey-Forecast.aspx','https://opendata.gov.je/organization/weather',
   'https://sthelier.je/refuse-collection/','https://stjohn.je/refuse-collection/','https://stlawrence.je/refuse-and-recycling/','https://stmary.je/refuse-and-recycling','https://stsaviour.je/refuse-and-recycling/']
def strip(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>','|',t); t=re.sub(r'\s+',' ',t); return re.sub(r'(\| ?)+','|',t)
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=40); t=r.text
        d={'code':r.status_code,'len':len(t),'final':r.url,'title':(re.search(r'<title[^>]*>(.*?)</title>',t,re.S) or [None,''])[1].strip()[:100]}
        s=strip(t)
        for kw in ['Monday','Sunday','Tide','High','Collection','collection','Webcam','webcam','pharmac','Forecast','°C']:
            i=s.find(kw)
            if i>0: d.setdefault('snips',{})[kw]=s[max(0,i-200):i+700]; 
        d['links']=sorted(set(l for l in re.findall(r'(?:href|src)="([^"#]+)"',t) if re.search(r'(?i)json|api|blob|stream|m3u8|hdontap|iframe|embed|youtube|weather|tide|pdf|collection|refuse|bin',l)))[:40]
        d['iframes']=re.findall(r'<iframe[^>]+src="([^"]+)"',t)[:10]
        return u,d
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
