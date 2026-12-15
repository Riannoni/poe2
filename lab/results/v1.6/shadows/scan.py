"""Classify every active effect creating shades in the pinned game data."""
import csv
import re
import sys
from pathlib import Path
src=Path(sys.argv[1])/'src'
rows=[]
for f in sorted((src/'Data/Skills').glob('*.lua')):
    for chunk in re.split(r'^skills\["',f.read_text(),flags=re.M)[1:]:
        types=re.search(r'^\s*skillTypes = \{([^\n]*)\}',chunk,re.M)
        if not types or 'SkillType.CreatesShades]' not in types[1]:
            continue
        name=re.search(r'\bname = "([^"]+)',chunk)
        name=name[1] if name else 'Shadow Illusion (spawn)'
        tags=set(re.findall(r'SkillType\.(\w+)',types[1]))
        rows.append(dict(file=f.name,id=chunk.split('"')[0],name=name,
                         **{tag:int(tag in tags) for tag in ('Spell','Attack','Triggerable','Triggered','OngoingSkill')}))
assert len(rows)==12
assert not any(r['Spell'] and r['Triggerable'] and not r['Triggered'] and r['file'].startswith('act_') for r in rows)
path=Path(__file__).with_name('sources.csv')
with path.open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
