import requests, re, os, json
from urllib.parse import urljoin
out='probe/out/je-daily2'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Origin':'https://jersey-now.pages.dev'}
def strip(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>','|',t); t=re.sub(r'\s+',' ',t); return re.sub(r'(\| ?)+','|',t)
res={}
# weather app data urls
t=requests.get('https://www.gov.je/weather/',headers=H,timeout=60).text
hits=set()
for s in sorted(set(re.findall(r'(?:src|href)="(/weather/[^"]+\.js)"',t))):
    try: js=requests.get(urljoin('https://www.gov.je',s),headers=H,timeout=40).text
    except Exception: continue
    hits|=set(re.findall(r'["\'`](https?://[^"\'`\s]{8,200})["\'`]',js))
res['weather_urls']=sorted(h for h in hits if not re.search(r'w3\.org|reactjs|github|mozilla|google-analytics|googletag|schema\.org',h))[:60]
# body text of pages
for name,u in [('waste','https://www.gov.je/Environment/WasteReduceReuseRecycle/WhyRecycle/Pages/RubbishCollections.aspx'),
               ('outhours','https://www.gov.je/Health/DoctorDentist/Doctors/pages/outhours.aspx'),
               ('emergency','https://www.gov.je/Health/Pages/Emergencies.aspx'),
               ('pharm','https://www.gov.je/Health/DoctorDentist/PharmacistsChemists/Pages/PharmacyOpeningHours.aspx'),
               ('runway','https://www.jerseyairport.com/flight/runway-cam'),
               ('hdontap','https://hdontap.com/stream/216480/st-ouens-bay-live-cam/about')]:
    try:
        r=requests.get(u,headers=H,timeout=40); s=strip(r.text)
        i=s.find('Body Content'); i = i if i>0 else 0
        res[name]={'code':r.status_code,'final':r.url,'text':s[i:i+6000],'iframes':re.findall(r'<iframe[^>]+src="([^"]+)"',r.text)[:6],
                   'media':sorted(set(re.findall(r'(https?://[^"\'\s]+(?:m3u8|\.jpg|embed[^"\'\s]*))',r.text)))[:15]}
    except Exception as e: res[name]=str(e)
json.dump(res,open(out+'/r.json','w'),indent=1)
