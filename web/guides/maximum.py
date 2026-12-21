"""Attach selected profiles and a deterministic download of the Lich comparison."""
import csv
import json
from pathlib import Path
import shutil
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / 'lab/results/v2.5'
# 90, 100 balanced, 100 offensive, opener for the offensive variant
PICKS = {
    '01': ('01J-90-mh-normal-r0', '01J-100-mh-normal-r0-storm', '01J-100-mh-charge-storm'),
    '06R': ('06RJ-90-mh-normal-r0', '06RJ-100-mh-normal-r0',
            '06RJ-100-mh-wither-event', '06RJ-100-mh-warm-event'),
    '06': ('06J-90-mh-normal-r0', '06J-100-mh-normal-r0',
           '06J-100-ma-boss-eff-event', '06J-100-ma-eboss-eff-event'),
    '07': ('07-90-ma-normal-r0', '07-100-ma-normal-r0',
           '07-100-ma-wither-event', '07-100-ma-warm-event'),
}
AB = ('06J-AB-100-mh-normal-r0', '06J-AB-100-mh-normal-r50', '06J-AB-100-mh-both-r50',
      '06J-100-mh-normal-r50-pale', '06J-AB-100-mh-sin-r50')
COLUMNS = dict(a='A DPS', lb='LB DPS', x='X за руку', es='Щит', life='Жизнь', mana='Мана',
               regenA='мана/с A', regenLB='мана/с LB', spirit='Дух свободно',
               costA='A маны', costLB='LB маны', str='Сила', dex='Ловкость', intelligence='Интеллект')


def read_csv(name):
    with (REPORT/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def maximum(site, heroes):
    out = site/'v2/maximum'
    out.mkdir()
    summary = {row['Профиль']:row for row in read_csv('summary.csv')}
    trees = {}
    for step in read_csv('trees.csv'):
        path = trees.setdefault(step['Вариант'], [])
        assert int(step['Шаг']) == len(path)+1
        path.append([step['Узел'], int(step['ID'])])
    assert len(summary) == len(list((REPORT/'PoB').glob('*.xml'))) == 150
    for name,row in summary.items():
        spec = ET.parse(REPORT/'PoB'/(name+'.xml')).find('Tree/Spec')
        chosen = set(map(int,spec.get('nodes').split(',')))
        route = trees[row['Порядок дерева']]
        assert len(chosen) == len(route)+10
        assert len(set(i for _,i in route) & chosen) == len(route)
        assert [i for _,i in route[:110]] == [n[-1] for n in heroes['01' if name.startswith('01') else '06']['maps']['nodes'][:110]]
    data = {'plans':{},'paths':{}, 'rings':[]}
    def profile(name):
        row = summary[name]
        shutil.copyfile(REPORT/'PoB'/(name+'.xml'),out/(name+'.xml'))
        path = row['Порядок дерева']
        data['paths'][path] = trees[path][110:]
        return dict(file=name,path=path,**{k:int(row[v] or 0) for k,v in COLUMNS.items()})
    for key,names in PICKS.items():
        data['plans'][key] = [profile(s) for s in names]
    data['rings'] = [profile(s) for s in AB]
    for filename in ('trees.csv','summary.csv'):
        shutil.copyfile(REPORT/filename, out/filename)
    with zipfile.ZipFile(out/'poe2-lich-max-2.5.zip','w') as archive:
        for path in sorted(REPORT.rglob('*')):
            if path.is_file():
                assert path.suffix in {'.csv','.md','.xml','.zip'} and not path.is_symlink()
                member = zipfile.ZipInfo(path.relative_to(REPORT).as_posix(), (2026,12,21,0,0,0))
                member.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(member,path.read_bytes())
    return b'\nconst maxData = '+json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()+b';\n'+Path(__file__).with_suffix('.js').read_bytes()
