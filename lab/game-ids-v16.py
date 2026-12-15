"""Extract only used game identifiers from the pinned PoB checkout."""
from pathlib import Path
import zlib,base64,json,re,xml.etree.ElementTree as ET,subprocess,sys
pin='3d6df1a6600976d50131baa5698e606f31e51db5'
p=Path(sys.argv[1]).resolve()
assert subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()==pin
def get(path):
    return subprocess.check_output(['git','-C',str(p),'show','HEAD:src/'+path]).decode()
tree=get('TreeData/1_0/tree.lua')
nodes={}
for block in re.findall(r'^\t\t\[(\d+)\]=\{\n(.*?)^\t\t\}[,]?\s*$',tree,re.S|re.M):
    i,body=block
    name=re.search(r'stringId="([^"]+)"',body)
    if name and f'skill={i}' in body:nodes[i]=name[1]
gems={}
for key,entry in re.findall(r'^\t\["([^"]+)"\] = \{\n(.*?)^\t\},?',get('Data/Gems.lua'),re.M|re.S):
    target=re.search(r'gameId = "([^"]+)"',entry)
    if not target:continue
    values={'id':target[1],'meta':'meta = true' in entry}
    gems[target[1]]=values  # canonical gameId is also the XML gemId in this dataset
slots={name:[dest,int(number)] for name,dest,number in re.findall(r'\["([^"]+)"\] = \{ id = "([^"]+)", slot_x = (\d+) \}',get('Data/InventorySlots.lua'))}
d=json.loads(Path('web/base-v15.json').read_text())
ng=set();nn=set()
def observe(x):
    for group in x.findall('Skills/SkillSet/Skill'):
        if group.get('source') or group.get('enabled')=='false':continue
        for g in group.findall('Gem'):
            if g.get('enabled')!='false':ng.add(g.get('gemId'))
for b in d['builds']:
    for v in b['variants']+b['campaignProfiles']:
        x=ET.fromstring(zlib.decompress(base64.urlsafe_b64decode(v['code']+'===')))
        observe(x)
        nn.update(str(n['id']) for n in v['tree']['nodes'] if n['type'] not in ('ClassStart','AscendClassStart'))
for f in Path('lab/results/v1.6').rglob('*.xml'):observe(ET.parse(f))
print('missing',ng-gems.keys(),nn-nodes.keys())
print('meta',[i for i in ng if gems.get(i,{}).get('meta')],len(nn),len(ng))
assert not (ng-gems.keys() or nn-nodes.keys())
data={'engine':pin,'gems':{k:gems[k] for k in ng},'passives':{k:nodes[k] for k in nn},'slots':slots}
Path('lab/game-ids-v16.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n')