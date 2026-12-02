import requests, re, os, json
out='probe/out/status'; os.makedirs(out, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
U=['https://www.gaudin.je/property/1-bed-apartment-for-sale-in-st-helier/1033/','https://www.gaudin.je/property/1-bed-apartment-for-sale-in-st-helier/1684/',
   'https://www.gaudin.je/property-for-sale','https://www.gaudin.je/property-for-sale?page=2','https://www.gaudin.je/property-for-rent?page=2',
   'https://www.pinnacle.je/property-listings/property-1001','https://www.pinnacle.je/property-listings/property-1190','https://www.pinnacle.je/property-listings',
   'https://huntestates.com/property/a-characterful-18th-century-home-in-rural-trinity/','https://huntestates.com/properties/page/2/','https://reside.je/properties/?status=for-sale&paged=1']
res={}
def clean(t):
    t=re.sub(r'<(script|style)[^>]*>.*?</\1>',' ',t,flags=re.S|re.I); t=re.sub(r'<[^>]+>',' ',t); return re.sub(r'\s+',' ',t)
for u in U:
    try:
        r=requests.get(u,headers=H,timeout=40); t=clean(r.text)
        hits=[t[max(0,m.start()-120):m.end()+120] for m in re.finditer(r'(?i)\b(sold|under offer|let agreed|let stc|sstc|reserved|poa|price on application|guide price|offers)\b',t)][:12]
        prices=re.findall(r'£\s?[\d,]{3,}',t)[:10]
        cls=sorted(set(re.findall(r'class="([^"]*(?:sold|status|offer|tag|badge|label)[^"]*)"',r.text,re.I)))[:20]
        res[u]={'code':r.status_code,'len':len(r.text),'hits':hits,'prices':prices,'classes':cls,'title':re.search(r'<title>(.*?)</title>',r.text,re.S).group(1)[:120] if '<title>' in r.text else ''}
    except Exception as e: res[u]=str(e)
json.dump(res,open(out+'/r.json','w'),indent=1)
