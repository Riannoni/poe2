from pathlib import Path
import shutil,json
import sys
work=Path(sys.argv[1])
dest=work/'aura18'
dest.mkdir(exist_ok=True)
rows=[]
for sub in ['plus','actual2','off']:
    folder=work/sub
    for r in json.load(open(folder/'results.json'))['rows']:
        if r['tag'] not in ['curse','lightAura','tradeAura','lowAura','strongAura']:continue
        shutil.copy(folder/(r['id']+'-'+r['tag']+'.xml'),dest)
        rows.append(r)
assert len(rows)==16
(dest/'cases.json').write_text(json.dumps(rows))