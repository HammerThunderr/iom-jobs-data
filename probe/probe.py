import os, subprocess, sys
out = 'probe/out/je-docs3'; os.makedirs(out, exist_ok=True)
env = dict(os.environ, DOCS_DIR=os.path.abspath(out), FORCE='1')
log = []
for s in ['daily/weather.py', 'daily/pharmacies.py', 'roads/roadworks.py']:
    r = subprocess.run([sys.executable, f'probe/jersey/scripts/{s}'], env=env, capture_output=True, text=True, timeout=600)
    log.append(f'==== {s} rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}')
open(f'{out}/log.txt', 'w').write('\n'.join(log))
