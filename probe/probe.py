import os, subprocess, sys
out = 'probe/out/jersey-docs'; os.makedirs(out, exist_ok=True)
env = dict(os.environ, DOCS_DIR=os.path.abspath(out), FORCE='1')
log = []
for s in ['jobs/jobs.py', 'jobs/gov_jobs.py', 'property/run.py']:
    r = subprocess.run([sys.executable, f'probe/jersey/scripts/{s}'], env=env, capture_output=True, text=True, timeout=1800)
    log.append(f'==== {s} rc={r.returncode}\n{r.stdout[-6000:]}\n{r.stderr[-3000:]}')
open(f'{out}/log.txt', 'w').write('\n'.join(log))
