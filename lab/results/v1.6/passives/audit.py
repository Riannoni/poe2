import json,hashlib,gzip,sys
from pathlib import Path
w=Path(sys.argv[1])
trials=json.loads((w/'trials.json').read_text())
selected={'MM-07B':'legacy','MM-01B':'mix'}
audit=[]
summary=[]
for x in trials:
 bid=x['id']
 if x['case']!=selected[bid]:continue
 m=x['metrics']
 met={k:m[k] for k in ['EnergyShield','HitChance','Life','Mana','ManaPerSecondCost','ManaRegenRecovery','ManaUnreserved','PhysicalMaximumHitTaken','SpiritUnreserved','TotalDPS']}
 f=bid+'-jewel.xml'
 path=w/f
 assert path.exists()
 audit.append({'expected':dict(ascendClassName='Lich',className='Witch',level=90,mainSkill=m['effect'],metrics=met,points={'ascendancy':8,'ordinary':110}),'id':bid,'path':'/out/'+f})
 sword=bid=='MM-07B'
 base=next(q for q in trials if q['id']==bid and q['case']=='base')
 gain=round((m['TotalDPS']/base['metrics']['TotalDPS']-1)*100,2)
 note=('В пустое гнездо 22613 вставьте изумруд с 10% увеличения урона от молнии, 10% урона от стихий, 3% скорости атаки и 15% бонуса критического урона.' if sword else 'В пустое гнездо 25809 вставьте сапфир с 15% увеличения максимума энергетического щита, 10% урона от чар, 10% скорости регенерации маны и 15% бонуса критического урона.')
 note+=' Это даёт +'+str(gain).replace('.',',')+'% к урону основной атаки без дополнительных пассивных очков. Цена самоцвета зависит от торговых предложений.'
 attrs={k:[m[k.capitalize()],m['Req'+k.capitalize()]] for k in ('str','dex','int')}
 summary.append(dict(file=f,buildId=bid,baseId='focus-rage90' if sword else 'focus90',label=('Изумруд и меч' if sword else 'Сапфир и кинжал'),level=90,dps=m['TotalDPS'],es=m['EnergyShield'],life=m['Life'],mana=m['Mana'],physMaxHit=m['PhysicalMaximumHitTaken'],eleMaxHit=min(m[k+'MaximumHitTaken'] for k in ['Fire','Cold','Lightning']),netMana=x['resource']['netAfterUtility'],hitChance=m['HitChance'],resists={k:m[k.capitalize()+'Resist'] for k in ['fire','cold','lightning','chaos']},spirit={'total':m['Spirit'],'unreserved':m['SpiritUnreserved']},sha256=hashlib.sha256(path.read_bytes()).hexdigest(),openingMana=x['resource']['manaAfterZeroRecoveryBurst'],manaCost=m['ManaCost'],manaPerSecond=m['ManaPerSecondCost'],manaRegen=m['ManaRegenRecovery'],attributes=attrs,notes=note))
assert len(summary)==2
(w/'audit-inputs.json').write_text(json.dumps(audit,ensure_ascii=False))
(w/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
