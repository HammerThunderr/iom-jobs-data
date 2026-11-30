import requests, re, os, json
from urllib.parse import urljoin
OUT='probe/out/bus'; os.makedirs(OUT, exist_ok=True)
H={'User-Agent':'Mozilla/5.0 (ManxOne probe; +https://manxone.hammerlabs.app)'}
def save(n, t): open(f'{OUT}/{n}','w').write(t)
log=[]
def get(u, **k):
    try:
        r=requests.get(u, headers=H, timeout=30, **k); log.append(f'{r.status_code} {len(r.content)} {u}'); return r
    except Exception as e:
        log.append(f'ERR {u} {e}'); return None
r=get('https://findmybus.im/')
if r is not None:
    save('fmb_home.html', r.text)
    js=set(re.findall(r'(?:src|href)="([^"]+\.js[^"]*)"', r.text))
    allj=''
    for s in list(js)[:15]:
        jr=get(urljoin('https://findmybus.im/', s))
        if jr is not None: allj+=f'\n/*==== {s} ====*/\n'+jr.text
    save('fmb_js.txt', allj[:3_000_000])
    hits=set()
    for m in re.finditer(r'["\'`](/?(?:api|hub|hubs|signalr)[^"\'`\s]{0,120})["\'`]', allj): hits.add(m.group(1))
    for m in re.finditer(r'https?://[^"\'`\s)]{5,150}', allj): hits.add(m.group(0))
    save('fmb_endpoints.txt','\n'.join(sorted(hits)))
    kw=[]
    for w in ['eta','Eta','ETA','prediction','Prediction','departure','Departure','arrival','Arrival','stop','Stop','due','Due','invoke(','.on(']:
        for m in list(re.finditer(re.escape(w), allj))[:15]:
            kw.append(f'[{w}] '+allj[max(0,m.start()-150):m.end()+150].replace('\n',' '))
    save('fmb_kw.txt','\n'.join(kw))
w=get('https://manxone-live.hammerpunch786.workers.dev/')
if w is not None: save('worker.txt', w.text[:20000])
for u in ['https://www.oneisland.im/','https://bustimes.org/regions/IM','https://bustimes.org/operators/bus-vannin','https://www.bus.im/']:
    x=get(u)
    if x is not None: save(re.sub(r'\W+','_',u)[:60]+'.html', x.text[:400000])
save('log.txt','\n'.join(log))
