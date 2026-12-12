import json, os, re, requests
out = 'probe/out/cars7'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Accept-Language": "en-GB,en;q=0.9"}
r = requests.get('https://www.castlecarsjersey.com/results.php?stock=reset', headers=BOT, timeout=40)
open(f'{out}/cas_list.html', 'w').write(r.text)
links = sorted(set(re.findall(r'href="https://www.castlecarsjersey.com(/cars/[^"]+/\d+/)"', r.text)))
res = {'links': links}
for i, l in enumerate(links[:2]):
    d = requests.get('https://www.castlecarsjersey.com' + l, headers=BOT, timeout=40)
    open(f'{out}/cas_d{i}.html', 'w').write(d.text); res[l] = d.status_code
json.dump(res, open(out + '/r.json', 'w'), indent=1)
