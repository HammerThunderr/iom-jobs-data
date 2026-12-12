import json, os, re, requests
out = 'probe/out/je3'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
res = {}
js = requests.get('https://libertybus.je/assets/index.bc2eba77.js', headers=BOT, timeout=30).text
res['js_len'] = len(js)
res['urls'] = sorted(set(re.findall(r'https?://[a-zA-Z0-9.\-]+(?:/[a-zA-Z0-9_\-./{}$]*)?', js)))[:200]
res['api_paths'] = sorted(set(re.findall(r'["\'`](/[a-z0-9_\-]*api[a-z0-9_\-/]*)', js)))[:100]
res['news_paths'] = sorted(set(re.findall(r'["\'`]([a-zA-Z0-9_\-/]*(?:news|article|post)[a-zA-Z0-9_\-/]*)["\'`]', js)))[:100]
open(f'{out}/lb.js', 'w').write(js)
h = requests.get('https://sthelier.je/dont-miss-bin-day-this-christmas-your-collections-calendar-is-here/', headers=BOT, timeout=30).text
imgs = re.findall(r'(https?://[^"\'\s]+Christmas-Collections[^"\'\s]+\.(?:png|jpe?g|pdf))', h)
res['sth_imgs'] = sorted(set(imgs))
for i, u in enumerate(sorted(set(imgs))[:3]):
    open(f'{out}/sth_{i}' + os.path.splitext(u)[1], 'wb').write(requests.get(u, headers=BOT, timeout=30).content)
json.dump(res, open(out + '/r.json', 'w'), indent=1)
