import json, os, re, requests
from urllib.parse import urljoin, urlparse
out = 'probe/out/cars2'; os.makedirs(out, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept-Language': 'en-GB,en;q=0.9', 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'}
starts = {
 'im': ['https://www.vanmossel.im/jacksons/stock', 'https://www.mylchreests.com/used-cars/', 'https://www.mylchreests.com/', 'https://www.im1.co.im/stock', 'http://bestcars.im/', 'http://cars4you.im/', 'http://www.bcccars.im/', 'http://www.bespokegroup.im/', 'http://www.bettridges.com/', 'http://www.carshop.co.im/', 'http://www.dwcars.info/', 'http://www.franklins.co.im/', 'http://www.kingswood-honda.com/', 'http://www.mikesmotors.im/', 'http://www.motor-mall.im/', 'http://www.oceanford.com/', 'https://bvsvehicles.com/', 'https://www.ssmotors.co.im/'],
 'je': ['https://www.vanmossel.je/motormall/stock', 'https://www.autocarejersey.com/used-cars/', 'https://belroyalmotors.com/cars/?car_condition=used-car', 'https://robertlintoncars.co.uk/cars/listing', 'https://rightcarjersey.com', 'https://www.auto95carsales.com/', 'https://www.trustfordjersey.co.uk', 'https://jacksonsci.com', 'https://castlecarsjersey.com', 'https://carz.je', 'https://gears.je', 'https://jjcars.je', 'https://leriche.je', 'https://apexmotorgroupltd.co.uk', 'https://automotive.je', 'https://bagotroad.com', 'https://carteblanche.je', 'https://freelance.je', 'https://motormall.je', 'https://www.themansellcollection.co.uk', 'https://www.jemec.je', 'https://www.ruellans.je', 'https://www.goodwinsgarage.co.uk', 'https://evolve.je'],
}
DETAIL = re.compile(r'/(vehicle|vehicles|stock|cars?|used[-_]?cars?|used|inventory|listing|car-details|details)/[^?#]*?([a-z0-9-]{12,}|\d{4,})', re.I)
LISTW = re.compile(r'(used|stock|pre-owned|our-cars|cars-for-sale|showroom|inventory|vehicles)', re.I)
def get(u):
    r = requests.get(u, headers=UA, timeout=25)
    return r, r.text
def summ(u, r, h):
    links = sorted({urljoin(r.url, m).split('#')[0] for m in re.findall(r'href=["\']([^"\'#]+)', h)})
    same = [l for l in links if urlparse(l).netloc.replace('www.','') == urlparse(r.url).netloc.replace('www.','')]
    det = [l for l in same if DETAIL.search(urlparse(l).path) and not re.search(r'\.(css|js|png|jpe?g|webp|svg)$', l)]
    lst = [l for l in same if LISTW.search(urlparse(l).path) and l not in det][:25]
    ld = re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', h, re.S)
    return {'status': r.status_code, 'final': r.url, 'len': len(h), 'title': (re.search(r'<title[^>]*>(.*?)</title>', h, re.S) or [None, ''])[1].strip()[:100],
            'gen': re.findall(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', h)[:3],
            'scripts': sorted({urlparse(urljoin(r.url, s)).netloc for s in re.findall(r'<script[^>]+src=["\']([^"\']+)', h)})[:12],
            'ifr': re.findall(r'<iframe[^>]+src=["\']([^"\']+)', h)[:5],
            'det_n': len(det), 'det': det[:8], 'lst': lst, 'ld': [x[:1500] for x in ld][:4], 'prices': len(re.findall(r'£\s?\d{1,3},\d{3}', h))}
res = {}
for isl, us in starts.items():
    for u in us:
        key = f'{isl} {u}'
        try:
            r, h = get(u)
            s = summ(u, r, h)
            open(f"{out}/{isl}_{urlparse(u).netloc}_list.html", 'w').write(h)
            if s['det']:
                try:
                    r2, h2 = get(s['det'][0])
                    s['detail'] = summ(s['det'][0], r2, h2)
                    s['detail'].pop('det', None); s['detail'].pop('lst', None)
                    open(f"{out}/{isl}_{urlparse(u).netloc}_detail.html", 'w').write(h2)
                except Exception as e:
                    s['detail'] = {'err': repr(e)[:150]}
            res[key] = s
        except Exception as e:
            res[key] = {'err': repr(e)[:200]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
