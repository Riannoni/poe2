"""Pack revision 0.9 native PoB results; preserve independent scenarios."""
import base64,csv,hashlib,json,pathlib,sys,xml.etree.ElementTree as ET,zipfile,zlib
src=pathlib.Path(sys.argv[1])
dst=pathlib.Path(sys.argv[2]);dst.mkdir(parents=True,exist_ok=True)
groups={}
for prefix in ('transfer','adapt','payoff','donors'):
    groups[prefix]=[json.loads(p.read_text()) for p in sorted(src.glob(prefix+'-v09*.json'))]
    assert len(groups[prefix])==(1 if prefix=='donors' else 3),prefix
    assert not any(d['errors'] for d in groups[prefix]),prefix
rows={k:[r for d in ds for r in d['results']] for k,ds in groups.items()}
assert {k:len(v) for k,v in rows.items()}=={'transfer':374,'adapt':47,'payoff':53,'donors':5}
ids=['MM-01B','MM-02A','MM-03A','MM-03B','MM-06B','MM-07A','MM-07B']
def lookup(group,id,case):
    return next((r for r in rows[group] if r['id']==id and r['case']==case),{})
def metric(r,k='TotalDPS'):
    return r.get('metrics',{}).get(k,'')
def export(name,records):
    assert records
    with (dst/name).open('w',newline='',encoding='utf-8-sig') as f:
        fields=list(dict.fromkeys(k for r in records for k in r))
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(records)
summary=[]
for id in ids:
    base=lookup('transfer',id,'baseline')
    matched=lookup('transfer',id,'matched-best')
    viable=[r for r in rows['payoff'] if r['id']==id and r['case'].startswith('weapon-top-') and r.get('valid') and not r.get('warnings')]
    best=max(viable,key=metric)
    es=lookup('adapt',id,'defence-es-85')
    ev=lookup('adapt',id,'defence-hybrid-85')
    summary.append(dict(id=id,baseline=metric(base),matched=metric(matched),matched_mana=metric(matched,'netNoLeech'),main_supports=' + '.join(matched['supports']),matched_q20=metric(lookup('transfer',id,'quality20')),viper=metric(lookup('payoff',id,'viper-baseline')),rage30=metric(lookup('transfer',id,'rage30')),intimidate=metric(lookup('transfer',id,'intimidate-window')),banner=metric(lookup('transfer',id,'banner-window')),top_case=best['case'],top_dps=metric(best),top_mana=metric(best,'netNoLeech'),top_80pct=metric(best)*.8,top_60pct=metric(best)*.6,base_phys=metric(base,'PhysicalMaximumHitTaken'),es_phys=metric(es,'PhysicalMaximumHitTaken'),es_pool=metric(es,'EnergyShield'),es_ehp=metric(es,'TotalEHP'),hybrid_ehp=metric(ev,'TotalEHP'),es_valid=es.get('valid'),wither0=metric(lookup('adapt',id,'keystone-wither0')),wither10=metric(lookup('adapt',id,'keystone-wither10')),wither_valid=lookup('adapt',id,'keystone-wither10').get('valid','')))
export('summary.csv',summary)
def flatten(r):
    return dict(id=r['id'],case=r['case'],valid=r.get('valid',''),file=r.get('file',''),supports=' + '.join(r.get('supports',[])),**r['metrics'])
for k in ('transfer','adapt','payoff'):
    export(k+'.csv',[flatten(r) for r in rows[k]])
donors=[];actions=[]
for r in rows['donors']:
    donors.append(dict(id=r['id'],level=r['level'],asc=r['asc'],valid=r['valid'],ordinary_union=r['points']['ordinary'],asc_points=r['points']['asc'],source=(src/(r['id']+'.source')).read_text().strip(),**r['base']))
    for skill,variants in r['skills'].items():
        for v in variants:
            actions.append(dict(v['metrics'],id=r['id'],skill=skill,effect=v.get('effect'),label=v.get('label')))
export('donors.csv',donors);export('donor-actions.csv',actions)
xmls=sorted(src.glob('*.xml'))
codes={}
for p in xmls:
    data=p.read_bytes()
    ET.fromstring(data)
    if p.name.startswith('V09-'):
        code=base64.urlsafe_b64encode(zlib.compress(data,9)).decode().rstrip('=')
        assert zlib.decompress(base64.urlsafe_b64decode(code+'='*(-len(code)%4)))==data
        codes[p.stem]=code
(dst/'pob-codes.json').write_text(json.dumps(codes,indent=2)+'\n')
files=sorted(p for p in src.iterdir() if p.suffix in ('.xml','.json','.source','.txt','.log'))
with zipfile.ZipFile(dst/'native-results.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files:
        if p.suffix=='.log':
            b=p.read_text(errors='replace')
            b=b.replace(str(src.resolve()),'/out').replace(str(pathlib.Path.cwd()),'/lab')
            z.writestr(p.name,b)
        else:z.write(p,p.name)
with zipfile.ZipFile(dst/'native-results.zip') as z:assert z.testzip() is None
print('PACK09', {k:len(v) for k,v in rows.items()},'XML',len(xmls),'candidate-codes',len(codes),'archive-files',len(files),'donor-actions',len(actions))
for r in summary:print(r['id'],round(r['top_dps']),round(r['top_mana'],1),round(r['es_phys']),round(r['es_ehp']))
