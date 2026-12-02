import requests, re, os, json, concurrent.futures as cf
OUT='probe/out/jersey2'; os.makedirs(OUT, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36','Accept-Language':'en-GB,en;q=0.9'}
log=[]
def name(u): return re.sub(r'\W+','_',u.split('://',1)[-1])[:100]
def get(u):
    try:
        r=requests.get(u, headers=H, timeout=40, allow_redirects=True)
        log.append(f'{r.status_code} {len(r.content):>8} {u} -> {r.url}')
        open(f'{OUT}/{name(u)}.txt','w').write(r.text[:900000]); return r
    except Exception as e:
        log.append(f'ERR {u} {type(e).__name__} {str(e)[:100]}')
U=['https://www.gov.je/RSSFeeds/RSSJobs.rss',
   'https://www.gov.je/Working/JobCareerAdvice/Pages/JobsByCategory.aspx?JobTypeID=1',
   'https://careers.gov.je/search/?q=&locale=en_GB&startrow=30',
   'https://careers.gov.je/job/SCBU-Sister/1379210555/',
   'https://careers.gov.je/sitemap.xml',
   'https://www.rockproperty.co.uk/images/ROCP/rss.xml',
   'https://www.quemard.je/images/QUEM/rss.xml','https://www.prestige.je/images/PRES/rss.xml','https://www.keys.je/images/ADKP/rss.xml',
   'https://www.lyonsestates.co.uk/images/LYON/rss.xml','https://www.bridle.je/images/BEST/rss.xml','https://www.mulberry.co.je/images/MULB/rss.xml',
   'https://www.awproperties.je/',
   'https://www.quemard.je/properties.aspx?mode=0&showsearch=1&menuID=30',
   'https://www.quemard.je/property-for-sale-havre-des-pas-st-helier-pi-quem2006.htm',
   'https://www.watsonhomes.je/properties-for-sale','https://www.redproperties.je/properties-to-let',
   'https://indigo.je/property-search/','https://www.gaudin.je/property-for-sale','https://slomans.co.uk/buy',
   'https://broadlandsjersey.com/sales/property-for-sale','https://www.livingroomproperty.com/buy',
   'https://www.knightfrank.je/properties/residential/for-sale/jersey/all-types/all-beds','https://huntestates.com/properties/',
   'https://solo.je/rentals','https://www.finderskeepers.je/sales','https://ndestates.com/properties/for-sale',
   'https://www.fineandcountry.je/sales/property-for-sale/jersey','https://www.lerestates.com/buy','https://www.huelinhomes.com/sales',
   'https://propertystorejersey.com/','https://propertystorejersey.com/wp-json/wp/v2/types','https://maillardandco.com/residential/sales',
   'https://www.savills.je/property-search/','https://www.apm.je/buyers/','https://www.pinnacle.je/property-listings',
   'https://alexandercarmine.com/search/','https://fallesproperties.com/residential-lettings/','https://flatfee.je/property-search/',
   'https://www.selectpropertyjersey.com/index.php/property-search/','https://dandararentals.com/location/jersey/',
   'https://www.troysjersey.com/','https://www.best.je/','https://www.legallais.com/','https://reside.je/','https://spiffy.je/',
]
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(get,U))
open(f'{OUT}/log.txt','w').write('\n'.join(log))
