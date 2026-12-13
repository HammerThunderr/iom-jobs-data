import json, os, re, requests
out = 'probe/out/je5'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
urls = {
 'm_home': 'https://m.gov.je/',
 'm_carparks': 'https://m.gov.je/carparks',
 'm_carparks2': 'https://m.gov.je/carparking',
 'opendata': 'https://opendata.je/',
 'opendata_search': 'https://opendata.je/dataset/?q=car+park',
 'ports_tides': 'https://www.ports.je/tides',
 'ports_home': 'https://www.ports.je/',
 'ports_marinas': 'https://www.ports.je/marinas',
 'ports_weather': 'https://www.ports.je/weather',
}
res = {}
for k, u in urls.items():
    try:
        r = requests.get(u, headers=BOT, timeout=30)
        res[k] = {'status': r.status_code, 'final': r.url, 'len': len(r.text), 'ct': r.headers.get('content-type')}
        open(f'{out}/{k}.html', 'w').write(r.text)
        res[k]['links'] = sorted(set(l for l in re.findall(r'(?:href|src)="([^"]+)"', r.text) if re.search(r'car|park|gate|causeway|tide|marina|api|json|\.js', l, re.I)))[:60]
    except Exception as e:
        res[k] = {'err': repr(e)[:150]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
