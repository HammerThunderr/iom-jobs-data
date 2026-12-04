import json, os, subprocess, time
out = 'probe/out/im-cam3'; os.makedirs(out, exist_ok=True)
time.sleep(5)
subprocess.run(['pip', 'install', '-q', 'playwright'], check=True)
subprocess.run(['python', '-m', 'playwright', 'install', '--with-deps', 'chrome'], check=True, capture_output=True)
from playwright.sync_api import sync_playwright
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(viewport={'width': 1200, 'height': 900})
    pg.goto('https://manxone-web.pages.dev/webcams/')
    pg.wait_for_timeout(4000)
    btn = pg.locator('button[aria-label="Play Port Erin Bay (Live)"]')
    res['found'] = btn.count()
    if btn.count():
        btn.scroll_into_view_if_needed(); btn.click()
        pg.wait_for_timeout(30000)
        fig = btn if False else pg.locator('figure', has_text='Port Erin Bay (Live)')
        fig.screenshot(path=out + '/cam.png')
        fr = [f for f in pg.frames if 'manxone' not in f.url]
        res['frames'] = [f.url[:150] for f in fr]
        for f in fr:
            try:
                res.setdefault('videos', []).append(f.evaluate("() => [...document.querySelectorAll('video')].map(v => ({t: v.currentTime, ready: v.readyState, w: v.videoWidth}))"))
                res.setdefault('text', []).append(f.evaluate("() => document.body.innerText.slice(0, 300)"))
            except Exception as e:
                res.setdefault('err', []).append(repr(e)[:200])
    b.close()
json.dump(res, open(out + '/r.json', 'w'), indent=1)
