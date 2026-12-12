import json, os, re, requests
out = 'probe/out/je2'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "JerseyNowBot/1.0 (+https://jersey.hammerlabs.app; hammerpunch786@gmail.com)"}
urls = {
 'be_cat_feed': 'https://www.bailiwickexpress.com/category/news/feed/',
 'be_wp_cats': 'https://www.bailiwickexpress.com/wp-json/wp/v2/categories?per_page=100',
 'be_wp_posts': 'https://www.bailiwickexpress.com/wp-json/wp/v2/posts?per_page=30&_fields=id,date_gmt,link,title,excerpt,categories,featured_media',
 'jep_feed_nocache': 'https://jerseyeveningpost.com/news/feed/?nocache=1',
 'lb_api1': 'https://libertybus.je/api/news',
 'lb_html': 'https://libertybus.je/',
 'gov_xmas': 'https://www.gov.je/news/2026/pages/christmasopeninghours.aspx',
}
res = {}
for k, u in urls.items():
    try:
        r = requests.get(u, headers=BOT, timeout=30)
        res[k] = {'status': r.status_code, 'final': r.url, 'len': len(r.text), 'ct': r.headers.get('content-type'), 'age': r.headers.get('age'), 'cache': r.headers.get('cf-cache-status') or r.headers.get('x-cache')}
        open(f'{out}/{k}.txt', 'w').write(r.text)
    except Exception as e:
        res[k] = {'err': repr(e)[:150]}
r = requests.get('https://prodgojweatherstorage.blob.core.windows.net/data/JerseyWarningStatusXML.json', headers={**BOT, 'Origin': 'https://jersey.hammerlabs.app'}, timeout=30)
res['blob_cors'] = {'status': r.status_code, 'acao': r.headers.get('access-control-allow-origin'), 'len': len(r.text)}
r = requests.get('https://jerseyeveningpost.com/news/feed/', headers=BOT, timeout=30)
res['jep_plain_headers'] = dict(r.headers)
json.dump(res, open(out + '/r.json', 'w'), indent=1)
