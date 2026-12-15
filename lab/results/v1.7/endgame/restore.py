from pathlib import Path
import json,sys
which=sys.argv[1]
src=Path(which+'.json')
records=json.load(src.open())
assert len(records)=={'inputs':6,'adjustments':9,'endpoints':4}[which]
for row in records:
    p=Path(Path(row['path']).name)
    p.write_text(p.read_text().replace('Gained  +1 Charm Slot','Gained\n\t+1 Charm Slot'))
    key='questAct 2Valley of the TitansMedallion'
    row['expected']['config'][key]='30% increased Charm Charges Gained\n\t+1 Charm Slot'
json.dump(records,src.open('w'))
