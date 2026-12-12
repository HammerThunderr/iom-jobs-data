import json, os, requests, time
out = 'probe/out/cars6'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "ManxOneBot/1.0 (+https://manxone.hammerlabs.app; hammerpunch786@gmail.com)", "Accept-Language": "en-GB,en;q=0.9"}
urls = {
 'bes': 'http://www.bespokegroup.im/car-for-sale-peel-isle-of-man/toyota-aygo-1-0-vvt-i-x-trend-tss-5-door',
 'kwh': 'https://www.kingswood-honda.com/preowned-cars/2023-honda-hrv-1-5-i-mmd-hybird-advance-cvt/',
 'tfj': 'https://www.trustfordjersey.co.uk/used-car-details/used-ford-fiesta-10-ecoboost-hbd-mhev-125-tita-hatchback-frozen-white-premium-colour-manual-petrol/id-252502029/',
 'acj': 'https://www.autocarejersey.com/vehicle/2021-porsche-macan-2-0-tfsi-4wdonly-9800-milesfull-porsche-historyour-price-44950/',
}
res = {}
for k, u in urls.items():
    try:
        r = requests.get(u, headers=BOT, timeout=40); open(f'{out}/{k}.html', 'w').write(r.text); res[k] = r.status_code
    except Exception as e:
        res[k] = repr(e)[:150]
for k, u in [('frk', 'https://www.franklins.co.im/used/cars/port-erin/'), ('rcj', 'https://www.rightcarjersey.com/used/cars/st.-helier/'), ('cas', 'https://www.castlecarsjersey.com/results.php?stock=reset')]:
    for i in range(3):
        t = time.time()
        try:
            r = requests.get(u, headers=BOT, timeout=(10, 30)); res[f'{k}{i}'] = [r.status_code, round(time.time() - t, 1)]
        except Exception as e:
            res[f'{k}{i}'] = [repr(e)[:90], round(time.time() - t, 1)]
        time.sleep(5)
    try:
        r = requests.get(u, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}, timeout=(10, 30)); res[f'{k}_browserUA'] = r.status_code
    except Exception as e:
        res[f'{k}_browserUA'] = repr(e)[:90]
json.dump(res, open(out + '/r.json', 'w'), indent=1)
