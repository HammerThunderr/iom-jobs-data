import requests, json, os
out='probe/out/img'; os.makedirs(out, exist_ok=True)
res={}
for u in ["https://cdn.jersey.com/image/upload/c_fill,w_800,h_450,q_auto,f_auto/v1786346987/Listings/Arthouse%20Jersey/138102142730_art-in-the-arches-project-visit-two.jpg","https://cdn.jersey.com/image/upload/v1786346987/Listings/Arthouse%20Jersey/138102142730_art-in-the-arches-project-visit-two.jpg"]:
    try:
        r=requests.get(u,timeout=40,headers={'User-Agent':'Mozilla/5.0'}); res[u]=[r.status_code,r.headers.get('content-type'),len(r.content)]
    except Exception as e: res[u]=str(e)
json.dump(res,open(out+'/r.json','w'),indent=1)
