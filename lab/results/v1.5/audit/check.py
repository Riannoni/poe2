"""Run from the repository root, e.g. python3 lab/results/v1.5/audit/check.py web/base-v14.json --repair-in-memory."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import runpy

M=runpy.run_path(str(Path(__file__).with_name('fix.py')))
data=json.loads(Path(sys.argv[1]).read_text())
repair='--repair-in-memory' in sys.argv
if repair:
    M['fix'](data)
checks=Counter()
issues={}
groups_seen=set()
foreign=re.compile('[a-zA-Z]{2,}')

def check(ok, label):
    if not ok:
        issues.setdefault(key,Counter())[label]+=1

def no_foreign(text):
    return not foreign.search(re.sub(r'\b[IVX]+\b','',text))

def gem_check(gem, display, first):
    label=display.split(' ·')[0]
    target=M['localized'](gem.get('nameSpec'))
    if gem.get('skillId')=='ThornsPlayer':
        target='Шипы'
    check(bool(label) and label==target and no_foreign(display),'gem_name')
    groups_seen.add(gem.get('nameSpec'))
    lv=re.search(r'ур\. (\d+)',display)
    q=re.search(r'кач\. (\d+)%',display)
    corrupt=re.search(r'([+-]\d+) от осквернения',display)
    num=M['number']
    check(int(lv[1] if lv else 1)==num(gem.get('level'),1) and (lv or not first),'level')
    check(int(q[1] if q else 0)==num(gem.get('quality')),'quality')
    check(int(corrupt[1] if corrupt else 0)==num(gem.get('corruptLevel')),'corrupt_level')

for build, v in M['profiles'](data):
    key=build['id']+'/'+v['id']
    x=M['xml_of'](v)
    checks['profiles']+=1
    check(int(x.find('Build').get('level'))==v['level'],'character_level')
    for field in ('label','mainSkill','notes','flow','changes','actions','automatic','plan','choice','tradeoff','tree','treeDelta','passives'):
        check(bool(v.get(field)),'empty_'+field)
    selected=M['active_set'](x,'Skills').findall('Skill')
    main=selected[int(x.find('Build').get('mainSocketGroup'))-1].find('Gem')
    check(M['localized'](main.get('nameSpec'))==v['mainSkill'],'main_skill')
    skills={i['name'].split(' ·')[0]:i for i in v['skills']}
    check(len(skills)==len(v['skills']),'duplicate_groups')
    actions=set(v['actions'])
    check(len(actions)==len(v['actions'])==v['buttons'] and v['mainSkill'] in actions,'buttons')
    check(actions<={nm for nm,h in skills.items() if h['enabled']},'unavailable_action')
    known=set()
    for g in selected:
        gems=[z for z in g.findall('Gem') if z.get('enabled')!='false']
        if not gems:
            continue
        checks['groups']+=1
        checks['active_groups']+=g.get('enabled')!='false'
        checks['gems']+=len(gems)
        nm=M['localized'](gems[0].get('nameSpec'))
        if gems[0].get('skillId')=='ThornsPlayer':
            nm='Шипы'
        known.add(nm)
        if nm not in skills:
            check(False,'missing_granted_group' if g.get('source') else 'missing_group')
            continue
        row=skills[nm]
        check(row['enabled']==(g.get('enabled')!='false'),'enabled')
        check(bool(row.get('granted'))==bool(g.get('source')),'granted')
        if row['enabled'] and gems[0].get('nameSpec') in M['MANUAL']:
            check(nm in actions,'manual_action')
        labels=[row['name']]+row['supports']
        check(len(labels)==len(gems),'support_count')
        for n,(gem,display) in enumerate(zip(gems,labels)):
            gem_check(gem,display,n==0)
    check(set(skills)==known,'card_groups')
    equipped=M['items_of'](x)
    items={i['slot'].replace('Оружие · правая рука','Правая рука').replace('Оружие · левая рука','Левая рука'):i for i in v['items']}
    check(len(items)==len(v['items']),'duplicate_equipment')
    check(set(items)=={i['slot'] for i in equipped}, 'item_slots')
    for item in equipped:
        checks['equipped_items']+=1
        checks['jewels']+=item['slot'].startswith('Самоцвет')
        if item['slot'] not in items:
            check(False,'missing_item')
            continue
        a=items[item['slot']]
        check(a['name']==item['name'] and no_foreign(a['name']),'item_label')
        check(a['raw']==item['raw'] and no_foreign(a['raw']),'item_text')
    for n in v['tree']['nodes']:
        if n['type']=='ClassStart':
            check(n['name']==build['className'],'class_label')
        if n['type']=='AscendClassStart':
            check(n['name']==build['ascendancy'],'ascendancy_label')
    nodes=set(x.find('Tree').findall('Spec')[int(x.find('Tree').get('activeSpec','1'))-1].get('nodes').split(','))
    check(nodes=={str(n['id']) for n in v['tree']['nodes']},'tree_nodes')
checks['named_gem_types']=len(groups_seen-{''})
print(json.dumps({'counts':checks,'issues':issues},ensure_ascii=False,indent=2))
if issues:
    sys.exit(1)
