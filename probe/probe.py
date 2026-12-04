import json, os, subprocess
out = 'probe/out/im-cam4'; os.makedirs(out, exist_ok=True)
subprocess.run(['pip', 'install', '-q', 'playwright'], check=True)
subprocess.run(['python', '-m', 'playwright', 'install', '--with-deps', 'chrome'], check=True, capture_output=True)
from playwright.sync_api import sync_playwright
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--autoplay-policy=no-user-gesture-required'])
    for name, url in [('own', 'https://www.islandescapes.im/webcams/port-erin-webcam'), ('ours', 'https://manxone-web.pages.dev/webcams/')]:
        pg = b.new_page(viewport={'width': 1200, 'height': 900})
        log = []
        pg.on('response', lambda r, log=log: ('ozolio' in r.url) and log.append(f"{r.status} {r.url[:160]}"))
        pg.on('console', lambda m, log=log: log.append('console: ' + m.text[:200]))
        pg.goto(url)
        pg.wait_for_timeout(5000)
        if name == 'ours':
            btn = pg.locator('button[aria-label="Play Port Erin Bay (Live)"]')
            btn.scroll_into_view_if_needed(); btn.click()
        pg.wait_for_timeout(30000)
        vids = []
        for f in pg.frames:
            try:
                vids.append([f.url[:120], f.evaluate("() => [...document.querySelectorAll('video')].map(v => ({t: v.currentTime, ready: v.readyState, w: v.videoWidth, src: (v.currentSrc||'').slice(0,100)}))")])
            except Exception as e:
                vids.append([f.url[:120], repr(e)[:100]])
        res[name] = {'log': log[:80], 'videos': vids}
        pg.screenshot(path=f'{out}/{name}.png')
    b.close()
json.dump(res, open(out + '/r.json', 'w'), indent=1)
