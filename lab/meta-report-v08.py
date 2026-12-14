"""Generate comparison tables from measured PoB snapshots. No external gear edits."""
import csv, json, hashlib, zipfile, pathlib, sys
root=pathlib.Path('.')
src=root/'out-v08'
dest=root/'lab/results/v0.8'
dest.mkdir(exist_ok=True,parents=True)
sources={
 'META-LICH-84':('ED/Contagion Lich','Essence Drain DoT','https://poe.ninja/poe2/builds/conquerorsofwraeclast/character/azardotil-7891/weeeewewewewewe'),
 'META-INF-83':('ED Infernalist','Essence Drain DoT','https://poe.ninja/poe2/builds/conquerorsofwraeclast/character/Schleepin-4618/SkeetEdc'),
 'META-STORM-REAL':('Spark/Firestorm Stormweaver','Spark direct hit','https://poe.ninja/poe2/builds/conquerorsofwraeclast/character/AKRIDx-3019/SecretSparker'),
 'META-CHRONO-REAL':('Ice Nova/Snap Chronomancer','Ice Nova direct hit','https://poe.ninja/poe2/profile/NikeInvictus-5495/conquerorsofwraeclast/character/SNW_rhinne'),
}
data=json.loads((src/'meta-native-v08.json').read_text())
assert len(data['results'])==4 and not data['errors']
def dump(name,rows):
 with (dest/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main_dps(r,m):
 return m['TotalDot'] if r['id'] in ('META-LICH-84','META-INF-83') else m['TotalDPS']
rows=[]
for r in csv.DictReader(open(root/'lab/results/v0.6/summary.csv')):
 rows.append(dict(id=r['id'],name=r['name'],origin='lab',level=90,metric='primary hit',baseline=float(r['pinnacle_dps']),map_primary=float(r['map_dps']),uber_primary=float(r['uber_dps']),ehp=float(r['ehp']),phys_max=float(r['phys_hit']),net_mana_continuous=float(r['net_mana']),cold_res=75,chaos_res=75,conditioned_primary='',condition='',source='v0.6 summary.csv'))
actions=[]
scenarios=[]
manifest=[]
for r in data['results']:
 i=r['id'];m=r['baseline'];name,metric,url=sources[i]; k=next(k for k in ('demon10','wither','shock15') if k in r)
 rows.append(dict(id=i,name=name,origin='public character export',level=r['level'],metric=metric,baseline=main_dps(r,m),map_primary=main_dps(r,r['map']),uber_primary=main_dps(r,r['uber']),ehp=m['TotalEHP'],phys_max=m['PhysicalMaximumHitTaken'],net_mana_continuous=m['ManaRegenRecovery']-m['ManaPerSecondCost'],cold_res=m.get('ColdResist'),chaos_res=m.get('ChaosResist'),conditioned_primary=main_dps(r,r[k]),condition=k+' + curse',source=url))
 for state,v in r.items():
  if state.endswith('Actions'):
   for a in v:
    q=a.get('metrics') or {}
    actions.append(dict(id=i,state=state,group=a['group'],effect=a['effect'],label=a['label'],hit_dps=q.get('TotalDPS'),dot_dps=q.get('TotalDot'),combined_pob=q.get('CombinedDPS'),average_damage=q.get('AverageDamage'),cast_rate=q.get('Speed'),duration=q.get('Duration'),trigger_time=q.get('TriggerTime'),mana_cost=q.get('ManaCost'),error=a.get('error')))
  elif isinstance(v,dict) and 'TotalEHP' in v:
   scenarios.append(dict(id=i,state=state,primary_dps=main_dps(r,v),ehp=v['TotalEHP'],phys_max=v['PhysicalMaximumHitTaken'],mana_regen=v.get('ManaRegenRecovery'),mana_spend=v.get('ManaPerSecondCost'),mana_cost=v.get('ManaCost'),duration=v.get('Duration'),life_regen=v.get('LifeRegenRecovery'),life_degen=v.get('LifeDegen'),spirit_free=v.get('SpiritUnreserved')))
 import xml.etree.ElementTree as ET
 original=src/(i+'.xml')
 s=ET.parse(original).getroot().find('.//Spec')
 manifest.append(dict(id=i,source=url,level=r['level'],tree_version=s.get('treeVersion'),sha256=hashlib.sha256(original.read_bytes()).hexdigest(),native_valid=r['valid'],ordinary_union_pob=r['points']['ordinary'],ascendancy_points=r['points']['asc'],weapon_set_1_nodes=len((s.find('WeaponSet1').get('nodes') or '').split(',')) if s.find('WeaponSet1') is not None else 0,weapon_set_2_nodes=len((s.find('WeaponSet2').get('nodes') or '').split(',')) if s.find('WeaponSet2') is not None else 0))
dump('primary-comparison.csv',rows)
dump('external-actions.csv',actions)
dump('external-conditions.csv',scenarios)
dump('sources.csv',manifest)
with zipfile.ZipFile(dest/'external-imports-and-native.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(src.glob('META*')):
  if p.suffix in ('.xml','.txt'):z.write(p,p.name)
 z.write(src/'meta-native-v08.json','meta-native-v08.json')
 z.write(src/'meta-native.log','meta-native.log')
with zipfile.ZipFile(dest/'external-imports-and-native.zip') as z: assert z.testzip() is None
print('rows',len(rows),'actions',len(actions),'conditions',len(scenarios),'imports',len(manifest))
