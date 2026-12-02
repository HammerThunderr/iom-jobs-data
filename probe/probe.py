import requests, os, json, re
out='probe/out/je-lb'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Origin':'https://libertybus.je','Referer':'https://libertybus.je/'}
js=requests.get('https://libertybus.je/assets/index.bc2eba77.js',headers=H,timeout=60).text
res={}
paths=sorted(set(re.findall(r'["\'`](/[a-zA-Z0-9_\-/{}$.:]*(?:stop|route|time|depart|journey|line|service|alert|disrupt|map|vehicle|live|search|place)[a-zA-Z0-9_\-/{}$.:]*)["\'`]',js,re.I)))
res['paths']=paths[:200]
ctx=[js[max(0,m.start()-200):m.end()+300] for m in re.finditer(r'api2\.libertybus\.je',js)][:5]
res['ctx']=ctx
for kw in ['fetch(','axios','baseURL','.get(`','.get("']:
    res['kw_'+kw]=[js[max(0,m.start()-120):m.end()+200] for m in re.finditer(re.escape(kw),js)][:8]
tries={}
for p in ['/','/api','/stops','/routes','/api/stops','/api/routes','/v1/stops','/v1/routes']:
    try:
        r=requests.get('https://api2.libertybus.je'+p,headers=H,timeout=30); tries[p]=[r.status_code,r.headers.get('content-type'),r.headers.get('access-control-allow-origin'),r.text[:300]]
    except Exception as e: tries[p]=str(e)
res['tries']=tries
json.dump(res,open(out+'/r.json','w'),indent=1)
