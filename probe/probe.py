import json, os, re, requests
out = 'probe/out/je6'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
res = {}
h = open('probe/out/je5/ports_weather.html').read()
chunks = sorted(set(re.findall(r'(/_next/static/chunks/[^"]+\.js)', h)))
for c in chunks:
    try:
        js = requests.get('https://www.ports.je' + c, headers=BOT, timeout=30).text
    except Exception:
        continue
    if re.search(r'Corbiere|ElizabethCastle|TideGate|Aubins', js):
        open(f'{out}/' + c.split('/')[-1], 'w').write(js); res.setdefault('hits', []).append(c)
for k, u in {'parking': 'https://m.gov.je/parking/', 'weather': 'https://m.gov.je/weather/'}.items():
    r = requests.get(u, headers=BOT, timeout=30); open(f'{out}/m_{k}.html', 'w').write(r.text); res[k] = [r.status_code, len(r.text)]
    res[k + '_links'] = sorted(set(re.findall(r'(?:href|src|data-[a-z-]+)="([^"]+)"', r.text)))[:80]
json.dump(res, open(out + '/r.json', 'w'), indent=1)
