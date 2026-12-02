import json, os, re, requests
from urllib.parse import urljoin
out = 'probe/out/je-agents1'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36 JerseyNowBot/1.0", "Accept-Language": "en-GB"}
def get(u):
    try:
        r = requests.get(u, headers=H, timeout=25)
        return r.status_code, r.url, r.text
    except Exception as e:
        return 0, u, str(e)
SITES = {
 'broadlands': 'https://broadlandsjersey.com/', 'livingroom': 'https://www.livingroomproperty.com/',
 'knightfrank': 'https://www.knightfrank.je/', 'lerossignol': 'https://www.lerestates.com/',
 'maillard': 'https://maillardandco.com/', 'propertystore': 'https://propertystorejersey.com/',
 'savills': 'https://www.savills.je/', 'fineandcountry': 'https://www.fineandcountry.je/',
 'falles': 'https://fallesproperties.com/', 'select': 'https://www.selectpropertyjersey.com/',
 'solo': 'https://solo.je/', 'spiffy': 'https://spiffy.je/', 'aw': 'https://www.awproperties.je/',
 'carmine': 'https://alexandercarmine.com/', 'bull': 'https://www.bullandcompany.com/',
 'columbia': 'https://www.columbiaestates.je/', 'flatfee': 'https://flatfee.je/', 'westward': 'https://www.westward.je/',
 'csps': 'https://csps.je/', 'apm': 'https://www.apm.je/',
 'savills-search': 'https://search.savills.com/je/en/list/property-for-sale/channel-islands/jersey',
 'kf-search': 'https://www.knightfrank.co.uk/property-for-sale/jersey',
 'hunt-rent': 'https://huntestates.com/properties/type/rent/page/1/', 'finders-sales': 'https://www.finderskeepers.je/sales/',
 'finders-let': 'https://www.finderskeepers.je/lettings/', 'watson-sale': 'https://www.watsonhomes.je/properties-for-sale?start=0',
}
HINTS = ['acquaint', 'rss.xml', 'wp-content', 'propertyhive', 'property-hive', 'houzez', 'reapit', 'jupix', 'vebra', 'alto', 'expertagent', 'dezrez', 'wix', 'squarespace', 'webflow', 'next/static', '__NEXT_DATA__', 'joomla', 'shopify', 'application/ld+json', 'cloudflare', 'captcha', 'og:title']
res = {}
for k, u in SITES.items():
    st, final, t = get(u)
    links = sorted({urljoin(final, h) for h in re.findall(r'href=["\']([^"\'#]+)', t)})
    pl = [l for l in links if re.search(r'propert|sale|let|rent|buy|listing|search|home', l, re.I)][:120]
    title = re.search(r'<title[^>]*>(.*?)</title>', t, re.S | re.I)
    res[k] = {'status': st, 'final': final, 'len': len(t), 'title': title.group(1).strip()[:120] if title else '',
              'hints': [h for h in HINTS if h.lower() in t.lower()], 'links': pl,
              'rss': re.findall(r'/images/([A-Z]{3,6})/', t)[:5],
              'prices': re.findall(r'£\s?[\d,]{5,}', t)[:8]}
json.dump(res, open(f'{out}/agents.json', 'w'), indent=1)
# Bus API help
B = 'https://sojbuslivetimespublic.azurewebsites.net/'
bus = {}
st, _, t = get(B + 'Help')
bus['help_status'] = st
txt = re.sub(r'<[^>]+>', ' ', t); txt = re.sub(r'\s+', ' ', txt)
bus['help_text'] = txt[:6000]
bus['help_links'] = sorted(set(re.findall(r'href=["\']([^"\']*Help/Api[^"\']*)', t)))
for l in bus['help_links'][:20]:
    s2, _, t2 = get(urljoin(B + 'Help', l))
    x = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t2))
    bus['detail ' + l] = x[:1500]
st, _, t = get(B + 'api/Values/v1/0/49.1838/-2.1100/400/20')
bus['near'] = t[:3000]
try:
    stops = [s for s in json.loads(t).get('stops', [])][:3] if t.startswith('{') else []
except Exception:
    stops = []
bus['stopsParsed'] = stops
for s in stops:
    sid = s.get('StopNumber') or s.get('stopNumber') or s.get('Id') or s.get('id')
    for path in [f'api/Values/v1/BusStop/{sid}', f'api/Values/BusStop/{sid}', f'api/Values/v2/BusStop/{sid}']:
        s3, _, t3 = get(B + path)
        bus[path] = f'{s3} ' + t3[:1500]
json.dump(bus, open(f'{out}/bus.json', 'w'), indent=1)
