import requests, re, os, json, concurrent.futures as cf
out='probe/out/je-ev'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Language':'en-GB'}
U=['https://www.jersey.com/sitemap_index.xml','https://www.jersey.com/wp-json/','https://www.jersey.com/wp-json/wp/v2/types',
   'https://www.jersey.com/things-to-do/events/listings/a-white-christmas-concert-with-harmonious-friends/',
   'https://www.jersey.com/things-to-do/events/listings/13th-parish-festival-of-film-music/',
   'https://www.jerseyoperahouse.co.uk/events/?feed=rss2','https://www.jerseyoperahouse.co.uk/wp-json/wp/v2/types','https://www.jerseyoperahouse.co.uk/events/',
   'https://artscentre.je/whats-on/feed/','https://artscentre.je/wp-json/wp/v2/types','https://artscentre.je/whats-on/cinderella-2/',
   'https://www.jerseyheritage.org/visit/whats-on/family-days/','https://www.jerseyheritage.org/wp-json/wp/v2/types',
   'https://www.channel103.com/news/jersey/feed.xml','https://www.islandfm.com/news/jersey/feed.xml','https://www.bailiwickexpress.com/feed/']
def strip(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>',' ',t); return re.sub(r'\s+',' ',t)
def get(u):
    try:
        r=requests.get(u,headers=H,timeout=40); t=r.text
        d={'code':r.status_code,'len':len(t),'ctype':r.headers.get('content-type','')}
        if 'json' in d['ctype']:
            try:
                j=r.json()
                d['json_keys']=list(j.keys())[:40] if isinstance(j,dict) else f'list{len(j)}'
                if 'types' in u: d['types']={k:(v.get('rest_base'),v.get('name')) for k,v in j.items()}
                if u.endswith('wp-json/'): d['namespaces']=j.get('namespaces')
            except Exception as e: d['jerr']=str(e)
        elif '<rss' in t[:500] or '<?xml' in t[:100]:
            d['locs']=re.findall(r'<loc>(.*?)</loc>',t)[:40]
            items=re.findall(r'<item>(.*?)</item>',t,re.S)
            d['n_items']=len(items)
            d['items']=[ {k:re.sub(r'\s+',' ',(re.search(rf'<{k}[^>]*>(.*?)</{k}>',it,re.S) or [None,''])[1])[:200] for k in ['title','link','pubDate','category','description']} for it in items[:3]]
            d['cats']=sorted(set(re.sub(r'<!\[CDATA\[|\]\]>','',c) for c in re.findall(r'<category>(.*?)</category>',t)))[:30]
        else:
            lds=[]
            for b in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',t,re.S):
                lds.append(b.strip()[:1500])
            d['ld']=lds[:2]
            txt=strip(t)
            d['dates']=re.findall(r'(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,?\s+\d{1,2}(?:st|nd|rd|th)?\s+[A-Z][a-z]+\s*\d{0,4}|\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}',txt)[:10]
            i=txt.find('£'); d['snip']=txt[:200]+' ... '+(txt[i-300:i+200] if i>0 else '')
            d['links']=sorted(set(re.findall(r'href="(https?://[^"]*(?:events?|whats-on|listings)/[^"#?]{4,})"',t)))[:15]
        return u,d
    except Exception as e: return u,str(e)
with cf.ThreadPoolExecutor(8) as ex: res=dict(ex.map(get,U))
json.dump(res,open(out+'/r.json','w'),indent=1)
