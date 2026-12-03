import json, os, re, requests
out = 'probe/out/je-cam'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36", "Referer": "https://jersey-now.pages.dev/webcams/"}
res = {}
for u in ['https://portal.hdontap.com/s/embed?stream=watersplash_visitjersey-CUST&ratio=16:9',
          'https://g2.ipcamlive.com/player/player.php?alias=5cd3eb0ba2d30',
          'https://g2.ipcamlive.com/player/snapshot.php?alias=5cd3eb0ba2d30',
          'https://ipcamlive.com/player/getcamerastreamstate.php?alias=5cd3eb0ba2d30']:
    try:
        r = requests.get(u, headers=H, timeout=30)
        t = r.text if 'text' in r.headers.get('content-type', '') or 'json' in r.headers.get('content-type', '') else ''
        res[u] = {'status': r.status_code, 'ctype': r.headers.get('content-type'), 'len': len(r.content),
                  'xfo': r.headers.get('x-frame-options'), 'csp': r.headers.get('content-security-policy'),
                  'hints': re.findall(r'.{0,80}(?:domain|referr|not allowed|offline|restricted|whitelist|unauthori|error).{0,80}', t, re.I)[:12],
                  'head': re.sub(r'\s+', ' ', t[:1500])}
    except Exception as e:
        res[u] = repr(e)
json.dump(res, open(out + '/r.json', 'w'), indent=1)
