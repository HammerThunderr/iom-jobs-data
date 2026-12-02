import requests, json, os
out='probe/out/je-ev3'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
res={}
r=requests.get('https://www.jersey.com/wp-json/wp/v2/events?per_page=5&page=3',headers=H,timeout=60).json()
for e in r:
    a=e.get('acf') or {}
    res[e['link']]={k:(v if k!='event_dates' else (v[:2] if isinstance(v,list) else v)) for k,v in a.items() if k not in ('long_description',)}
    res[e['link']]['_featured_media']=e.get('featured_media'); res[e['link']]['_keys']=list(e.keys())
try:
    f=requests.get('https://www.jersey.com/wp-json/vj-api/v1/whats-on-feed',headers=H,timeout=60)
    res['feed']={'code':f.status_code,'len':len(f.text),'head':f.text[:3000]}
except Exception as ex: res['feed']=str(ex)
json.dump(res,open(out+'/r.json','w'),indent=1)
