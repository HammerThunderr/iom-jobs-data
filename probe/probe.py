import json, os, re, requests
from urllib.parse import urljoin, urlparse
out = 'probe/out/cars1'; os.makedirs(out, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
dirs = ['https://manx.life/directory/categories/used-car-dealer', 'https://www.manx.life/directory/car-dealer-in-isle-of-man',
        'https://www.manx.life/directory/used-car-dealerships-in-isle-of-man', 'https://mail.manx.life/directory/car-dealerships-in-isle-of-man',
        'https://jmtf.je/members', 'https://rides.je/dealers', 'https://autofinder.je/car-dealers-jersey', 'https://www.wheels.je/cars/dealers']
sites = ['https://www.mylchreests.com', 'https://www.jacksons.im', 'https://www.autocarejersey.com', 'https://belroyalmotors.com',
         'https://www.fallesusedcarsjersey.com', 'https://www.motor-mall.co.uk', 'https://www.robertlintoncars.co.uk', 'https://www.falles.co.uk']
res = {}
for u in dirs + sites:
    try:
        r = requests.get(u, headers=UA, timeout=25)
        h = r.text
        links = sorted({urljoin(r.url, m) for m in re.findall(r'href=["\']([^"\'#]+)', h)})
        ext = sorted({l for l in links if urlparse(l).netloc and urlparse(l).netloc != urlparse(r.url).netloc and not re.search(r'facebook|twitter|instagram|google|linkedin|youtube|apple\.com|tiktok|cloudflare|w3\.org|schema\.org', l)})
        used = [l for l in links if re.search(r'used|stock|vehicle|cars?/|search', l, re.I)][:60]
        gen = re.findall(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', h)
        scripts = sorted({urlparse(urljoin(r.url, s)).netloc for s in re.findall(r'<script[^>]+src=["\']([^"\']+)', h)})
        res[u] = {'status': r.status_code, 'final': r.url, 'len': len(h), 'title': (re.search(r'<title[^>]*>(.*?)</title>', h, re.S) or [None, ''])[1].strip()[:120],
                  'ext': ext[:150] if u in dirs else ext[:30], 'used': used, 'gen': gen, 'scripts': scripts, 'ld': re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', h)[:20]}
        open(f"{out}/{urlparse(u).netloc}{urlparse(u).path.replace('/', '_')}.html", 'w').write(h)
    except Exception as e:
        res[u] = {'err': repr(e)[:200]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
