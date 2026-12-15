import csv,json,pathlib
def read(name):return json.loads(pathlib.Path(name+'.json').read_text())
d=read('defense')
for tag,lo,hi in [('MM-06B',7338,8339),('MM-03B',9500,10795)]:
    assert all(v['hit']==(hi if k=='inside' else lo) for k,v in d[tag].items())
a=read('audit')['results'][0]
assert a['status']=='pass' and not a['failed'] and not a['warnings']
assert abs(a['metrics']['TotalDPS']-read('snap')['utility']['states']['30']['sword']['TotalDPS'])<.01
rows=list(csv.DictReader(open('results.csv')))
assert len(rows)==32
for row in rows:
    if row['case']=='immune': assert float(row['casts'])==0 and float(row['onePct'])==0
    if row['case']=='reference' and row['sec']=='30':
        assert round(float(row['onePct']),2)==dict(utility=7.8,triple=4.13,conduit=.64)[row['tag']]
print('OK',len(rows),'scenarios, both auras rechecked and new XML reimported')
