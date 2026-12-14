#!/usr/bin/env python3
"""Finite legal rare/premium fixtures; exact affix provenance, no trade-price claim.

Usage: python lab/ideal-daggers-v12-gear.py POB_DIR OUTPUT_JSON [GGG_TREE_JSON]
The optional GGG tree generates two ten-point plans at level 100. Input rare
fixtures use ordinary positive-weight affixes, <=3 prefixes and <=3 suffixes.
"""
import collections
import decimal
import json
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

pob, target = map(pathlib.Path, sys.argv[1:3])
assert subprocess.check_output(['git', '-C', str(pob), 'rev-parse', 'HEAD'], text=True).strip() == '3d6df1a6600976d50131baa5698e606f31e51db5'
data = pob / 'src/Data'
bases = {}
for path in (data / 'Bases').glob('*.lua'):
    for block in re.findall(r'itemBases\[.*?\] = \{(.*?)\n\}', path.read_text(), re.S):
        name = re.search(r'name = "([^"]+)"', block)
        tags = re.search(r'tags = \{(.*?)\}', block)
        if name and tags:
            implicit = re.search(r'\bimplicit = "([^"]*)"', block)
            bases[name[1]] = {'tags': re.findall(r'(\w+) = true', tags[1]), 'implicit': implicit[1].split('\\n') if implicit else []}
mods = []
for line in (data / 'ModItem.lua').read_text().splitlines():
    match = re.match(r'\s*\["([^"]+)"\] = \{ type = "(Prefix|Suffix)", affix = ".*?", (.*?)statOrder.*?level = (\d+), group = "(.*?)", weightKey = \{(.*?)\}, weightVal = \{(.*?)\}.*?modTags = \{(.*?)\}', line)
    if not match:
        continue
    key, kind, texts, level, group, keys, vals, tags = match.groups()
    mods.append({'id': key, 'kind': kind, 'templates': re.findall(r'"([^"]+)"', texts), 'level': int(level), 'group': group,
                 'weights': list(zip(re.findall(r'"([^"]+)"', keys), map(int, re.findall(r'\d+', vals)))), 'tags': re.findall(r'"([^"]+)"', tags)})

def weight(mod, base):
    for tag, val in mod['weights']:
        if tag in bases[base]['tags']:
            return 0 if tag.startswith('genesis_tree_') else val
    return 0

def roll(text, best=True):
    def replace(m):
        lo, hi = map(decimal.Decimal, m.groups())
        return str(hi if best else (lo + hi) / 2).rstrip('0').rstrip('.') if '.' in str(hi) else str(int(hi if best else (lo + hi) // 2))
    return re.sub(r'\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)', replace, text)

def item(slot, base, groups, catalyst=None):
    assert catalyst is None or slot in ['Ring 1','Ring 2','Amulet'], (slot, 'catalysts apply only to rings/amulets')
    affixes = []
    for group in groups:
        candidates = [m for m in mods if m['group'] == group and m['level'] <= 100 and weight(m, base) > 0]
        assert candidates, (slot, base, group)
        m = max(candidates, key=lambda x: (x['level'], x['id']))
        affixes.append({**m, 'rolls': [roll(t) for t in m['templates']], 'spawnWeight': weight(m, base)})
    assert len({m['group'] for m in affixes}) == len(affixes)
    assert all(sum(m['kind'] == k for m in affixes) <= 3 for k in ['Prefix', 'Suffix'])
    implicit = [roll(t) for t in bases[base]['implicit']]
    implicit_override = None
    if slot == 'Belt':
        # Official 1.0.0 notes override stale pinned Base/belt.lua (1-3).
        # This is a real item implicit, not a custom engine modifier.
        implicit = [re.sub(r'Has \d+ Charm Slot(?:s)?', 'Has 2 Charm Slots', t) for t in implicit]
        implicit_override = {'source':'https://pathofexile2.com/community/post/683/comment/1831','version':'1.0.0','reason':'Belt implicit maximum changed from 3 to 2; pinned base data are stale.'}
    raw = ['Rarity: RARE', 'Ideal12 ' + slot, base, 'Item Level: 100', 'Quality: 20' if slot not in ['Ring 1','Ring 2','Amulet','Belt'] else 'Quality: 0']
    if catalyst:
        raw += ['Catalyst: ' + catalyst, 'CatalystQuality: 20']
    raw += ['Implicits: ' + str(len(implicit)), *implicit]
    for m in affixes:
        tag = '{tags:' + ','.join(m['tags']) + '}' if m['tags'] else ''
        raw += [tag + line for line in m['rolls']]
    return {'slot': slot, 'base': base, 'raw': '\n'.join(raw), 'affixes': affixes, 'implicit': implicit, 'catalyst': catalyst,'implicitOverride':implicit_override}

W = ['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating']
WS = ['LocalIncreasedAttackSpeed','LocalCriticalStrikeChance','GlobalIncreaseMeleeSkillGemLevel']
life, mana, fire, cold, light, chaos = 'IncreasedLife','IncreasedMana','FireResistance','ColdResistance','LightningResistance','ChaosResistance'
armour = [
 ('Body Armour','Sacramental Robe',['LocalEnergyShieldPercent','LocalEnergyShield',life],[fire,cold,light]),
 ('Helmet','Kamasan Tiara',['LocalEnergyShieldPercent','LocalEnergyShield',life],[fire,cold,light]),
 ('Gloves','Vaal Gloves',['LocalEnergyShieldPercent','LocalEnergyShield',life],[fire,light,chaos]),
 ('Boots','Sandsworn Sandals',['LocalEnergyShieldPercent',life,'MovementVelocity'],[cold,light,chaos]),
]
common = [item(slot,base,p+s) for slot,base,p,s in armour]
common += [
 item('Ring 1','Ruby Ring',[life,mana,'PhysicalDamage','Dexterity','Intelligence','ManaRegeneration'],'Neural'),
 item('Ring 2','Sapphire Ring',[life,mana,'PhysicalDamage','Dexterity','ManaRegeneration',chaos],'Neural'),
 item('Amulet','Jade Amulet',[life,mana,'BaseSpirit','Strength','GlobalIncreaseMeleeSkillGemLevel','ManaRegeneration'],'Neural'),
 item('Belt','Linen Belt',[life,mana,'BeltIncreasedCharmDuration','Strength',chaos,light]),
]
weapons = []
for base in ['Honed Dagger','Spectral Kris','Ornate Knife','Crescent Dagger']:
    weapons.append({'name': base.replace(' ','-')+'-physical-level','items':[item('Weapon '+str(i),base,W+WS) for i in [1,2]]})
for name,prefixes in [('phys-lightning',['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalLightningDamage']),('flat-three',['LocalPhysicalDamage','LocalLightningDamage','LocalColdDamage'])]:
    weapons.append({'name': 'Honed-'+name, 'items':[item('Weapon '+str(i),'Honed Dagger',prefixes+WS) for i in [1,2]]})
for suffix in ['MaximumDarkness','AdditionalShadeLimit']:
    for n in [1,2]:
        weapons.append({'name':'Spectral-'+suffix+'-'+str(n),'items':[item('Weapon '+str(i),'Spectral Kris',W+['LocalIncreasedAttackSpeed',suffix if i<=n else 'LocalCriticalStrikeChance','GlobalIncreaseMeleeSkillGemLevel']) for i in [1,2]]})
alternatives = []
for slot,base,p,s in armour:
    if slot in ['Body Armour','Helmet','Gloves']:
        alternatives.append({'name':slot.replace(' ','-')+'-ES-over-life','items':[item(slot,base,['LocalEnergyShieldPercent','LocalEnergyShield','LocalIncreasedEnergyShieldAndLife']+s)]})
alternatives += [
 {'name':'gloves-attack-speed','items':[item('Gloves','Vaal Gloves',['LocalEnergyShieldPercent','LocalEnergyShield',life,fire,chaos,'IncreasedAttackSpeed'])]},
 {'name':'gloves-melee-levels','items':[item('Gloves','Vaal Gloves',['LocalEnergyShieldPercent','LocalEnergyShield',life,fire,chaos,'GlobalIncreaseMeleeSkillGemLevel'])]},
 {'name':'gloves-flat-attack','items':[item('Gloves','Vaal Gloves',['LocalEnergyShield','PhysicalDamage',life,fire,chaos,'IncreasedAttackSpeed'])]},
 {'name':'body-spirit','items':[item('Body Armour','Sacramental Robe',['LocalEnergyShieldPercent','LocalEnergyShield','BaseSpirit',fire,cold,light])]},
]
# Resists/requirements are repaired through full legal replacements, never added.
repairs = {
 'helmet': [item('Belt','Linen Belt',[life,mana,'BeltIncreasedCharmDuration','Strength',chaos,fire]), item('Ring 1','Ruby Ring',[life,mana,'PhysicalDamage','Dexterity','ManaRegeneration',cold],'Neural')],
 'ring': [item('Gloves','Vaal Gloves',['LocalEnergyShieldPercent','LocalEnergyShield',life,fire,'Dexterity',chaos])],
 'gloves': [item('Belt','Linen Belt',[life,mana,'BeltIncreasedCharmDuration','Strength',chaos,fire])],
 'leech': [item('Ring 1','Ruby Ring',[life,mana,'PhysicalDamage','Dexterity','ManaRegeneration','LifeLeechPermyriad'],'Neural')],
}
final_parts = {
 'gloves-speed-levels': item('Gloves','Vaal Gloves',['LocalEnergyShieldPercent','LocalEnergyShield',life,fire,'IncreasedAttackSpeed','GlobalIncreaseMeleeSkillGemLevel']),
 'gloves-flat-speed-levels': item('Gloves','Vaal Gloves',['PhysicalDamage','LocalEnergyShield',life,fire,'IncreasedAttackSpeed','GlobalIncreaseMeleeSkillGemLevel']),
 'helmet-es-crit': item('Helmet','Kamasan Tiara',['LocalEnergyShieldPercent','LocalEnergyShield','LocalIncreasedEnergyShieldAndLife',fire,cold,'CriticalStrikeChance']),
 'ring2-lightning': item('Ring 2','Sapphire Ring',[life,mana,'PhysicalDamage',light,'ManaRegeneration',chaos],'Neural'),
 'amulet-crit': item('Amulet','Jade Amulet',[life,mana,'BaseSpirit','CriticalStrikeChance','GlobalIncreaseMeleeSkillGemLevel','ManaRegeneration'],'Neural'),
 'weapon1-darkness': item('Weapon 1','Spectral Kris',W+['LocalIncreasedAttackSpeed','MaximumDarkness','GlobalIncreaseMeleeSkillGemLevel']),
 'weapon2-shade': item('Weapon 2','Spectral Kris',W+['LocalIncreasedAttackSpeed','AdditionalShadeLimit','GlobalIncreaseMeleeSkillGemLevel']),
}
out = {'engineCommit':'3d6df1a6600976d50131baa5698e606f31e51db5','common':common,'weapons':weapons,'alternatives':alternatives,'repairs':repairs,'finalParts':final_parts,'notes':[
 'Maximum ordinary affix tiers and rolls; no claim that these are affordable or globally optimal.',
 'Only one catalyst on each ring and amulet: Neural, quality 20. Belts cannot take catalysts. Neural scales mana-tagged mods, not life or all stats.',
 'Sockets and anoint are copied as actual augments by the native experiment, not supplied as custom stats.',
 'Exact generated affixes retain IDs, spawn weights, ranges, groups and tags for independent validation.']}
if len(sys.argv)>3:
    tree = json.loads(pathlib.Path(sys.argv[3]).read_text())['nodes']
    adj = collections.defaultdict(set)
    for key,node in tree.items():
        for other in node.get('in',[])+node.get('out',[]):
            adj[key].add(str(other));adj[str(other)].add(key)
    def allowed(key):
        n=tree.get(key,{})
        # Mastery icons are decorative graph links in the official export. PoB
        # correctly forbids pathing through them; they are not travel passives.
        return bool(n) and not any(n.get(k) for k in ['ascendancyId','isAscendancyStart','unlockConstraint','variantRequirement','isKeystone','isMastery'])
    def path_to(nodes,target):
        queue=collections.deque(sorted(nodes)); prev={i:None for i in nodes}
        while queue:
            key=queue.popleft()
            if key==target:
                path=[]
                while key not in nodes: path.append(key);key=prev[key]
                return path[::-1]
            for other in sorted(adj[key]):
                if other not in prev and allowed(other):prev[other]=key;queue.append(other)
        raise ValueError(target)
    plans={}
    for ident in ['MM-01B','MM-02A']:
        root=ET.parse(pathlib.Path(__file__).parent/'results/v1.1/profiles/core'/f'{ident}.xml').getroot()
        nodes=set(root.find('Tree/Spec').get('nodes').split(',')); selected=[]
        # Two sockets, recovery and ES. Deterministic constrained ten-point plan.
        for goal in ['42747','22613','61027','1546','34233','36479']:
            p=path_to(nodes,goal)
            if len(selected)+len(p)<=10: selected+=p;nodes.update(p)
        # Fill using connected ES / resource / attack small passives only.
        while len(selected)<10:
            cand=[]
            for i,n in tree.items():
                if i in nodes or not allowed(i) or not any(j in nodes for j in adj[i]):continue
                stats=' '.join(n.get('stats',[]))
                if n.get('isNotable') or n.get('isJewelSocket'):continue
                weight=4 if 'maximum [EnergyShield' in stats else 3 if 'Mana Regeneration' in stats else 2 if '[Attack] Speed' in stats else 0
                if weight:cand.append((weight,i))
            assert cand,ident
            goal=sorted(cand,reverse=True)[0][1];selected.append(goal);nodes.add(goal)
        plans[ident]=[{'id':int(i),'name':tree[i].get('name'),'stats':tree[i].get('stats',[])} for i in selected]
    out['pointPlans']=plans
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('IDEAL12_DAGGER_FIXTURES',len(common),len(weapons),len(alternatives),len(out.get('pointPlans',{})))
