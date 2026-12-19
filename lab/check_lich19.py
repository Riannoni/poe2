"""Cross-check the live guide, PoB CSVs, and sword supports against the archived inputs."""
import csv
import io
import json
import zipfile
from pathlib import Path

def verify(folder):
    results = Path(__file__).resolve().parent/'results/v1.9'
    def read_rows(raw):
        return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))

    with zipfile.ZipFile(results/'bench.zip') as archive:
        assert archive.testzip() is None
        for file in ('controls.csv', 'dash.csv', 'resources.csv', 'shock.csv', 'duel.csv'):
            assert archive.read('snapshot/'+file) == (results/file).read_bytes()
        rows = read_rows(archive.read('snapshot/ascendancies.csv'))
        assert len(rows) == len({(r['id'], r['asc'], r['nodes']) for r in rows}) == 2056
        assert all(r['valid'] == 'True' for r in rows)
        assert sum(r['eligible']=='True' for r in rows) == 999
        assert len([r for r in rows if r['tag']=='guide' and r['asc']=='Lich']) == 10
    with zipfile.ZipFile(results/'transfer/transfer.zip') as archive:
        assert archive.testzip() is None
        assert len([n for n in archive.namelist() if n.startswith('checked-') and n.endswith('.xml')]) == 10
        assert archive.read('transfer.csv') == (results/'transfer/transfer.csv').read_bytes()

    page = (folder/'guide/index.html').read_text()
    table, _ = json.JSONDecoder().raw_decode(page.split('const data=',1)[1])
    assert len(table) == 6 and all(len(r) == 3 for r in table.values())
    dash = read_rows((results/'dash.csv').read_bytes())
    assert len(dash) == 66
    for v in dash:
        if v['level'] not in table or v['name'] not in ('eff','fast1','fast2','fast2q'):
            continue
        i = {'eff':0,'fast1':1,'fast2':2,'fast2q':2}[v['name']]
        assert table[v['level']][i] == [float(v['cd']),int(v['cost'])]
    assert all(('id="'+name+'"') in page for name in ('rotation','dash','swords','daggers','lich'))
    plan = json.loads((folder/'witch/MM-07B.build').read_bytes())
    skill = next(x for x in plan['skills'] if x['id'].endswith('SkillGemRendingDash'))
    for level in range(1,101):
        def active(x):
            start,end=x.get('level_interval',[1,100])
            return start<=level<=end
        assert active(skill) == (level >= 14)
        for group in plan['skills']:
            if not active(group):
                continue
            ids=[s['id'].split('/')[-1] for s in group.get('support_skills',[]) if active(s)]
            assert len(ids)==len(set(ids))<=5
            if group==skill:
                bonus=[] if level < 32 else ['SupportGemIngenuity' if level < 46 else 'SupportGemIngenuityTwo']
                assert ids==['SupportGemInspiration']+bonus
    print('Lich guide checked: 2056 rows, 10 transfers, 66 dash probes, 100 levels.')
