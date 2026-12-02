import json, os, re, requests
from urllib.parse import urljoin
out = 'probe/out/je-sections1'; os.makedirs(out, exist_ok=True)
H = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Accept-Language": "en-GB"}
def clean(s):
    s = re.sub(r'<(script|style|svg|noscript|nav|footer|header)[^>]*>.*?</\1>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<br\s*/?>|</(p|div|li|tr|h\d|td|th)>', '\n', s, flags=re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'[ \t\xa0]+', ' ', s); s = re.sub(r'\s*\n\s*', '\n', s)
    return s
res = {}
PAGES = {
 'terms': 'https://www.gov.je/Education/Schools/SchoolLife/Pages/TermDates.aspx',
 'bankhols': 'https://www.gov.je/Leisure/Events/WhatsOn/Pages/BankHolidayDates.aspx',
 'toilets_ds': 'https://opendata.gov.je/dataset/public-facilities-locations',
 'instructors': 'https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Pages/DrivingInstructors.aspx',
 'cruise': 'https://www.ports.je/jerseyharbours/cruise',
 'volunteer_gov': 'https://www.gov.je/LifeEvents/MovingToJersey/SettlingIn/Pages/CharityVolunteering.aspx',
 'volunteer_jc': 'https://www.jerseycharities.org/help-and-guidance/finding-volunteer-help',
 'radio_bbc': 'https://www.bbc.co.uk/sounds/play/live:bbc_radio_jersey',
 'channel103': 'https://www.channel103.com/',
 'wp_types': 'https://www.jersey.com/wp-json/wp/v2/types',
 'drivingtests': 'https://www.gov.je/Travel/Motoring/LearnerNewDrivers/Pages/DrivingTestsLearningToDrive.aspx',
}
for k, u in PAGES.items():
    try:
        r = requests.get(u, headers=H, timeout=30)
        t = r.text
        d = {'status': r.status_code, 'final': r.url, 'len': len(t)}
        if k == 'wp_types':
            try:
                j = r.json(); d['types'] = {n: v.get('rest_base') for n, v in j.items()}
            except Exception: d['text'] = t[:500]
        else:
            txt = clean(t)
            i = max(0, txt.find('\n', 0))
            d['text'] = txt[:9000]
            d['links'] = sorted({urljoin(r.url, h) for h in re.findall(r'href=["\']([^"\'#]+)', t) if re.search(r'\.(csv|json|pdf|xlsx|geojson|m3u8?|pls|mp3|aac)|stream|listen|resource|download|api', h, re.I)})[:60]
            d['streams'] = re.findall(r'https?://[^"\'\s<>]+(?:\.m3u8|\.mp3|\.aac|/stream[^"\'\s<>]*|\.pls)', t)[:20]
        res[k] = d
    except Exception as e:
        res[k] = {'err': repr(e)}
json.dump(res, open(f'{out}/r.json', 'w'), indent=1)
