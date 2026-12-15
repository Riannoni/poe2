import sys,json,xml.etree.ElementTree as ET
from pathlib import Path
w=Path(sys.argv[1])
rows=[]
for bid,targets in [('MM-01B',[9050,632,38541,'quick','mix','safe']),('MM-07B',[9050,49537,32549])]:
 for target in targets:
  t=ET.parse(w/(bid+'-jewel.xml'))
  spec=t.find('Tree/Spec')
  n=spec.get('nodes').split(',')
  new=str(target) if isinstance(target,int) else '42747'
  assert new not in n and '33866' in n
  spec.set('nodes',','.join(new if x=='33866' else x for x in n))
  if new=='42747':
   donor=ET.parse(w/(bid+'-'+target+'.xml'))
   s=donor.find('Tree/Spec/Sockets/Socket')
   item=donor.find('Items/Item[@id="'+s.get('itemId')+'"]')
   idx=str(max(int(x.get('id')) for x in t.findall('Items/Item'))+1)
   item.set('id',idx);s.set('itemId',idx);s.set('nodeId',new)
   spec.find('Sockets').append(s)
   t.find('Items').insert(0,item)
  f=f'{bid}-swap{target}.xml'
  t.write(w/f,encoding='utf-8')
  rows.append(dict(id=bid,case='swap'+str(target),file=f))
(w/'swaps.json').write_text(json.dumps(rows,indent=2))
