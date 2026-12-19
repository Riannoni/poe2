"""Verify game plans 01 (2.1) and 06R (2.1), PoB comparison and site downloads."""
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from lich_plans113 import OLD, BASE, pack, storm, rupture


def verify(folder, plans, heart):
    site = folder/'witch'
    guide = (folder/'guide/index.html').read_text()
    assert plans['chaos']['steps'] == plans['rupture']['steps']
    assert plans['chaos']['late'] == plans['rupture']['late']
    assert plans['chaos']['asc'][:6] == plans['rupture']['asc'][:6]
    asc = heart['ascendancy'][:6] + [62797, 23352]
    assert [a['id'] for a in plans['rupture']['asc']] == asc
    assert [a['from'] for a in plans['rupture']['asc'][-2:]] == [0,7]
    assert storm()['passives'][-8:] == json.loads(OLD)['passives'][-8:]
    assert [s['n'] for s in plans['swords']['steps'] if s['id'] in (22613,61419)] == [79,83]
    assert rupture()['passives'][:-2] == json.loads((site/'MM-08B.build').read_text())['passives'][:-2]
    assert [p['id'] for p in rupture()['passives'][-2:]] == ['AscendancyWitch3Small2','AscendancyWitch3Notable2']
    for code, build, anchor in [('07B',storm(),'arc114'),('08R',rupture(),'dual06R')]:
        file = 'MM-'+code+'.build'
        assert (site/file).read_bytes() == pack(build).encode()
        assert build['link'].endswith('#01/3' if code=='07B' else '#06R/5')
        assert 'id="'+anchor+'"' in guide
        assert 'href="../witch/'+file+'"' in guide and build['ascendancy']=='Witch3'
        for level in range(1,101):
            def active(obj):
                lo,hi = obj.get('level_interval',[1,100])
                return lo <= level <= hi
            live = [s for s in build['skills'] if active(s)]
            ids = {s['id'].split('/')[-1] for s in live}
            assert len(ids)==len(live)<=9
            assert 'SkillGemChargedSlash' in ids and 'SkillGemBlasphemy' not in ids
            assert ('SkillGemSkewer' in ids)==(22<=level<=(44 if code=='07B' else 100))
            assert ('SkillGemDespair' in ids)==(code=='08R' and level>=66)
            if code=='08R':
                assert ('SkillGemBladeConduit' in ids) == (level >= 31)
                assert 'SkillGemEarthrend' not in ids
                assert len(live)+(level>=76)<=9
            for s in live:
                links=[g['id'].split('/')[-1] for g in s.get('support_skills',[]) if active(g)]
                assert len(links)==len(set(links))<=5
                if code=='07B' and s['id'].endswith('SkillGemSandScour'):
                    wanted = ['SupportGemInspiration'] if level<16 else [
                        'SupportGemLightningInfusion',
                        'SupportGemLivingLightning' + ('Two' if level>=46 else '')]
                    if 32<=level<=75:
                        wanted += ['SupportGemInspiration']
                    if level>=76:
                        wanted += ['SupportGemInspirationTwo','SupportGemRageTwo','SupportGemCullingStrikeTwo']
                    assert links == wanted
                    living = [g for g in s['support_skills'] if active(g) and 'LivingLightning' in g['id']]
                    assert all(g['id'].startswith('Metadata/Items/Gem/') for g in living)
                if s['id'].endswith('SkillGemSkewer'):
                    assert len(links)==2+(level>=45)+(level>=75)+(level>=90)
                    assert ('SupportGemChaosInfusion' in links)==(level>=54)
                if s['id'].endswith('SkillGemChargedSlash') and code=='07B':
                    assert len(links)==2+(level>=32)+(level>=66)+(level>=90)
                    assert ('SupportGemRageThree' in links)==(level>=60)
            items = [(s['inventory_id'],s.get('slot_x',0)) for s in build['inventory_slots'] if active(s)]
            assert len(items)==len(set(items)) and {('Offhand1',0),('Weapon1',0)}<=set(items)
    for name in ('levels','storm','campaign','rupture'):
        with ZipFile(BASE/name/'evidence.zip') as archive:
            assert archive.testzip() is None
            if name=='rupture':
                assert json.loads(archive.read('control.json'))['slots']=={'used':10,'limit':9}
                assert json.loads(archive.read('audit.json'))['status']=='pass'
    xml = '06R-MODEL-rupture-full-Skewer9.xml'
    assert (site/xml).read_bytes()==(BASE/'rupture'/xml).read_bytes()
    assert 'href="../witch/'+xml+'"' in guide
    root=ET.parse(site/xml)
    nodes=set(map(int, root.find('Tree/Spec').get('nodes').split(',')))
    assert nodes == set(heart['ordinary'][:110]+asc+[54447,23710])
    live={g.find('Gem').get('nameSpec') for g in root.findall('.//Skill') if g.get('enabled')=='true' and g.find('Gem') is not None}
    assert {'Skewer','Charged Slash','Blasphemy'}<=live and 'Blade Conduit' not in live
    def rows(path):
        with (BASE/path).open(encoding='utf-8-sig') as src:
            return list(csv.DictReader(src))
    for file,count in [('levels/series.csv',465),('campaign/series.csv',196),('storm/rotation.csv',300),('rupture/rotations.csv',256)]:
        assert len(rows(file))==count
    for target,tag in [('levels/levels.csv','dps'),('campaign/levels.csv','dps')]:
        result={(r['level'],r['tag']):float(r[tag]) for r in rows(target) if r[tag]}
        assert result['31','speed']>result['31','A']
        if target.startswith('levels'):
            assert result['45','fast']<result['45','A']
            assert result['75','rageFastA']>result['75','A']
        else:
            assert result['54','fast']>result['54','A']
    assert [round(float(r['dps'])) for r in rows('rupture/rotations.csv') if r['tag']=='master' and r['window']=='4' and r['taps']=='2' and r['delay'] in ('0','0.1')]==[70704,60078]
    print('Verified 01 with Blade Conduit and 06R at all 100 levels, 06R PoB and four combat reports.')
    return {**heart,'ascendancy':asc}
