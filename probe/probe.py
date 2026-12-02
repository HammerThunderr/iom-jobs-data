import os, subprocess, sys
out = 'probe/out/je-docs2'; os.makedirs(out, exist_ok=True)
env = dict(os.environ, DOCS_DIR=os.path.abspath(out), FORCE='1')
log = []
for s in ['events/visit_jersey.py', 'news/news.py']:
    r = subprocess.run([sys.executable, f'probe/jersey/scripts/{s}'], env=env, capture_output=True, text=True, timeout=900)
    log.append(f'==== {s} rc={r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
open(f'{out}/log.txt', 'w').write('\n'.join(log))
