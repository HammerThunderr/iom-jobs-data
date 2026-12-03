import json, os, re, requests
out = 'probe/out/je-cam3'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app)"}
res = {}
for u in ['https://sojpublicdata.blob.core.windows.net/jerseymet?restype=container&comp=list&prefix=Webcam',
          'https://sojpublicdata.blob.core.windows.net/jerseymet?restype=container&comp=list',
          'https://prodgojweatherstorage.blob.core.windows.net/data?restype=container&comp=list']:
    try:
        r = requests.get(u, headers=H, timeout=30)
        names = re.findall(r'<Name>([^<]+)</Name>', r.text)
        mods = re.findall(r'<Last-Modified>([^<]+)</Last-Modified>', r.text)
        res[u] = {'status': r.status_code, 'n': len(names), 'items': list(zip(names, mods))[:400], 'head': r.text[:300] if not names else ''}
    except Exception as e:
        res[u] = repr(e)
for u in ['https://www.gov.je/weather/', 'https://www.gov.je/weather/services', 'https://www.ports.je/', 'https://www.ports.je/jerseyharbours/']:
    try:
        r = requests.get(u, headers=H, timeout=30)
        res[u] = {'status': r.status_code, 'cams': sorted(set(re.findall(r'(?:href|src)=["\']([^"\']*(?:webcam|Webcam|cam\.|camera|ipcamlive|hdontap|\.jpg)[^"\']*)', r.text)))[:60]}
    except Exception as e:
        res[u] = repr(e)
json.dump(res, open(out + '/r.json', 'w'), indent=1)
