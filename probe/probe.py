import json, os, requests
out = 'probe/out/je-cam4'; os.makedirs(out, exist_ok=True)
res = {}
for i in range(1, 11):
    u = f'https://sojpublicdata.blob.core.windows.net/jerseymet/Webcam/Airport_{i:05d}.jpg'
    r = requests.get(u, timeout=30)
    res[i] = {'status': r.status_code, 'len': len(r.content), 'mod': r.headers.get('Last-Modified'), 'cors': r.headers.get('Access-Control-Allow-Origin')}
    if i in (1, 5, 10): open(f'{out}/a{i}.jpg', 'wb').write(r.content)
json.dump(res, open(out + '/r.json', 'w'), indent=1)
