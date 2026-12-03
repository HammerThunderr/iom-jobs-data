import json, os, subprocess
out = 'probe/out/je-cam2'; os.makedirs(out, exist_ok=True)
subprocess.run(['pip', 'install', '-q', 'playwright'], check=True)
subprocess.run(['python', '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, capture_output=True)
from playwright.sync_api import sync_playwright
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page()
    logs = []
    pg.on('console', lambda m: logs.append(m.text[:200]))
    pg.goto('https://jersey-now.pages.dev/webcams/')
    pg.wait_for_timeout(4000)
    pg.click('#play')
    pg.wait_for_timeout(15000)
    fr = [f for f in pg.frames if 'ipcamlive' in f.url]
    if fr:
        res['video'] = fr[0].evaluate("() => [...document.querySelectorAll('video')].map(v => ({t: v.currentTime, ready: v.readyState, paused: v.paused, w: v.videoWidth, src: (v.currentSrc||'').slice(0,80)}))")
    res['frames'] = [f.url[:120] for f in pg.frames]
    res['logs'] = logs[:30]
    pg.screenshot(path=out + '/shot.png')
    b.close()
json.dump(res, open(out + '/r.json', 'w'), indent=1)
