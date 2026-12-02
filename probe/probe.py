import json, os, re, requests, io
from urllib.parse import urljoin
out = 'probe/out/je-sections2'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Accept-Language": "en-GB"}
res = {}
def g(u, **k):
    return requests.get(u, headers=H, timeout=40, **k)
# toilets PDF
try:
    r = g('https://www.gov.je/freedom of information library/id foi 7535 jersey public toilet locations 20240627.pdf')
    from pypdf import PdfReader
    pdf = PdfReader(io.BytesIO(r.content))
    res['toilets_pdf'] = {'status': r.status_code, 'pages': len(pdf.pages), 'text': '\n'.join(p.extract_text() for p in pdf.pages)[:12000]}
except Exception as e:
    res['toilets_pdf'] = {'err': repr(e)}
try:
    r = g('https://opendata.gov.je/dataset/5da76617-2f5f-47f7-85be-967b7336e6af/resource/b7cb5cf9-46e4-4da3-8ced-e2632062b8b3/download/public-toilet-location-in-jersey.json')
    res['toilets_json'] = {'status': r.status_code, 'text': r.text[:3000], 'len': len(r.text)}
except Exception as e:
    res['toilets_json'] = {'err': repr(e)}
for k, u in {'volunteer': 'https://volunteer.je/', 'volunteer_opps': 'https://volunteer.je/opportunities', 'c103': 'https://www.channel103.com/radio/listen/'}.items():
    try:
        r = g(u); t = r.text
        res[k] = {'status': r.status_code, 'final': r.url, 'len': len(t),
                  'links': sorted({urljoin(r.url, h) for h in re.findall(r'href=["\']([^"\'#]+)', t)})[:150],
                  'streams': sorted(set(re.findall(r'https?://[^"\'\s<>]+(?:\.m3u8|\.mp3|\.aac|/stream[^"\'\s<>]*|\.pls|listen[^"\'\s<>]*)', t)))[:30],
                  'ld': re.findall(r'"@type"\s*:\s*"(\w+)"', t)[:20], 'gen': re.findall(r'<meta name="generator"[^>]*>', t)}
    except Exception as e:
        res[k] = {'err': repr(e)}
W = 'https://www.jersey.com/wp-json/wp/v2/'
for t in ['food-and-drink', 'accommodation', 'attractions', 'activities', 'points-of-interest', 'shopping-and-markets']:
    try:
        r = g(W + t + '?per_page=3')
        j = r.json()
        res['wp_' + t] = {'status': r.status_code, 'total': r.headers.get('X-WP-Total'), 'pages': r.headers.get('X-WP-TotalPages'),
                          'sample': [{'title': x.get('title', {}).get('rendered'), 'link': x.get('link'), 'keys': list(x.keys()),
                                      'acf': {kk: (str(vv)[:200]) for kk, vv in (x.get('acf') or {}).items()} if isinstance(x.get('acf'), dict) else str(x.get('acf'))[:200],
                                      'tax': {kk: x[kk] for kk in x if kk.endswith('-category') or kk.endswith('_category') or kk in ('categories', 'parish', 'area')}} for x in j[:2]]}
    except Exception as e:
        res['wp_' + t] = {'err': repr(e)}
json.dump(res, open(f'{out}/r.json', 'w'), indent=1)
