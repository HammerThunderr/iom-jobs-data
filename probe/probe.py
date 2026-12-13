import json, os, re, requests
out = 'probe/out/je8'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)", "Origin": "https://jersey.hammerlabs.app"}
res = {}
r = requests.get('https://sojpublicdata.blob.core.windows.net/sojpublicdata/carpark-data.json', headers=BOT, timeout=30)
res['carpark'] = {'status': r.status_code, 'acao': r.headers.get('access-control-allow-origin'), 'lm': r.headers.get('last-modified'), 'body': r.text[:1500]}
feeds = {
 'police': 'https://www.jersey.police.uk/news/', 'police_rss': 'https://www.jersey.police.uk/rss', 'police_feed': 'https://www.jersey.police.uk/news/feed/',
 'jwater': 'https://www.jerseywater.je/feed/', 'jwater_news': 'https://www.jerseywater.je/news/',
 'jec': 'https://www.jec.co.uk/news/', 'jec_feed': 'https://www.jec.co.uk/news/rss',
 'assembly': 'https://statesassembly.je/news', 'assembly_rss': 'https://statesassembly.je/news/rss',
 'sthelier': 'https://sthelier.je/feed/', 'stsaviour': 'https://stsaviour.je/feed/', 'stclement': 'https://stclement.je/feed/',
 'stbrelade': 'https://stbrelade.je/feed/', 'grouville': 'https://grouville.je/feed/', 'stjohn': 'https://stjohn.je/feed/',
 'stlawrence': 'https://stlawrence.je/feed/', 'stmartin': 'https://stmartin.je/feed/', 'stmary': 'https://stmary.je/feed/',
 'stouen': 'https://stouen.je/feed/', 'stpeter': 'https://stpeter.je/feed/', 'trinity': 'https://trinity.je/feed/',
 'portsnews': 'https://www.ports.je/news', 'fire': 'https://www.gov.je/Government/Departments/JusticeHomeAffairs/FireRescue/pages/index.aspx',
}
for k, u in feeds.items():
    try:
        r = requests.get(u, headers=BOT, timeout=25)
        t = r.text
        items = re.findall(r'<item[ >]', t)
        res[k] = {'status': r.status_code, 'final': r.url, 'ct': (r.headers.get('content-type') or '')[:40], 'items': len(items),
                  'last': (re.findall(r'<pubDate>([^<]+)</pubDate>', t) or [''])[0],
                  'rss_links': sorted(set(re.findall(r'href="([^"]*(?:rss|feed)[^"]*)"', t)))[:5]}
    except Exception as e:
        res[k] = {'err': repr(e)[:120]}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
