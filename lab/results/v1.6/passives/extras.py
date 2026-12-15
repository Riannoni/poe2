import json,hashlib,gzip,sys
from pathlib import Path
w=Path(sys.argv[1])
trials=json.loads((w/'expanded.json').read_text())
selected={'MM-07B':'legacy','MM-01B':'mix'}
audit=[]
summary=[]
for x in trials:
 bid=x['id']
 case=x['case']
 if not case.endswith('-jewel'):continue
 m=x['metrics']
 met={k:m[k] for k in ['EnergyShield','HitChance','Life','Mana','ManaPerSecondCost','ManaRegenRecovery','ManaUnreserved','PhysicalMaximumHitTaken','SpiritUnreserved','TotalDPS']}
 f=bid+'-'+case+'.xml'
 path=w/f
 assert path.exists()
 audit.append({'expected':dict(ascendClassName='Lich',className='Witch',level=90,mainSkill=m['effect'],metrics=met,points={'ascendancy':8,'ordinary':110}),'id':bid+'-'+case,'path':'/out/'+f})
 sword=bid=='MM-07B'
 base=next(q for q in trials if q['id']==bid and q['case']=='base')
 gain=round((m['TotalDPS']/base['metrics']['TotalDPS']-1)*100,2)
 guard=case=='guard-jewel'
 label='Слабость, пять поддержек и изумруд' if guard else 'Изумруд на скорость атаки'
 note=('Сохраните «Слабость» с «Возвышенным проклятием». Для «Свирепости III» и «Быстрых атак II» вместе нужно пять гнёзд поддержки. ' if guard else 'Четыре поддержки основной атаки. Цена перехода на «Свирепость III» указана в базовом комплекте. ')+ 'Вставьте в гнездо 22613 изумруд с 10% увеличения урона от атак и 3% скорости атаки. Дополнительные очки дерева не нужны.'
 attrs={k:[m[k.capitalize()],m['Req'+k.capitalize()]] for k in ('str','dex','int')}
 summary.append(dict(file=f,buildId=bid,baseId='focus-rage90' if sword else 'focus90',label=label,level=90,dps=m['TotalDPS'],es=m['EnergyShield'],life=m['Life'],mana=m['Mana'],physMaxHit=m['PhysicalMaximumHitTaken'],eleMaxHit=min(m[k+'MaximumHitTaken'] for k in ['Fire','Cold','Lightning']),netMana=x['resource']['netAfterUtility'],hitChance=m['HitChance'],resists={k:m[k.capitalize()+'Resist'] for k in ['fire','cold','lightning','chaos']},spirit={'total':m['Spirit'],'unreserved':m['SpiritUnreserved']},sha256=hashlib.sha256(path.read_bytes()).hexdigest(),openingMana=x['resource']['manaAfterZeroRecoveryBurst'],manaCost=m['ManaCost'],manaPerSecond=m['ManaPerSecondCost'],manaRegen=m['ManaRegenRecovery'],attributes=attrs,notes=note))
assert len(summary)==2
(w/'extra-inputs.json').write_text(json.dumps(audit,ensure_ascii=False))
summary=json.loads((w/'summary.json').read_text())[:2]+summary
(w/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
