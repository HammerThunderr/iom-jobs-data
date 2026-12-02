import requests, re, os, json, concurrent.futures as cf
from urllib.parse import urljoin, urlparse
OUT='probe/out/jersey'; os.makedirs(OUT, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36','Accept-Language':'en-GB,en;q=0.9'}
log=[]
def name(u): return re.sub(r'\W+','_',u.split('://',1)[-1])[:90]
def get(u, save=True, limit=600000):
    try:
        r=requests.get(u, headers=H, timeout=30, allow_redirects=True)
        log.append(f'{r.status_code} {len(r.content):>8} {u} -> {r.url}')
        if save: open(f'{OUT}/{name(u)}.html','w').write(r.text[:limit])
        return r
    except Exception as e:
        log.append(f'ERR {u} {type(e).__name__} {str(e)[:120]}'); return None
URLS = [
 # jobs
 'https://m.gov.je/jobs/latest','https://www.gov.je/jobs','https://www.gov.je/Working/JobCareerAdvice/Pages/Jobs.aspx',
 'https://careers.gov.je/search/?q=&locale=en_GB','https://careers.gov.je/services/rss/job/?locale=en_GB&keywords=()',
 'https://findajob.dwp.gov.uk/search?loc=86570&pp=50',
 # property agents
 'https://www.broadlandsjersey.com/','https://broadlandsjersey.com/','https://www.troysjersey.com/','https://www.livingroomproperty.com/',
 'https://www.gaudin.je/','https://www.best.je/','https://www.quemard.je/','https://www.savills.je/','https://www.knightfrank.je/',
 'https://huntestates.com/','https://indigo.je/','https://solo.je/','https://www.prestige.je/','https://www.keys.je/default.aspx',
 'https://www.lyonsestates.co.uk/default.aspx','https://www.finderskeepers.je/','https://www.watsonhomes.je/','https://reside.je/',
 'https://www.redproperties.je/','https://www.columbiaestates.je/','https://www.bridle.je/','https://www.rockproperty.co.uk/',
 'https://propertystorejersey.com/','https://alexandercarmine.com/','https://www.fineandcountry.je/','https://www.lerestates.com/',
 'https://www.bullandcompany.com/','https://www.huelinhomes.com/','https://fallesproperties.com/','https://ndestates.com/',
 'https://spiffy.je/','https://slomans.co.uk/','https://www.selectpropertyjersey.com/','https://www.mulberry.co.je/','https://www.pinnacle.je/',
 'https://flatfee.je/','https://www.awproperties.je/','https://www.apm.je/','https://maillardandco.com/','https://dandararentals.com/location/jersey/',
 'https://www.legallais.com/','https://www.wilsonsjersey.com/','https://www.jerseyproperty.com/','https://www.propertyjersey.com/',
 'https://www.onthemarket.com/for-sale/property/jersey/','https://www.rightmove.co.uk/property-for-sale/Jersey.html',
]
with cf.ThreadPoolExecutor(8) as ex: rs=list(ex.map(get, URLS))
# fingerprint CMS / listing links
fp=[]
for u,r in zip(URLS,rs):
    if r is None or r.status_code>=400: continue
    t=r.text
    cms=[k for k in ['jupix','reapit','alto','vebra','expertagent','propertyhive','street.co.uk','wordpress','wp-content','squarespace','wix','dezrez','agentsinsight','rezi','loop','acquaint','gnomen','homeflow','starberry','propertystudios','fixflo','mri','webflow','shopify','next','nuxt','react'] if k in t.lower()]
    links=sorted(set(l for l in re.findall(r'href="([^"#]+)"',t) if re.search(r'(?i)(for-?sale|to-?rent|lettings|sales|propert|search|rent|buy)',l)))[:40]
    fp.append({'url':u,'final':r.url,'cms':cms,'links':links})
json.dump(fp, open(f'{OUT}/fingerprint.json','w'), indent=1)
open(f'{OUT}/log.txt','w').write('\n'.join(log))
