import os, sys, json
sys.path.insert(0, 'probe/jersey/scripts'); sys.path.insert(0, 'probe/jersey/scripts/property')
out = 'probe/out/generic'; os.makedirs(out, exist_ok=True)
os.environ['AGENT_LIMIT'] = '4'; os.environ['SAVE_PAGES'] = out + '/pages'
import io, contextlib
import generic
res = {}
logbuf = io.StringIO()
for a in generic.AGENTS:
    with contextlib.redirect_stdout(logbuf):
        print('==', a['name'])
        try:
            res[a['name']] = generic.scrape(a)
        except Exception as e:
            print('  ERROR', e); res[a['name']] = str(e)
json.dump(res, open(out + '/results.json', 'w'), indent=1)
open(out + '/log.txt', 'w').write(logbuf.getvalue())
# rerun
