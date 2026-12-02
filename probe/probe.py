import json, os, re, requests
from urllib.parse import urljoin, urlparse
out = 'probe/out/je-agents2'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36 JerseyNowBot/1.0", "Accept-Language": "en-GB"}
def get(u):
    try:
        r = requests.get(u, headers=H, timeout=25); return r.status_code, r.url, r.text
    except Exception as e:
        return 0, u, str(e)
PAGES = [
 'https://broadlandsjersey.com/sales/property-for-sale', 'https://broadlandsjersey.com/lettings/property-to-rent', 'https://broadlandsjersey.com/sales/property-for-sale?page=2',
 'https://www.livingroomproperty.com/buy', 'https://www.livingroomproperty.com/rent',
 'https://www.knightfrank.je/properties/residential/for-sale/jersey/all-types/all-beds', 'https://www.knightfrank.je/buying-property-jersey', 'https://www.knightfrank.je/properties/residential/to-let/jersey/all-types/all-beds',
 'https://www.lerestates.com/sale', 'https://www.lerestates.com/rent',
 'https://maillardandco.com/residential/sales', 'https://maillardandco.com/residential/lettings',
 'https://propertystorejersey.com/properties/for-sale/', 'https://propertystorejersey.com/properties/to-let/',
 'https://www.fineandcountry.je/sales/property-for-sale/jersey', 'https://www.fineandcountry.je/lettings/property-to-rent/jersey',
 'https://fallesproperties.com/residential-lettings/', 'https://www.selectpropertyjersey.com/index.php/search-results/',
 'https://solo.je/rentals', 'https://spiffy.je/property/?department=residential-sales', 'https://spiffy.je/property/?department=residential-lettings',
 'https://www.awproperties.je/', 'https://alexandercarmine.com/search/', 'https://www.columbiaestates.je/listings',
 'https://flatfee.je/property-search/', 'https://csps.je/property-list/', 'https://www.apm.je/sales/', 'https://www.apm.je/lettings/',
 'https://huntestates.com/', 'https://www.watsonhomes.je/properties-for-sale?start=0', 'https://www.watsonhomes.je/latest-properties',
 'https://search.savills.com/je/en/list/property-for-sale/channel-islands/jersey',
]
SKIP = re.compile(r'\.(css|js|png|jpe?g|ico|svg|woff2?|pdf|webp)(\?|$)|blog|news|facebook|twitter|instagram|linkedin|google|whatsapp|mailto|tel:', re.I)
res = {}
for u in PAGES:
    st, final, t = get(u)
    host = urlparse(final).netloc
    links = []
    for h in re.findall(r'href=["\']([^"\'#]+)', t):
        a = urljoin(final, h.replace('&amp;', '&'))
        if urlparse(a).netloc == host and not SKIP.search(a) and a not in links:
            links.append(a)
    d = {'status': st, 'final': final, 'len': len(t), 'links': links[:150],
         'pager': sorted({l for l in links if re.search(r'page[=/]|start=|offset=|/p\d', l)})[:20],
         'prices': len(re.findall(r'£\s?[\d,]{5,}', t)),
         'ldtypes': re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', t)[:30]}
    if 'awproperties' in u or len(t) < 2000:
        d['text'] = t[:1500]
    if 'savills' in u:
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
        if m:
            nd = m.group(1)
            d['nd_len'] = len(nd)
            d['nd_keys_sample'] = re.findall(r'"(\w+)":', nd)[:400]
            d['nd_urls'] = re.findall(r'"(/je/en/property-detail/[^"]+)"', nd)[:10]
            d['nd_snip'] = nd[nd.find('Jersey'):nd.find('Jersey') + 3000]
    res[u] = d
json.dump(res, open(f'{out}/pages.json', 'w'), indent=1)
B = 'https://sojbuslivetimespublic.azurewebsites.net/api/Values/v1/'
st, _, t = get(B + '120/49.1838/-2.1100/300/5')
open(f'{out}/bus_full.json', 'w').write(t[:8000])
st, _, t = get(B + 'GetRoutes')
open(f'{out}/bus_routes.json', 'w').write(t[:6000])
