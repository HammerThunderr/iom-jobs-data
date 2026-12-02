import json, os, requests, time
out = 'probe/out/je-bus2'; os.makedirs(out, exist_ok=True)
B = 'https://sojbuslivetimespublic.azurewebsites.net/api/Values/v1/'
r = {}
for path in ['0/49.21/-2.13/30000/3000', 'GetMin/0/49.21/-2.13/30000/3000']:
    t = time.time(); x = requests.get(B + path, timeout=60)
    j = x.json()
    r[path] = {'status': x.status_code, 'bytes': len(x.content), 'secs': round(time.time() - t, 1), 'keys': list(j.keys()),
               'nstops': len(j.get('stops') or []), 'sample': (j.get('stops') or [])[:2], 'cors': x.headers.get('Access-Control-Allow-Origin')}
json.dump(r, open(f'{out}/r.json', 'w'), indent=1)
