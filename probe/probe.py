import json, os, sys, time
sys.path[:0] = ['probe/jersey/scripts', 'probe/jersey/scripts/property']
os.environ['AGENT_ONLY'] = 'hunt,broadlands,lerossignol,propertystore,fineandcountry,spiffy,apm,select,solo,csps,knightfrank'
import generic, common
from concurrent.futures import ThreadPoolExecutor
out = 'probe/out/je-agents3'; os.makedirs(out, exist_ok=True)
def one(a):
    t = time.time(); r = {'name': a['name']}
    try:
        links = generic.discover(a)
        r['counts'] = {k: sum(1 for v in links.values() if v[0] == k) for k in ('sale', 'rent')}
        r['cards'] = {str(v[1]): sum(1 for x in links.values() if x[1] == v[1]) for v in links.values()}
        sample = []
        for kind in ('rent', 'sale'):
            for url in [u for u, v in sorted(links.items()) if v[0] == kind][:4]:
                res = common.get(url, delay=0.5)
                if not res:
                    sample.append({'url': url, 'err': 'fetch'}); continue
                f = generic.parse(res.text, url, kind, a['name'])
                f['url'] = url; sample.append(f)
        r['sample'] = sample
    except Exception as e:
        r['error'] = repr(e)
    r['secs'] = round(time.time() - t)
    return a['code'], r
with ThreadPoolExecutor(6) as ex:
    res = dict(ex.map(one, generic.AGENTS))
json.dump(res, open(f'{out}/result.json', 'w'), indent=1, default=str)
