#!/usr/bin/env python3
"""Build explicit, range-checked ordinary affix fixtures from pinned PoB data.
Usage: python3 lab/gear-v03.py /path/to/PoB OUTPUT_JSON
Not a trade price model; tier caps are controlled sensitivity cases.
"""
import json, pathlib, re, sys, subprocess
P=pathlib.Path(sys.argv[1])
assert subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()=='3d6df1a6600976d50131baa5698e606f31e51db5'
D=P/'src/Data'
bases={}
for f in (D/'Bases').glob('*.lua'):
    for block in re.findall(r'itemBases\[.*?\] = \{(.*?)\n\}',f.read_text(),re.S):
        n=re.search(r'name = "([^"]+)"',block)
        tags=re.search(r'tags = \{(.*?)\}',block)
        if n and tags:
            imp=re.search(r'\bimplicit = "([^"]*)"',block)
            bases[n[1]]={'tags':re.findall(r'(\w+) = true',tags[1]),'implicit':imp[1].split('\\n') if imp else []}
mods=[]
for line in (D/'ModItem.lua').read_text().splitlines():
    m=re.match(r'\s*\["([^"]+)"\] = \{ type = "(Prefix|Suffix)", affix = ".*?", (.*?)statOrder.*?level = (\d+), group = "(.*?)", weightKey = \{(.*?)\}, weightVal = \{(.*?)\}',line)
    if not m: continue
    id,kind,lines,level,group,keys,weights=m.groups()
    keys=re.findall(r'"([^"]+)"',keys)
    weights=list(map(int,re.findall(r'\d+',weights)))
    if len(keys)!=len(weights):continue
    mods.append(dict(id=id,kind=kind,templates=re.findall(r'"([^"]+)"',lines),level=int(level),group=group,weights=list(zip(keys,weights))))
def roll(s):
    return re.sub(r'\((\d+)-(\d+)\)',lambda m:str((int(m[1])+int(m[2]))//2),s)
def weight(mod,base):
    # GGG spawn weights are ordered; first matching tag wins. Exclude special genesis-only pools.
    for key,w in mod['weights']:
        if key in bases[base]['tags']:
            return w if not key.startswith('genesis_tree_') else 0
    return 0
def item(slot,base,groups,cap):
    selected=[]
    for group in groups:
        candidates=[m for m in mods if m['group']==group and m['level']<=cap and weight(m,base)>0]
        if not candidates:raise ValueError((slot,base,group,cap))
        mod=max(candidates,key=lambda x:(x['level'],x['id']))
        selected.append({**mod,'rolls':[roll(s) for s in mod['templates']],'spawnWeight':weight(mod,base)})
    assert len({m['group'] for m in selected})==len(selected)
    assert all(sum(m['kind']==k for m in selected)<=3 for k in ('Prefix','Suffix'))
    implicit=[roll(s) for s in bases[base]['implicit']]
    raw='\n'.join(['Rarity: RARE','Lab '+slot,base,'Item Level: 85','Quality: 0',f'Implicits: {len(implicit)}',*implicit,*[x for m in selected for x in m['rolls']]])
    return dict(slot=slot,base=base,ilvl=85,implicit=implicit,affixes=selected,raw=raw)
def profile(weapon,cap):
    add=lambda slot,base,groups:item(slot,base,groups,cap)
    w=['LocalPhysicalDamagePercent','LocalPhysicalDamage','LocalIncreasedPhysicalDamagePercentAndAccuracyRating','LocalIncreasedAttackSpeed','LocalCriticalStrikeChance']
    g=[add('Weapon 1','Honed Dagger' if weapon=='dagger' else 'Lithe Blade',w)]
    if weapon=='dagger':g.append(add('Weapon 2','Honed Dagger',w))
    life='IncreasedLife';mana='IncreasedMana'; fire='FireResistance';cold='ColdResistance';light='LightningResistance';chaos='ChaosResistance'
    for i,(slot,base) in enumerate(zip(['Body Armour','Helmet','Gloves','Boots'],['Assassin Garb','Soaring Mask','Vaal Wraps','Quickslip Shoes'])):
        # Valid local hybrid % + life or flat hybrid by slot. Movement is a prefix.
        # On non-body armour, pure hybrid percent may have slot-specific tiers; exact spawn check handles that.
        pref=['LocalEvasionAndEnergyShield',life]
        if i==3:pref+=['MovementVelocity']
        elif i==0:pref+=['LocalIncreasedEvasionAndEnergyShieldAndBase']
        else:pref+=['LocalBaseEvasionRatingAndEnergyShield']
        suf=[fire,cold,light] if i<2 else ([fire,light,chaos] if i==2 else [cold,light,chaos])
        g.append(add(slot,base,pref+suf))
    g += [
        add('Ring 1','Ruby Ring',[life,mana,'Dexterity','Intelligence','ManaRegeneration']),
        add('Ring 2','Sapphire Ring',[life,mana,'Dexterity','Intelligence',chaos]),
        add('Amulet','Jade Amulet',[life,mana,'Strength','Dexterity','Intelligence']),
        add('Belt','Linen Belt',[life,mana,'Strength',chaos,light]),
    ]
    return g
out={'engineCommit':'3d6df1a6600976d50131baa5698e606f31e51db5','notes':'Affix tiers by required ilvl cap (base ilvl fixed 85), midpoint rolls, zero quality, ordinary spawn weight and <=3 prefixes/suffixes, not market-price tiers. No special crafting or rune modifiers.','profiles':[]}
for tier,cap in [('G1',58),('G2',70),('G3',85)]:
    for weapon in ['dagger','sword']:
        out['profiles'].append(dict(tier=tier,cap=cap,weapon=weapon,items=profile(weapon,cap)))
pathlib.Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+'\n')
print('GEAR_OK',len(out['profiles']),sum(len(p['items']) for p in out['profiles']))
