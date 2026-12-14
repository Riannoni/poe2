#!/usr/bin/env python3
import json,sys
from pathlib import Path
from collections import defaultdict,deque
out,final=map(Path,sys.argv[1:])
prepared=json.loads((out/'campaign-prepared.json').read_text())['results']
edges=json.loads((out/'tree-edges.json').read_text())['edges']
graph=defaultdict(set)
for a,b in edges:graph[a].add(b);graph[b].add(a)
finalrows=[]
for folder in ['out-final-daggers','out-final-swords-core']:
 finalrows+=json.loads((final/folder/'final-evidence-v12.json').read_text())['results']
def ordinary(rows):return {n['id'] for n in rows if not n.get('ascendancy') and n['type']!='ClassStart'}
def ascend(rows):return {n['id'] for n in rows if n.get('ascendancy') and n['type']!='AscendClassStart'}
def connected(nodes,roots):
 seen=set(roots);q=list(roots)
 while q:
  a=q.pop()
  for b in graph[a]&nodes-seen:seen.add(b);q.append(b)
 return nodes<=seen

def bridge(source,target,sourceLabel,targetLabel):
 a={n['id']:n for n in source['tree']};b={n['id']:n for n in target['tree']};catalog={**a,**b}
 x=ordinary(source['tree']);y=ordinary(target['tree']);roots={n['id'] for n in source['tree'] if n['type']=='ClassStart'}
 current=x.copy();seq=[];valid=True
 for _ in range(500):
  if current==y:break
  removable=[n for n in sorted(current-y,reverse=True) if connected((current-{n})|roots,roots)]
  if removable:
   n=removable[0];current.remove(n);seq.append({'action':'refund','id':n,'name':a[n]['name'],'allocatedOrdinaryAfter':len(current)})
  else:
   candidates=[n for n in sorted(y-current) if graph[n]&(current|roots)]
   if candidates and len(current)<len(y):
    n=candidates[0];current.add(n);seq.append({'action':'allocate','id':n,'name':b[n]['name'],'allocatedOrdinaryAfter':len(current)})
   else:valid=False;break
 valid=valid and current==y and all(s['allocatedOrdinaryAfter']<=len(y) for s in seq)
 def ns(ids,c):return [dict(id=i,name=c[i]['name'],type=c[i]['type'],stats=c[i].get('stats',[])) for i in sorted(ids)]
 ax,ay=ascend(source['tree']),ascend(target['tree'])
 attr=[{'id':i,'from':a[i]['name'],'to':b[i]['name']} for i in sorted(x&y) if a[i]['name'] in ['Strength','Dexterity','Intelligence'] and b[i]['name'] in ['Strength','Dexterity','Intelligence'] and a[i]['name']!=b[i]['name']]
 return {'id':source['id'],'from':sourceLabel,'to':targetLabel,'ordinaryFrom':len(x),'ordinaryTo':len(y),'refundCount':len(x-y),'allocateCount':len(y-x),'netNewPoints':len(y)-len(x),'refund':ns(x-y,a),'allocate':ns(y-x,b),'attributeChanges':attr,'ascendancyFrom':len(ax),'ascendancyTo':len(ay),'ascendancyRefund':ns(ax-ay,a),'ascendancyAllocate':ns(ay-ax,b),'connectivityCheckedSequence':seq,'sequenceValid':valid,'scope':'Every ordinary intermediate tree stays connected using actual pinned edges and within target ordinary budget. Intermediate gear/gem requirements are not asserted; prepare target equipment and attributes before combat. Ascendancy deltas are listed separately.'}
bridges=[]
for id in ['MM-01B','MM-02A','MM-03B','MM-06B','MM-07B']:
 source=next(r for r in prepared if r['id']==id and r['stage']=='M75');target=next(r for r in finalrows if r['id']==id and r['mode']=='practical90')
 bridges.append(bridge(source,target,'M75','practical90'))
 if id in ['MM-03B','MM-06B','MM-07B']:
  source=next(r for r in prepared if r['id']==id and r['stage']=='A1');target=next(r for r in prepared if r['id']==id and r['stage']=='A2')
  bridges.append(bridge(source,target,'A1','A2'))
for r in prepared:
 catalog={n['id']:n for n in r['tree']};pending=ordinary(r['tree']);used={n['id'] for n in r['tree'] if n['type']=='ClassStart'}
 preferred=[n['id'] for n in r['sourceTreeOrder'] if n['id'] in pending];preferred +=sorted(pending-set(preferred));order=[]
 while pending:
  choices=[n for n in preferred if n in pending and graph[n]&used]
  if not choices:raise ValueError(('disconnected route',r['id'],r['stage'],pending))
  n=choices[0];pending.remove(n);used.add(n);order.append({'point':len(order)+1,'id':n,'name':catalog[n]['name'],'stats':catalog[n].get('stats',[])})
 r['passiveOrder']=order
 for change in r['changes']:
  if change.get('type')=='early-path':
   old={n['id'] for n in r['sourceTreeOrder']};new=ordinary(r['tree']);change['removed']=sorted(old-new);change['added']=sorted(new-old)
(out/'campaign-prepared.json').write_text(json.dumps({'engineCommit':'3d6df1a6600976d50131baa5698e606f31e51db5','results':prepared,'errors':[]},ensure_ascii=False,indent=2)+'\n')
(out/'respec-bridges.json').write_text(json.dumps({'schemaVersion':1,'engineCommit':'3d6df1a6600976d50131baa5698e606f31e51db5','bridges':bridges},ensure_ascii=False,indent=2)+'\n')
for r in bridges:
 print(r['id'],r['from'],r['to'],'refund',r['refundCount'],'allocate',r['allocateCount'],'attributeChanges',len(r['attributeChanges']),'sequenceValid',r['sequenceValid'])
 print('REFUND_NOTABLES',[(n['id'],n['name']) for n in r['refund'] if n['type']=='Notable'])
 print('ADD_NOTABLES',[(n['id'],n['name']) for n in r['allocate'] if n['type']=='Notable'])
 print('ASC_REFUND',r['ascendancyRefund'],'ASC_ADD',r['ascendancyAllocate'])
assert all(r['sequenceValid'] for r in bridges)
