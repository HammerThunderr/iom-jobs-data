import json, os, re, requests
out = 'probe/out/je7'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Origin": "https://jersey.hammerlabs.app"}
res = {}
for k, u in {
    'poj_weather': 'https://pojcdn.blob.core.windows.net/data/weather.json',
    'buoy_latest': 'https://pojsftp.blob.core.windows.net/bouydata/DataBuoy1/latest.json',
}.items():
    try:
        r = requests.get(u, headers=BOT, timeout=30)
        res[k] = {'status': r.status_code, 'len': len(r.text), 'acao': r.headers.get('access-control-allow-origin'), 'ct': r.headers.get('content-type'), 'lm': r.headers.get('last-modified')}
        open(f'{out}/{k}.json', 'w').write(r.text)
    except Exception as e:
        res[k] = {'err': repr(e)[:150]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
