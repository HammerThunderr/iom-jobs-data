import json, os, re, requests, io
from urllib.parse import urljoin
out = 'probe/out/je-sections3'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Accept-Language": "en-GB"}
res = {}
def g(u, **k): return requests.get(u, headers=H, timeout=40, **k)
try:
    import pdfplumber
    r = g('https://www.gov.je/freedom of information library/id foi 7535 jersey public toilet locations 20240627.pdf')
    rows = []
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        for p in pdf.pages:
            for t in p.extract_tables():
                rows += t
    res['toilets'] = rows
except Exception as e:
    res['toilets'] = repr(e)
def page(u):
    r = g(u); t = r.text
    body = re.sub(r'<(script|style|svg|noscript)[^>]*>.*?</\1>', ' ', t, flags=re.S)
    links = [(urljoin(r.url, h), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', a)).strip()) for h, a in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', body, re.S)]
    txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' \n', body))
    return {'status': r.status_code, 'final': r.url, 'links': links[:400], 'text': txt[:8000]}
for k, u in {'vol_partners': 'https://www.volunteer.je/our-partner-organisations/',
             'online_services': 'https://www.gov.je/onlineservices',
             'gov_home': 'https://www.gov.je/'}.items():
    try: res[k] = page(u)
    except Exception as e: res[k] = repr(e)
W = 'https://www.jersey.com/wp-json/wp/v2/'
for q in ['points-of-interest?per_page=2&lang=en', 'attractions?per_page=2&lang=en', 'food-and-drink?per_page=1&lang=en&_fields=id,link,lang,acf']:
    try:
        r = g(W + q); j = r.json()
        res['wp ' + q] = {'total': r.headers.get('X-WP-Total'), 'items': [{'lang': x.get('lang'), 'link': x.get('link'), 'featured_media': x.get('featured_media'),
                         'acf': {kk: str(vv)[:400] for kk, vv in (x.get('acf') or {}).items() if not kk.startswith('shortened')}} for x in j]}
    except Exception as e: res['wp ' + q] = repr(e)
json.dump(res, open(f'{out}/r.json', 'w'), indent=1)
