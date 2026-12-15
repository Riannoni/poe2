"""Cross-check each equipped rare against pinned PoB Data/ModItem.lua and Data/Bases."""
from pathlib import Path
import os,json,re,csv,xml.etree.ElementTree as ET
from prepare import slot
src=Path(os.environ['P'])/'Data'
tags={}
for fn in ['sword','ring','amulet','boots','body','gloves','belt','helmet']:
    raw=(src/'Bases'/(fn+'.lua')).read_text()
    for chunk in raw.split('itemBases[')[1:]:
        name=re.search(r'name = "([^"]+)"',chunk)[1]
        tags[name]=set(re.findall(r'(\w+) = true',re.search(r'tags = \{([^}]+)',chunk)[1]))
def norm(s):return re.sub(r'\{[^}]*\}','',s).strip()
def fits(text,template):
    ranges=[]
    def repl(x):
        lo,hi=map(float,x.groups());ranges.append((lo,hi))
        return '#'
    reduced=re.sub(r'\((-?[0-9.]+)-(-?[0-9.]+)\)',repl,template)
    match=re.fullmatch(re.escape(reduced).replace(r'\#',r'(-?[0-9.]+)'),text)
    return bool(match and all(a<=float(v)<=b for (a,b),v in zip(ranges,match.groups())))
def pool(base,level):
    for line in rawmods:
        r=re.search(r'\["([^"]+)"\] = \{ type = "(Prefix|Suffix)", affix = "[^"]*", (.*?)statOrder = .*?level = (\d+), group = "([^"]+)", weightKey = \{(.*?)\}, weightVal = \{(.*?)\}',line)
        if not r:continue
        aid,at,values,ilvl,group,keys,weights=r.groups()
        if int(ilvl)>level: continue
        keyval=zip(re.findall(r'"([^"]+)"',keys),map(int,re.findall(r'\d+',weights)))
        eligible=next((v for k,v in keyval if k in tags[base]),0)
        if eligible<=0:continue
        yield aid,at,ilvl,group,re.findall(r'"([^"]+)"',values)
rawmods=(src/'ModItem.lua').read_text().splitlines()
seen=set();rows=[];bad=[]
for f in sorted(Path('.').glob('MM-07B-*.xml')):
    xml=ET.parse(f).getroot()
    for where in ('Weapon 1','Weapon 2','Helmet','Gloves','Boots','Body Armour','Amulet','Ring 1','Ring 2','Belt'):
        it=slot(xml,where)
        raw=it.text.strip().splitlines()
        if raw[0]!='Rarity: RARE':continue
        base=raw[2]
        level=int(next(x.split(': ')[1] for x in raw if x.startswith('Item Level:')))
        n=next(i for i,v in enumerate(raw) if v.startswith('Implicits:'))
        lines=tuple(norm(v) for v in raw[n+1+int(raw[n].split(': ')[1]):])
        if (where,base,lines) in seen:continue
        seen.add((where,base,lines))
        candidates=list(pool(base,level));found=[]
        for line in lines:
            matches=[m for m in candidates if len(m[-1])==1 and fits(line,m[-1][0])]
            if not matches:
                bad.append((where,base,line));continue
            aid,at,ilvl,grp,values=max(matches,key=lambda m:(int(m[2]),m[0]))
            found.append((at,grp));rows.append((where,base,level,line,aid,at,ilvl,grp,values[0]))
        assert len(found)==len({g for t,g in found})
        assert all(sum(1 for t,g in found if t==k)<=3 for k in ('Prefix','Suffix'))
print('Rare layouts',len(seen),'ordinary affixes',len(rows),'unresolved',bad)
assert not bad
with open('gear.csv','w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['slot','base','itemLevel','actual','affixId','type','minItemLevel','group','nativeRange'])
    w.writerows(rows)
