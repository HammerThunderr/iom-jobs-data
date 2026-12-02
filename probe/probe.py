import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-ev2'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB'}
U=['https://www.jersey.com/wp-json/wp/v2/events?per_page=3','https://www.jersey.com/wp-json/acf/v3/events?per_page=3',
   'https://www.jerseyoperahouse.co.uk/wp-json/wp/v2/events?per_page=3','https://artscentre.je/wp-json/wp/v2/whats-on?per_page=3',
   'https://www.jersey.com/wp-json/vj-api/v1','https://www.jersey.com/wp-json/vj/v1','https://www.jersey.com/wp-json/custom/v1']
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=60)
        d={'code':r.status_code,'len':len(r.text),'total':r.headers.get('X-WP-Total'),'pages':r.headers.get('X-WP-TotalPages')}
        try:
            j=r.json()
            if isinstance(j,list) and j:
                d['first']=json.dumps(j[0])[:6000]
            elif isinstance(j,dict):
                d['routes']=list((j.get('routes') or {}).keys())[:60]
                d['first']=json.dumps(j)[:1500]
        except Exception as e: d['err']=str(e); d['text']=r.text[:300]
        return u,d
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(6) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
