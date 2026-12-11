import json, os, subprocess, sys
out = 'probe/out/cars3'; os.makedirs(out, exist_ok=True)
os.makedirs('docs', exist_ok=True)
res = {}
for isl in ('im', 'je'):
    if os.path.exists('docs/cars.json'): os.remove('docs/cars.json')
    p = subprocess.run([sys.executable, 'probe/cars/run.py', isl], capture_output=True, text=True, timeout=3000, env={**os.environ, 'DOCS_DIR': 'docs'})
    open(f'{out}/{isl}.log', 'w').write(p.stdout + p.stderr)
    try:
        d = json.load(open('docs/cars.json'))
        json.dump(d, open(f'{out}/{isl}.json', 'w'), indent=0, ensure_ascii=False)
    except Exception as e:
        open(f'{out}/{isl}.err', 'w').write(repr(e))
