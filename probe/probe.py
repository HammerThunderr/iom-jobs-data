import json, os, re, requests
from urllib.parse import urljoin
out = 'probe/out/je-sections4'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36 JerseyNowBot/1.0", "Accept-Language": "en-GB"}
res = {}
def g(u): return requests.get(u, headers=H, timeout=40)
def links(r):
    body = re.sub(r'<(script|style|svg|noscript)[^>]*>.*?</\1>', ' ', r.text, flags=re.S)
    return [(urljoin(r.url, h.replace('&amp;', '&')), re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', a)).strip()) for h, a in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', body, re.S)]
for k, u in {'services': 'https://www.gov.je/Government/DigitalServices/Pages/Services.aspx',
             'accessing': 'https://www.gov.je/Government/DigitalServices/Pages/AccessingServicesOnline.aspx',
             'onegov': 'https://gov.je/Government/DigitalServices/Pages/OneGov.aspx'}.items():
    try:
        r = g(u); res[k] = {'status': r.status_code, 'links': [l for l in links(r) if l[1] and ('one.gov.je' in l[0] or 'Pages' in l[0] or 'service' in l[0].lower())][:300]}
    except Exception as e: res[k] = repr(e)
r = g('https://www.volunteer.je/our-partner-organisations/')
m = re.search(r'Our Partner Organisations</h1>(.*?)(<footer|$)', r.text, re.S)
res['vol_html'] = (m.group(1) if m else r.text)[:3000]
res['vol_names'] = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<li[^>]*>(.*?)</li>', r.text, re.S)][:400]
CHECK = ['https://www.bbc.co.uk/sounds/play/live/bbc_radio_jersey', 'https://www.channel103.com/radio/listen/', 'https://www.volunteer.je/',
         'https://joa.je/get-involved/volunteering/', 'https://www.jerseycharities.org/', 'https://www.gov.je/Environment/GetInvolved/Pages/ConservationVolunteering.aspx',
         'https://www.gov.je/Health/Hospitals/AboutHospitals/Pages/VolunteerHCJ.aspx', 'https://www.nationaltrust.je/', 'https://www.jerseyheritage.org/',
         'https://www.durrell.org/', 'https://www.jerseyhospicecare.com/', 'https://www.cab.org.je/', 'https://www.jerseylifeboat.org/', 'https://www.redcross.org.uk/',
         'https://gov.je/dvs', 'https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Cars/Pages/TheoryTests.aspx', 'https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Cars/Pages/PracticalTest.aspx',
         'https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Cars/Pages/RulesLearner.aspx', 'https://www.ports.je/jerseyharbours/cruise',
         'https://www.gov.je/Leisure/Events/WhatsOn/Pages/BankHolidayDates.aspx', 'https://www.gov.je/Education/Schools/SchoolLife/Pages/TermDates.aspx',
         'https://www.gov.je/weather/', 'https://www.jersey.com/christmas/', 'https://www.jersey.com/things-to-do/events/christmas/']
res['check'] = {}
for u in CHECK:
    try:
        x = g(u); res['check'][u] = [x.status_code, x.url, (re.search(r'<title[^>]*>(.*?)</title>', x.text, re.S) or [None, ''])[1].strip()[:90]]
    except Exception as e: res['check'][u] = repr(e)[:120]
json.dump(res, open(f'{out}/r.json', 'w'), indent=1)
