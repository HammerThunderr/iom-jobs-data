import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-news'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB'}
U=['https://feeds.bbci.co.uk/news/world/europe/jersey/rss.xml','https://www.bbc.co.uk/news/world/europe/jersey',
   'https://jerseyeveningpost.com/feed/','https://jerseyeveningpost.com/news/feed/','https://jerseyeveningpost.com/',
   'https://www.bailiwickexpress.com/jsy/rss/','https://www.bailiwickexpress.com/feed/','https://www.bailiwickexpress.com/jsy/','https://www.bailiwickexpress.com/rss',
   'https://www.itv.com/news/channel','https://www.itv.com/news/channel/rss','https://www.channel103.com/news/jersey/','https://www.channel103.com/feed/',
   'https://www.islandfm.com/news/jersey/','https://www.gov.je/RSSFeeds/RSSNews.rss','https://www.gov.je/News/Pages/default.aspx','https://channeleye.media/feed/',
   'https://www.jersey.com/things-to-do/events/','https://www.jersey.com/things-to-do/events/listings/','https://www.jerseyheritage.org/visit/whats-on','https://www.jerseyheritage.org/whats-on',
   'https://www.jerseyoperahouse.co.uk/whats-on/','https://www.jerseyartscentre.org/whats-on','https://www.artscentre.je/whats-on/',
   'https://www.eventbrite.co.uk/d/united-kingdom--jersey/all-events/','https://www.thebestof.co.uk/local/jersey/events/','https://jerseyevents.je/',
   'https://www.jersey.com/sitemap.xml','https://www.jersey.com/robots.txt']
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=40)
        t=r.text
        info={'code':r.status_code,'len':len(t),'final':r.url,'title':(re.search(r'<title[^>]*>(.*?)</title>',t,re.S) or [None,''])[1][:150].strip(),
              'items':len(re.findall(r'<item[ >]',t)),'ld':len(re.findall(r'application/ld\+json',t)),'next':'__NEXT_DATA__' in t,
              'rss_links':sorted(set(re.findall(r'href="([^"]*(?:rss|feed)[^"]*)"',t)))[:8],
              'jsonld_types':sorted(set(re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"',t)))[:15],
              'event_links':sorted(set(re.findall(r'href="([^"]*/(?:events?|whats-on|listings)/[^"#?]{6,})"',t)))[:10],
              'api':sorted(set(re.findall(r'["\'](/[a-z0-9/_-]*api[a-z0-9/_-]*)["\']',t)))[:10]}
        if info['items']: info['first_items']=[re.sub(r'\s+',' ',x)[:160] for x in re.findall(r'<title>(.*?)</title>',t,re.S)[1:4]]
        return u,info
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
