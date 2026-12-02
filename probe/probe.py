import requests, re, os, json
out='probe/out/je-daily3'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Origin':'https://jersey-now.pages.dev'}
res={}
t=requests.get('https://www.gov.je/Environment/WasteReduceReuseRecycle/WhyRecycle/Pages/RubbishCollections.aspx',headers=H,timeout=60).text
res['waste_links']=re.findall(r'<a[^>]+href="([^"]+)"[^>]*>([^<]*(?:waste collection days|Glass recycling[^<]*))</a>',t)
t=requests.get('https://www.gov.je/Health/DoctorDentist/PharmacistsChemists/Pages/PharmacyOpeningHours.aspx',headers=H,timeout=60).text
i=t.find('<table'); res['pharm_html']=t[i:i+5000]; res['pharm_rows']=len(re.findall(r'<tr',t))
for n in ['jerseyForecast','JerseyTide5Day','JerseyWarningStatusXML']:
    r=requests.get(f'https://prodgojweatherstorage.blob.core.windows.net/data/{n}.json',headers=H,timeout=40)
    res[n]={'code':r.status_code,'cors':r.headers.get('access-control-allow-origin'),'len':len(r.text),'head':r.text[:3500]}
json.dump(res,open(out+'/r.json','w'),indent=1)
