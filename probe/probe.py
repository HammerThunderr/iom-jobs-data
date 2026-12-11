import json, os, re, requests, time
out = 'probe/out/cars4'; os.makedirs(out, exist_ok=True)
BOT = {"User-Agent": "ManxOneBot/1.0 (+mailto:hammerpunch786@gmail.com)", "Accept-Language": "en-GB,en;q=0.9"}
urls = {
 'frk_list': 'https://www.franklins.co.im/used/cars/port-erin/',
 'rcj_list': 'https://www.rightcarjersey.com/used/cars/st.-helier/',
 'cas_list': 'https://www.castlecarsjersey.com/results.php?stock=reset',
 'kwh_list': 'https://www.kingswood-honda.com/pre-owned/',
 'bvs_list': 'https://bvsvehicles.com/our-vehicles/',
 'ocf_list': 'https://www.oceanford.com/used-cars/search/',
 'ocf_home': 'https://www.oceanford.com/used-cars/',
 'rlc_list': 'https://robertlintoncars.co.uk/cars/listing',
 'acj_home': 'https://www.autocarejersey.com/',
 'acj_shop': 'https://www.autocarejersey.com/used-cars-for-sale-jersey/',
 'vm_detail': 'https://www.vanmossel.je/jacksons/stock/98080966-1-porsche-cayenne-gts-5dr-tiptronic-s-5-seat',
 'im1_detail': 'https://www.im1.co.im/our-cars/volkswagen-golf-cabriolet/',
 'rlc_detail': 'https://robertlintoncars.co.uk/cars/2023/up-1-0-move-up-automatic',
 'mik_bot': 'https://www.mikesmotors.im/used-cars',
 'apx_bot': 'https://apexmotorgroupltd.co.uk/',
 'bes_list': 'http://www.bespokegroup.im/cars-for-sale/',
 'jemec': 'https://jemec.je/our-vehicles',
 'mansell': 'https://www.themansellcollection.co.uk/express-stock',
 'carz': 'https://carz.je/collections/vehicles-1/products.json?limit=250',
 'gears': 'https://www.gears.je/',
 'trustford': 'https://www.trustfordjersey.co.uk/used-ford/',
}
res = {}
for k, u in urls.items():
    t = time.time()
    try:
        r = requests.get(u, headers=BOT, timeout=40)
        res[k] = {'status': r.status_code, 'final': r.url, 'len': len(r.text), 'secs': round(time.time() - t, 1)}
        open(f'{out}/{k}.html', 'w').write(r.text)
    except Exception as e:
        res[k] = {'err': repr(e)[:160], 'secs': round(time.time() - t, 1)}
json.dump(res, open(out + '/r.json', 'w'), indent=1)
