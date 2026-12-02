import requests, os, json
out='probe/out/je-cdn2'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0','Origin':'https://jersey-now.pages.dev'}
res={}
for n in ['GetHarbourLive','HarbourData','airportArrivals48h']:
    r=requests.get(f'https://cdn.ports.je/data/{n}.json',headers=H,timeout=30)
    try:
        j=r.json()
        if isinstance(j,dict):
            res[n]={'code':r.status_code,'cors':r.headers.get('access-control-allow-origin'),'cache':r.headers.get('cache-control'),'keys':{k:(len(v) if isinstance(v,list) else v) for k,v in j.items()},
                    'samples':{k:v[:3] for k,v in j.items() if isinstance(v,list)}}
        else: res[n]={'code':r.status_code,'list':len(j),'sample':j[:4]}
    except Exception as e: res[n]={'code':r.status_code,'err':str(e),'head':r.text[:500]}
json.dump(res,open(out+'/r.json','w'),indent=1)
