#!/usr/bin/env python3
"""Derive browser data directly from the immutable, audited v1.2 evidence.

Run from any directory: python lab/build-site-data-v12.py [--site /path/to/dist]
The generated browser dataset is also tracked as web/data.json.
"""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import zipfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'lab/results/v1.2'
LABELS={
 'practical90':'Уровень 90 · редкие вещи',
 'campaign100':'100 · без бонусов Expedition',
 'ideal100':'100 · основной финал',
 'recovery-campaign100':'100 · защита без Expedition',
 'recovery100':'100 · защита и восстановление',
 'aura100':'100 · аура Despair',
 'compact100':'100 · компактная панель',
}
SLOT_NAMES={'Weapon 1':'Оружие · правая рука','Weapon 2':'Оружие · левая рука','Body Armour':'Нагрудник',
 'Helmet':'Шлем','Gloves':'Перчатки','Boots':'Сапоги','Belt':'Пояс','Amulet':'Амулет',
 'Ring 1':'Кольцо 1','Ring 2':'Кольцо 2','Flask 1':'Флакон жизни','Flask 2':'Флакон маны',
 'Charm 1':'Оберег 1','Charm 2':'Оберег 2','Charm 3':'Оберег 3'}
RUSSIAN={'Charged Slash':'Заряженный разрез','Blade of Night':'Клинок ночи',
 'Shadow Assault':'Нападение из тени','Shroud':'Покров','Eclipse':'Затмение'}

def load(p): return json.loads(p.read_text())
def textgem(g):
    n=g['name']; ru=RUSSIAN.get(n)
    return (ru+' / ' if ru else '')+n+f" · ур. {g['level']}"+(f" · кач. {g['quality']}%" if g.get('quality') else '')

def note(bid,mode,resource):
    if mode=='practical90':
        parts=['Цель 90-го уровня с хорошими редкими вещами. Это не подтверждённая дешёвая торговая корзина. 110 обычных + 8 очков Восхождения.']
    elif 'campaign100' in mode:
        parts=['100-й уровень, 123 обычных + 8 очков Восхождения, без четырёх бонусов Grand Expedition. Это финальный комплект, а не маршрут прохождения кампании.']
    else:
        parts=['100-й уровень, 124 обычных + 8 очков Восхождения. Требуются все четыре постоянных бонуса Grand Expedition.']
    if 'recovery' in mode: parts.append('Самостоятельный комплект на защиту. Его щит и Max Hit нельзя складывать с DPS другого профиля.')
    if mode=='compact100':parts.append('Шесть основных действий с Temporal Rift; Convalescence отключена.')
    if mode=='aura100':parts.append('Despair через Blasphemy повышает урон, но уменьшает запас жизни, щита и маны после расходов.')
    parts.append('Баланс маны включает заданную нагрузку всей панели без помощи leech и флаконов. Это ресурсная проверка, не измеренный урон цикла.')
    if bid=='MM-03B' and mode=='practical90':parts.append('Sand Scour: 1 раз/с → +22,6 маны/с; 2 раза/с → −16,4 маны/с. Rending Dash — запасная замена Rift.')
    if bid=='MM-06B':parts.append('Входящий урон дополнительно расходует ману через Force of Will.')
    return ' '.join(parts)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--site',type=Path);args=ap.parse_args()
    data=load(ROOT/'data/build-guide-v1.2.json');codes=load(BASE/'pob-codes.json')
    roadmap_path=ROOT/'data/roadmaps-v1.2.json';roadmaps=load(roadmap_path) if roadmap_path.exists() else {}
    edge_data=load(ROOT/'data/tree-edges-v1.2.json')
    all_edges=edge_data['edges']
    by_id={b['id']:b for b in data['builds']}
    for b in data['builds']:
        b['variants']=[];b['roadmap']=roadmaps.get(b['id'],[])
        b['guideUrl']=f"https://github.com/Riannoni/poe2/blob/main/docs/roadmaps-v1.2/{b['id']}.md"
    with zipfile.ZipFile(BASE/'native-evidence.zip') as archive:
        for group in ['daggers','swords-core','swords-recovery']:
            evidence=json.loads(archive.read(group+'/final-evidence-v12.json'))
            prepared=json.loads(archive.read(group+'/prepared-v12.json'))
            pre={(p['id'],p['mode']):p for p in prepared['results']}
            for r in evidence['results']:
                bid,mode=r['id'],r['mode'];m=r['baseline']['metrics'];p=pre[(bid,mode)]
                nodes=[]
                for n in r['tree']:
                    nodes.append({**n,'ascendancy':bool(n.get('ascendancy'))})
                ids={str(n['id']) for n in nodes}
                edges=[e for e in all_edges if str(e[0]) in ids and str(e[1]) in ids]
                items=[]
                for item in r['items']+p['utility']['items']:
                    name=item.get('base') or item.get('name') or item['slot']
                    if item.get('rarity')=='UNIQUE':name=item['name']
                    items.append({'slot':SLOT_NAMES.get(item['slot'],item['slot']),'name':name,'raw':item['raw']})
                filename=f'{bid}-{mode}.xml'
                skills=[{'name':textgem(s['gems'][0]),'enabled':s['enabled'],
                         'supports':[g['name'] for g in s['gems'][1:] if g['enabled']]} for s in r['skills'] if s['gems']]
                v={'id':mode,'kind':'endgame','manaScope':'Вся выбранная панель; без leech и флакона','label':LABELS[mode],'level':r['level'],'points':r['points']['ordinary'],
                   'dps':m['TotalDPS'],'es':m['EnergyShield'],'life':m['Life'],'mana':m['Mana'],
                   'physMaxHit':m['PhysicalMaximumHitTaken'],
                   'eleMaxHit':min(m['FireMaximumHitTaken'],m['ColdMaximumHitTaken'],m['LightningMaximumHitTaken']),
                   'netMana':p['resourceStress']['netAfterUtility'],'hitChance':m['HitChance'],
                   'resists':{k:m[t+'Resist'] for k,t in [('fire','Fire'),('cold','Cold'),('lightning','Lightning'),('chaos','Chaos')]},
                   'spirit':{'total':m['Spirit'],'unreserved':m['SpiritUnreserved']},
                   'notes':note(bid,mode,p['resourceStress']),'download':'downloads/'+filename,'code':codes[bid+'/'+mode],
                   'skills':skills,'items':items,'passives':[n for n in nodes if n['type']!='Normal'],
                   'tree':{'nodes':nodes,'edges':edges},'mainSkill':r['main'],
                   'conditions':[{'name':c['name'],'dps':c['metrics']['TotalDPS']} for c in r['conditional']]}
                by_id[bid]['variants'].append(v)
    assert len(data['builds'])==5 and sum(len(b['variants']) for b in data['builds'])==23
    campaign=BASE/'campaign'
    campaign_data=load(campaign/'data.json')
    campaign_codes=load(campaign/'pob-codes.json')
    campaign_evidence=json.loads(gzip.decompress((campaign/'native-evidence.json.gz').read_bytes()))
    audit={r['id']:r for r in campaign_evidence['audit']['results']}
    stage_labels={'start':'Старт','A1':'Акт 1','A2':'Акт 2','A3':'Акт 3','A4':'Акт 4','A5':'Акт 5','A6':'Акт 6','M75':'Первые карты'}
    for b in data['builds']:b['campaignProfiles']=[]
    for r in campaign_data['profiles']:
        bid,stage=r['id'],r['stage'];m=r['metrics'];a=audit[bid+'/'+stage]
        assert a['status']=='pass' and a['failed']==0 and not a['warnings']
        xml=ET.parse(ROOT/r['xml'])
        raw_items={int(i.get('id')):(i.text or '').strip() for i in xml.findall('.//Items/Item')}
        items=[{'slot':SLOT_NAMES.get(i['slot'],i['slot']),'name':i['base'],'raw':raw_items[i['id']]} for i in a['items']]
        nodes=[{**n,'ascendancy':bool(n.get('ascendancy'))} for n in r['tree']]
        ids={str(n['id']) for n in nodes}
        edges=[e for e in all_edges if str(e[0]) in ids and str(e[1]) in ids]
        skills=[{'name':textgem(s['gems'][0]),'enabled':s['enabled'],
                 'supports':[g['name'] for g in s['gems'][1:] if g['enabled']]} for s in a['skills'] if s['gems']]
        notes=[f"Проверенный этап {stage_labels[stage]}, уровень {r['level']}: {r['ordinaryPoints']} обычных + {r['ascendancyPoints']} очков Восхождения.",
               'Уровень обозначает контрольную точку, не обязательный уровень завершения акта. Требуются соответствующие награды заданий, испытания и сокеты поддержки.',
               'Баланс маны здесь относится только к непрерывной основной атаке, без utility, leech и флакона; на ранних этапах нужен флакон маны. Вещи — ориентир по свойствам, не обязательная покупка точных копий.']
        if stage in ['A6','M75']:notes.append('В перчатках +33% сопротивления огню заменены на +33% сопротивления холоду. Все три стихийных сопротивления достигают 75%; хаос показан отдельно.')
        if stage=='A1' and bid in ['MM-07B','MM-03B','MM-06B']:notes.append('Улучшен ранний путь через Pure Energy, Mana Regeneration и Open Mind. Для следующего этапа предусмотрен возврат 3 узлов у Sorceress или 4 у Witch.')
        v={'id':'campaign-'+stage,'kind':'campaign','stage':stage,'label':f"{stage_labels[stage]} · уровень {r['level']}",
           'level':r['level'],'points':r['ordinaryPoints'],'dps':m['TotalDPS'],'es':m['EnergyShield'],
           'life':m['Life'],'mana':m['Mana'],'physMaxHit':m['PhysicalMaximumHitTaken'],
           'eleMaxHit':min(m['FireMaximumHitTaken'],m['ColdMaximumHitTaken'],m['LightningMaximumHitTaken']),
           'netMana':m['netNoLeech'],'manaScope':'Основная атака; без utility и флакона','hitChance':m['HitChance'],
           'resists':{k:m[t+'Resist'] for k,t in [('fire','Fire'),('cold','Cold'),('lightning','Lightning'),('chaos','Chaos')]},
           'spirit':{'total':m['Spirit'],'unreserved':m['SpiritUnreserved']},'notes':' '.join(notes),
           'download':f'downloads/campaign/{bid}/{stage}.xml','code':campaign_codes[bid+'/'+stage],
           'skills':skills,'items':items,'passives':[n for n in nodes if n['type']!='Normal'],
           'tree':{'nodes':nodes,'edges':edges},'passiveOrder':r['passiveOrder'],'mainSkill':r['mainSkill'],'conditions':[]}
        by_id[bid]['campaignProfiles'].append(v)
    assert sum(len(b['campaignProfiles']) for b in data['builds'])==40
    for b in data['builds']:b['campaignProfiles'].sort(key=lambda v:v['level'])
    with zipfile.ZipFile(campaign/'campaign-profiles.zip','w',zipfile.ZIP_DEFLATED) as z:
        for r in campaign_data['profiles']:z.write(ROOT/r['xml'],f"{r['id']}/{r['stage']}.xml")
        for name in ['README.md','pob-codes.json','summary.csv','respec-bridges.json','validation-summary.json']:z.write(campaign/name,name)
    output=ROOT/'web';output.mkdir(exist_ok=True)
    (output/'data.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
    if args.site:
        args.site.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(output/'data.json',args.site/'data.json')
        (args.site/'downloads').mkdir(exist_ok=True)
        for p in (BASE/'profiles').glob('*.xml'):shutil.copyfile(p,args.site/'downloads'/p.name)
        shutil.copyfile(BASE/'verified-profiles.zip',args.site/'downloads/verified-profiles.zip')
        for r in campaign_data['profiles']:
            target=args.site/'downloads/campaign'/r['id']/(r['stage']+'.xml')
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/r['xml'],target)
        shutil.copyfile(campaign/'campaign-profiles.zip',args.site/'downloads/campaign-profiles.zip')
    print(json.dumps({'builds':5,'profiles':23,'campaignProfiles':40,'roadmapStages':sum(len(b['roadmap']) for b in data['builds']),
                      'nodes':sum(len(v['tree']['nodes']) for b in data['builds'] for v in b['variants'])}))

if __name__=='__main__':main()
