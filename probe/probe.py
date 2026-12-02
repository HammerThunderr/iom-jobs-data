import json, os, re, requests
out = 'probe/out/je-agents4'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Accept-Language": "en-GB"}
def clean(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style|svg)[^>]*>.*?</\1>', ' ', s, flags=re.S)))
res = {}
for u in ['https://www.fineandcountry.je/property-sale/1-bedroom-apartment-for-sale-in-great-investment-with-sitting-tenant/4160869',
          'https://www.fineandcountry.je/property-letting/4-bedroom-detached-house-to-rent-in-a-rustic-retreat-with-natural-swimming-pool/5711964',
          'https://www.lerestates.com/rent/la-route-de-la-pulente-st-brelade',
          'https://www.apm.je/lettings/', 'https://www.apm.je/sales/']:
    r = requests.get(u, headers=H, timeout=25); t = r.text
    d = {'status': r.status_code, 'len': len(t)}
    d['h'] = [clean(x)[:150] for x in re.findall(r'<h[1-3][^>]*>(.*?)</h[1-3]>', t, re.S)][:12]
    d['og'] = re.findall(r'<meta[^>]+property="og:[a-z]+"[^>]*>', t)[:6]
    d['ld'] = [b[:800] for b in re.findall(r'application/ld\+json[^>]*>(.*?)</script>', t, re.S)][:4]
    txt = clean(t)
    d['pounds'] = [txt[max(0, m.start()-80):m.end()+60] for m in re.finditer(r'£\s?[\d,]{3,}', txt)][:6]
    d['links'] = sorted(set(re.findall(r'href="(/[a-z]+/property/[^"]+)"', t)))[:10]
    d['addrish'] = [txt[max(0, m.start()-120):m.end()+20] for m in re.finditer(r'\bJE\d', txt)][:4]
    res[u] = d
json.dump(res, open(f'{out}/r.json', 'w'), indent=1)
