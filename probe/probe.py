import json, os, requests
out = 'probe/out/je4'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
res = {}
for k, u in {
    'pharm_xmas': 'https://www.gov.je/Health/DoctorDentist/PharmacistsChemists/pages/christmasopeninghours.aspx',
}.items():
    try:
        r = requests.get(u, headers=BOT, timeout=30)
        res[k] = {'status': r.status_code, 'final': r.url, 'len': len(r.text)}
        open(f'{out}/{k}.html', 'w').write(r.text)
    except Exception as e:
        res[k] = {'err': repr(e)[:150]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
