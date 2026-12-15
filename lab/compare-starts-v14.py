from pathlib import Path
import json
d=json.loads((Path(__file__).resolve().parents[1]/'web/data.json').read_text())
b={x['id']:x for x in d['builds']}
for sword,dagger in [('MM-07B','MM-01B'),('MM-03B','MM-02A')]:
    def stages(k):
        v=b[k]
        return {int(p['level']):p for p in v['campaignProfiles']+[next(i for i in v['variants'] if i['id']=='entry90')]}
    a,z=stages(sword),stages(dagger)
    assert a.keys()==z.keys()
    for level in sorted(a):
        l,r=({n['id']:(n['name'],n['stats']) for n in p[level]['tree']['nodes']} for p in (a,z))
        removed=sorted(l.keys()-r.keys())
        added=sorted(r.keys()-l.keys())
        changed=sorted(i for i in l.keys()&r.keys() if l[i]!=r[i])
        assert len(removed)==len(added)
        print(sword,dagger,level,len(removed),len(added),len(changed))
        if level<=15:
            print('  -',removed,'+',added,'~',changed)
