"""Bake guide routes from the campaign .build plans and PoB's 1_0 tree data.
Run with R=path/to/poe2 P=path/to/PoB/src python3 tree.py > tree.json
"""
import json, math, os, re, sys
from pathlib import Path

root = Path(os.environ.get("R", "."))
sys.path.insert(0,str(root/"lab"))
from jewel_endgame import variant
tree = (Path(os.environ["P"])/"TreeData/1_0/tree.lua").read_text(encoding="utf-8")
plan = root/"builds/witch"
heroes = json.loads(re.search(r'^const data=(.+);$', (plan/"index.html").read_text(encoding="utf-8"),re.M)[1])

def section(start, end):
    return tree.split("\n\t"+start+"={",1)[1].split("\n\t"+end+"={",1)[0]

def entries(table):
    return {int(i):body for i,body in re.findall(r'^\t\t\[(\d+)\]=\{\n(.*?)^\t\t\}',table,re.M|re.S)}

def field(block, name):
    return re.search(r'^\t\t\t'+name+r'=([^,\n]+)',block,re.M)[1].strip('"')

def numbered(data):
    return {int(i)-1:float(x) for i,x in re.findall(r'\[(\d+)\]=([-\d.eE+]+)',data)}

const = section('constants','ddsCoords')
radii = numbered(const.split("orbitRadii={")[1].split("}")[0])
angles = {int(i)-1:numbered(body) for i,body in re.findall(
    r'^\t\t\t\[(\d+)\]=\{\n(.*?)^\t\t\t\}',const.split('orbitAnglesByOrbit={')[1],re.M|re.S)}
groups = entries(section('groups','jewelSlots'))
nodes = entries(section('nodes','spriteCoords'))
connections = {tuple(sorted((i,int(j)))) for i,body in nodes.items() for j in re.findall(
    r'^\t\t\t\t\tid=(\d+)',body,re.M)}

def node_position(block):
    group = groups[int(field(block, "group"))]
    o = int(field(block, "orbit"))
    angle = angles[o][int(field(block, "orbitIndex"))]
    x = float(field(group, "x")) + radii[o]*math.sin(angle)
    y = float(field(group, "y")) - radii[o]*math.cos(angle)
    major = int(bool(re.search(r'^\t\t\t(?:isNotable|isKeystone|isJewelSocket)=true',block,re.M)))
    return [round(x),round(y),major]

def route(hero, alternate=False):
    data = json.loads((plan/hero["file"]).read_text(encoding="utf-8"))
    ordinary = [p for p in data['passives'] if p['additional_text'].startswith('Шаг ')]
    steps = hero['late' if alternate else 'steps']
    assert len(ordinary) == len(steps) == len(data['passives']) - 8
    order = {step["id"]:i for i,step in enumerate(steps,1)}
    assert len(order)==len(steps)
    xy=[]
    for i,(p,step) in enumerate(zip(ordinary,steps),1):
        block=nodes[step["id"]]
        assert step['n']==i
        if not alternate:
            assert field(block,'stringId')==p['id'], (i,p['id'],field(block,'stringId'))
            assert p['additional_text'].splitlines()[0] == f"Шаг {i} · {step['name']}"
        parent=step['from']
        if i!=1:
            assert 0<parent<i and tuple(sorted((steps[parent-1]['id'],step['id']))) in connections, (hero['file'],step)
        else:
            assert parent==0
        xy.append(node_position(block))
    edges = sorted([sorted((order[a],order[b])) for a,b in connections if a in order and b in order])
    assert len(set((x,y) for x,y,_ in xy)) == len(steps)
    return dict(nodes=xy,edges=edges)

out={}
variants={}
for hero in heroes.values():
    key=hero["name"].split(' · ')[0]
    graph=route(hero)
    altplan = variant(key,hero,json.loads((plan/hero['file']).read_bytes()))
    if altplan:
        build, steps = altplan
        for i,s in enumerate(steps,1):
            assert field(nodes[s['id']],'stringId')==build['passives'][i-1]['id']
            if i!=1:
                assert 0<s['from']<i and tuple(sorted([steps[s['from']-1]['id'],s['id']])) in connections, (key,i,s)
        index = {s['id']:s['n'] for s in steps}
        assert len(index)==len(steps)
        variants[key] = dict(nodes=[node_position(nodes[s['id']]) for s in steps],
                             edges=sorted(sorted((index[a],index[b])) for a,b in connections if a in index and b in index))
    out[key]=next((old for old,existing in out.items() if existing==graph),graph)
    if 'late' in hero:
        alt=route(hero,True)
        assert {s['id'] for s in hero['late']} == {s['id'] for s in hero['steps']}
        assert sorted(alt['nodes'])==sorted(graph['nodes'])
    print(key,len(graph['nodes']),len(graph['edges']),sum(p[2] for p in graph['nodes']),'significant nodes',file=sys.stderr)
assert set(out)=={'01','02','03','04','05','06','06R'}
out['maps']=variants
print(json.dumps(out,separators=(',',':')))
