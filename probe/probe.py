import json, os, subprocess, time
out = 'probe/out/je-cam5'; os.makedirs(out, exist_ok=True)
time.sleep(240)
subprocess.run(['pip', 'install', '-q', 'playwright'], check=True)
subprocess.run(['python', '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, capture_output=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1100, 'height': 1700})
    pg.goto('https://jersey-now.pages.dev/webcams/')
    pg.wait_for_timeout(6000)
    info = pg.evaluate("() => ({h2: [...document.querySelectorAll('h2')].map(x => x.textContent), ap: document.getElementById('ap')?.naturalWidth, st: document.getElementById('still')?.naturalWidth})")
    json.dump(info, open(out + '/r.json', 'w'))
    pg.screenshot(path=out + '/shot.png', full_page=True)
    b.close()
