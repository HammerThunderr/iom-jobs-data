import os, subprocess, json
out = 'probe/out/je-sections8'; os.makedirs(out, exist_ok=True)
env = dict(os.environ, DOCS_DIR=os.path.abspath(out), FORCE='1')
log = {}
for s in ['visit/listings.py', 'info/driving.py', 'info/forms.py']:
    p = subprocess.run(['python', 'probe/jersey/scripts/' + s], env=env, capture_output=True, text=True, timeout=1500)
    log[s] = (p.stdout[-2000:], p.stderr[-3000:])
json.dump(log, open(out + '/log.json', 'w'), indent=1)
