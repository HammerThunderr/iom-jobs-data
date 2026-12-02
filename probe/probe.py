import requests, re, os, json
from urllib.parse import urljoin
out='probe/out/je-ports'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
res={}
for page in ['https://www.ports.je/jerseyharbours/arrivals-departures/','https://www.jerseyairport.com/flight/arrivals']:
    t=requests.get(page,headers=H,timeout=60).text
    srcs=sorted(set(re.findall(r'(?:src|href)="([^"]+\.js[^"]*)"',t)))
    hits=set()
    for s in srcs[:60]:
        try:
            js=requests.get(urljoin(page,s),headers=H,timeout=40).text
        except Exception: continue
        for m in re.finditer(r'["\'`]((?:https?:)?//[^"\'`\s]*(?:api|flight|vessel|sailing|arrival|departure|graphql)[^"\'`\s]*|/api/[^"\'`\s]+)["\'`]',js,re.I):
            hits.add(m.group(1)[:200])
        for m in re.finditer(r'.{120}(?:arrivals|vessel|sailings?|flightinfo|FlightInfo).{160}',js):
            if 'fetch' in m.group(0) or 'url' in m.group(0).lower() or 'api' in m.group(0).lower(): hits.add('CTX: '+m.group(0)[:280])
    # inline next data
    res[page]={'n_js':len(srcs),'hits':sorted(hits)[:80],'inline':re.findall(r'.{100}(?:arrivals|Arrivals)["\'].{200}',t)[:5]}
json.dump(res,open(out+'/r.json','w'),indent=1)
