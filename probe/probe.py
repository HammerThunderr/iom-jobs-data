import requests, os, json, re
from urllib.parse import urljoin
out='probe/out/je-rw'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
t=requests.get('https://m.gov.je/roadworks/',headers=H,timeout=60).text
i=t.find('Road closures'); open(out+'/roadworks.html','w').write(t[max(0,i-3000):i+30000])
res={}
lb=requests.get('https://libertybus.je/',headers=H,timeout=60).text
res['lb_html']=lb[:1200]
hits=set()
for s in sorted(set(re.findall(r'(?:src|href)="([^"]+\.js[^"]*)"',lb))):
    try: js=requests.get(urljoin('https://libertybus.je/',s),headers=H,timeout=60).text
    except Exception as e: hits.add('ERR '+s); continue
    hits.add(f'JS {s} {len(js)}')
    for m in re.finditer(r'["\'`]((?:https?:)?//[^"\'`\s]{4,160}|/api/[^"\'`\s]{2,120})["\'`]',js):
        u=m.group(1)
        if any(k in u.lower() for k in ['api','gtfs','timetable','stop','route','json','graphql','firebase','supabase','azure']): hits.add(u)
res['lb_hits']=sorted(hits)[:120]
for u in ['https://m.gov.je/buses/trackmybus']:
    tt=requests.get(u,headers=H,timeout=60).text
    res['tmb']=sorted(set(re.findall(r'["\']((?:https?:)?//[^"\']*(?:api|azure)[^"\']*)["\']',tt)))[:20]
json.dump(res,open(out+'/r.json','w'),indent=1)
