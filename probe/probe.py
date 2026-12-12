import json, os, re, requests
out = 'probe/out/je1'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
urls = {
 'be_feed': 'https://www.bailiwickexpress.com/feed/',
 'be_home': 'https://www.bailiwickexpress.com/',
 'be_jsy': 'https://www.bailiwickexpress.com/jsy/',
 'be_news_jsy': 'https://www.bailiwickexpress.com/news/jsy/',
 'jep_feed': 'https://jerseyeveningpost.com/news/feed/',
 'jep_feed2': 'https://jerseyeveningpost.com/feed/',
 'jep_home': 'https://jerseyeveningpost.com/news/',
 'met_warn': 'https://www.gov.je/weather/pages/weatherwarnings.aspx',
 'met_warn2': 'https://www.gov.je/Weather/Pages/Warnings.aspx',
 'met_home': 'https://www.gov.je/weather/',
 'met_xml': 'https://prodgojweatherstorage.blob.core.windows.net/data/JerseyForecast.xml',
 'met_warn_json': 'https://prodgojweatherstorage.blob.core.windows.net/data/jerseyWarnings.xml',
 'gov_xmas_bins': 'https://www.gov.je/Environment/Waste/Pages/ChristmasCollections.aspx',
 'libertybus': 'https://www.libertybus.je/',
 'libertybus_news': 'https://www.libertybus.je/news',
}
res = {}
for k, u in urls.items():
    try:
        r = requests.get(u, headers=BOT, timeout=30)
        res[k] = {'status': r.status_code, 'final': r.url, 'len': len(r.text), 'ct': r.headers.get('content-type')}
        open(f'{out}/{k}.html', 'w').write(r.text)
    except Exception as e:
        res[k] = {'err': repr(e)[:150]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
