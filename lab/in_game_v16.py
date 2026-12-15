"""Experimental PoE 2 v1 planner. See https://www.pathofexile.com/developer/docs/game."""
import json, base64, zlib
from pathlib import Path
ids=json.loads(Path('lab/game-ids-v16.json').read_text())
def create(b,v,xml,loc,ascendancy,out):
    filename=b['id']+'-'+v['id']+'.build'
    plan=dict(name=b['shortName']+' · '+v['label'],author='Riannoni',link=b['guideUrl'],
              ascendancy=ascendancy,passives=[],skills=[],inventory_slots=[])
    points={p['id']:p['point'] for p in v.get('passiveOrder',[])}
    for n in v['tree']['nodes']:
        if n['type'] in ('ClassStart','AscendClassStart'):continue
        mode=int(n.get('allocMode') or 0)
        assert 0<=mode<=2
        order=points.get(n['id'])
        hint=(f'Шаг {order} · ' if order else '')+n['name']
        plan['passives'].append(dict(id=ids['passives'][str(n['id'])],weapon_set=mode,additional_text=hint))
    skipped=[]
    for group in loc['active_set'](xml,'Skills').findall('Skill'):
        if group.get('source') or group.get('enabled')=='false':continue
        gems=[g for g in group.findall('Gem') if g.get('enabled')!='false']
        if not gems:continue
        refs=[ids['gems'][g.get('gemId')] for g in gems]
        entries=[dict(id=r['id'],additional_text=loc['name'](g,i==0)) for i,(r,g) in enumerate(zip(refs,gems))]
        if any(r['meta'] for r in refs):
            skipped.append(' → '.join(e['additional_text'] for e in entries))
            continue
        entry=entries[0]
        if len(entries)>1:entry['support_skills']=entries[1:]
        plan['skills'].append(entry)
    plan['description']=v['advice']+' '+v['unlock']
    if skipped:plan['description']+=' Настройте вручную — '+' / '.join(skipped)+'.'
    for group in v['skills']:
        if group['enabled'] and group.get('granted') and group['supports']:
            plan['description']+=' Поддержки встроенного умения «'+group['name']+'» — '+', '.join(group['supports'])+'.'
    for i in v['items']:
        if i['slot'].startswith('Самоцвет'):
            plan['description']+=' '+i['slot']+' — '+i['name']+'.'
    slotids={label:ids['slots'][k] for k,label in loc['SLOTS'].items()}
    for item in v['items']:
        if item['slot'].startswith('Самоцвет'):continue
        key,index=slotids[item['slot']]
        props=[l for l in item['raw'].splitlines()[2:] if not l.startswith(('Собственных свойств','Уровень предмета','Требуемый уровень','Качество: 0'))]
        plan['inventory_slots'].append(dict(inventory_id=key,slot_x=index,additional_text='\n'.join([item['name']]+props)))
    assert plan['ascendancy'] and plan['skills'] and plan['inventory_slots']
    assert len({n['id'] for n in plan['passives']})==len(plan['passives']),filename
    raw=json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()
    file=out/'downloads/game'/filename
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_bytes(raw)
    v['game']=dict(file=filename,manual=skipped,code=base64.b64encode(zlib.compress(raw,9)).decode())
    return file
