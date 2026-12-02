import requests, os, json, collections
out='probe/out/je-harb'; os.makedirs(out, exist_ok=True)
j=requests.get('https://cdn.ports.je/data/GetHarbourLive.json',timeout=30).json()
c=collections.Counter((h['Vessel'].strip(),h['VisitReason'],h['FromPort'],h['ToPort']) for h in j['HarbourData'])
json.dump({'rows':[list(k)+[v] for k,v in c.items()],'statuses':collections.Counter(h['Status'] for h in j['HarbourData']),'ms':collections.Counter(h['MovementStatus'] for h in j['HarbourData'])},open(out+'/r.json','w'),indent=1)
