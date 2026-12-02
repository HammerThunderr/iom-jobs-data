import os, re, requests, json
out = 'probe/out/je-sections6'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
r = requests.get('https://www.gov.je/forms/Pages/A-ZForms.aspx', headers=H, timeout=40)
t = r.text
res = {'status': r.status_code, 'final': r.url, 'len': len(t), 'markers': {m: t.find(m) for m in ['Body Content', 'BodyContent', 'In this section', 'A to Z', 'one.gov.je', 'services.gov.je']}}
i = t.find('one.gov.je')
res['around'] = re.sub(r'\s+', ' ', t[max(0, i - 3000): i + 3000])
res['anchors'] = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S)[:40]
res['scripts'] = re.findall(r'<script[^>]+src="([^"]+)"', t)[:30]
r2 = requests.get('https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Pages/DrivingInstructors.aspx', headers=H, timeout=40)
i = r2.text.find('Alpha Driving')
res['drive_html'] = r2.text[i - 200: i + 1500]
json.dump(res, open(out + '/r.json', 'w'), indent=1)
