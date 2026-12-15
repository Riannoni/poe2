"""Prepare immutable donor codes + synthetic controls for independent PoB runs.
Run from project root, pass the host folder mounted as /out.
"""
import base64, gzip, hashlib, json, sys, zlib
import xml.etree.ElementTree as ET
from pathlib import Path
src = Path(__file__).resolve().parent
lab = src.parents[2]
work = Path(sys.argv[1])
work.mkdir(parents=True, exist_ok=True)
donors = json.loads(gzip.decompress((src/'inputs.json.gz').read_bytes()))
jobs = []
control_config = ET.parse(lab/'results/v1.2/profiles/MM-07B-practical90.xml').find('Config')
modes = ['source', 'neutral', 'matched']
common = dict(enemyIsBoss='Pinnacle', enemyLevel=82, enemyDistance=20, resistancePenalty=-60)
# Match v1.2 baseline. No precharged banner, shock, recent kills or Withered stacks.
common.update(conditionEnemyShocked=False, conditionShockEffect=0, conditionEnemyBlinded=False,
    conditionInStealth=False, conditionLowMana=False, parryActive=False, conditionEnemyHeavyStunned=False,
    conditionKilledRecently=False, windDancerStacks=0, multiplierRage=0, bannerPlanted=False,
    bannerValour=0, multiplierWitheredStackCount=0, conditionKilledShockedLast3Seconds=False,
    conditionEnemyOnShockedGround=False, conditionShockedEnemyRecently=False)
def prep(id_, xml, main, mode, owner, level=None):
    assert len(xml)<1000000 and b'<!DOCTYPE' not in xml
    b = ET.fromstring(xml)
    assert b.find('Tree/Spec').get('treeVersion')=='1_0'
    char = b.find('Build')
    skills=b.find('Skills')
    active=skills.find("SkillSet[@id='%s']"%skills.get('activeSkillSet','1'))
    if active is None: active=skills
    groups=active.findall('Skill')
    group=next(g for g in groups if g.get('enabled')!='false' and g.find('Gem') is not None and g.find('Gem').get('nameSpec')==main)
    items=b.find('Items')
    original_set=items.get('weaponSet','1')
    validsets=[str(t) for t in (1,2,3) if group.get('set'+str(t))!='false']
    # Preserve the exported weapon set if it can use the actual skill. Otherwise use its assigned set.
    ws=original_set if original_set in validsets else validsets[0]
    items.set('weaponSet',ws)
    for it in items.findall('ItemSet'): it.set('weaponSet',ws)
    char.set('mainSocketGroup',str(1+groups.index(group)))
    group.set('mainActiveSkill','1')
    gem=group.find('Gem')
    gem.set('statSetIndex','1')
    for s in gem.findall('StatSetIndex'): s.set('index','1')
    removed=[]
    if mode!='source':
        for cfg in b.findall('Config/ConfigSet'):
            for e in list(cfg):
                if e.tag=='CustomModifierBlock':
                    if (e.text or '').strip():
                        assert owner=='local' and e.get('title','').startswith('Verified Grand Expedition quest rewards')
                    continue
                if e.tag=='Input' and e.get('name','').startswith('quest') and (mode=='neutral' or owner=='local'): continue
                cfg.remove(e)
            if mode=='matched' and owner=='external':
                for e in control_config.findall('ConfigSet/Input'): cfg.append(e)
            for key, value in common.items():
                typ = 'boolean' if type(value) is bool else 'number' if type(value) is int else 'string'
                ET.SubElement(cfg,'Input',name=key,**{typ:str(value).lower() if typ=='boolean' else str(value)})
        for g in groups:
            if g.get('enabled')=='false' or g.find('Gem') is None: continue
            name=g.find('Gem').get('nameSpec')
            if name in ['Despair','Enfeeble','Elemental Weakness','Vulnerability','Temporal Chains','Flammability','Conductivity','Frostbite']:
                g.set('enabled','false')
                removed.append(name)
    path=id_+'-'+mode+'.xml'
    (work/path).write_bytes(ET.tostring(b,encoding='utf-8'))
    jobs.append(dict(id=id_,path='/out/'+path,main=main,owner=owner,mode=mode,originalSet=original_set,
         activeSet=ws,muted=removed,sha256=hashlib.sha256(xml).hexdigest(),
         supports=[g.get('nameSpec') for g in group.findall('Gem')[1:] if g.get('enabled')!='false']))
for d in donors:
    data = zlib.decompress(base64.urlsafe_b64decode(d['code']+'==='))
    assert hashlib.sha256(data).hexdigest()==d['sha256']
    for mode in modes:
        prep(d['id'],data,'Shadow Assault' if d['id'].startswith('D') or d['id'] in ['A1','CL','LD1','CD1'] else 'Charged Slash',mode,'external')
for tag in ['01B','02A','03B','06B','07B']:
    name='MM-'+tag
    for tier in ['practical90','ideal100','moderate90']:
        file = lab/'results/v1.2/profiles'/(name+'-'+tier+'.xml')
        if tier=='moderate90': file = lab/'results/v1.4/gear'/(name+'-90.xml')
        if not file.exists() and tier=='moderate90':
            file = work.parent/'gear'/(name+'-90.xml')
        if not file.exists() and tier=='moderate90': continue
        prep(name+'-'+tier,file.read_bytes(),'Shadow Assault' if tag in ['01B','02A'] else 'Charged Slash','matched','local')
(work/'jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2))
print('Cases:',len(jobs))

