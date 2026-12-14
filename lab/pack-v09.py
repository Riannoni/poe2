"""Pack revision 0.9 scenarios and recorded acceptance gates.

accepted is scenario eligibility, not a substitute for the final native XML audit.
"""
import base64,csv,hashlib,json,math,pathlib,sys,xml.etree.ElementTree as ET,zipfile,zlib
src=pathlib.Path(sys.argv[1])
dst=pathlib.Path(sys.argv[2]);dst.mkdir(parents=True,exist_ok=True)
groups={}
for prefix in ('transfer','adapt','payoff','donors'):
    groups[prefix]=[json.loads(p.read_text()) for p in sorted(src.glob(prefix+'-v09*.json'))]
    assert len(groups[prefix])==(1 if prefix=='donors' else 3),prefix
    assert not any(d['errors'] for d in groups[prefix]),prefix
rows={k:[r for d in ds for r in d['results']] for k,ds in groups.items()}
assert {k:len(v) for k,v in rows.items()}=={'transfer':374,'adapt':47,'payoff':53,'donors':5}
def acceptance(r):
    reasons=[]
    if r.get('valid') is not True: reasons.append('metrics_not_valid')
    case=r.get('case','')
    required=set()
    if case=='support-swap': required.update(('fit','compatible'))
    if case.startswith(('defence-','weapon-top-')): required.update(('fit','warnings'))
    if case=='viper-baseline' or case.startswith('donor-stoicism-'): required.add('fit')
    for key in ('fit','compatible'):
        if key in r:
            if r[key] is not True: reasons.append(key+'_not_passed')
        elif key in required: reasons.append(key+'_not_recorded')
    if 'warnings' in r:
        if not isinstance(r['warnings'],list): reasons.append('warnings_not_a_list')
        elif r['warnings']: reasons.append('item_warnings')
    elif 'warnings' in required: reasons.append('warnings_not_recorded')
    if r.get('error') or r.get('errors'): reasons.append('scenario_error')
    dps=r.get('metrics',{}).get('TotalDPS')
    if isinstance(dps,bool) or not isinstance(dps,(int,float)) or not math.isfinite(dps): reasons.append('missing_or_nonfinite_TotalDPS')
    return dict(accepted=not reasons,rejection_reason='; '.join(reasons))
for group in ('transfer','adapt','payoff'):
    for r in rows[group]: r.update(acceptance(r))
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
    viable=[r for r in rows['payoff'] if r['id']==id and r['case'].startswith('weapon-top-') and r['accepted']]
    if not viable: raise ValueError(f'No accepted G3 weapon scenario for {id}')
    best=max(viable,key=metric)
    es=lookup('adapt',id,'defence-es-85')
    ev=lookup('adapt',id,'defence-hybrid-85')
    summary.append(dict(id=id,baseline=metric(base),matched=metric(matched),matched_mana=metric(matched,'netNoLeech'),main_supports=' + '.join(matched['supports']),matched_q20=metric(lookup('transfer',id,'quality20')),viper=metric(lookup('payoff',id,'viper-baseline')),rage30=metric(lookup('transfer',id,'rage30')),intimidate=metric(lookup('transfer',id,'intimidate-window')),banner=metric(lookup('transfer',id,'banner-window')),top_case=best['case'],top_dps=metric(best),top_mana=metric(best,'netNoLeech'),top_80pct=metric(best)*.8,top_60pct=metric(best)*.6,base_phys=metric(base,'PhysicalMaximumHitTaken'),es_phys=metric(es,'PhysicalMaximumHitTaken'),es_pool=metric(es,'EnergyShield'),es_ehp=metric(es,'TotalEHP'),hybrid_ehp=metric(ev,'TotalEHP'),es_valid=es.get('accepted'),wither0=metric(lookup('adapt',id,'keystone-wither0')),wither10=metric(lookup('adapt',id,'keystone-wither10')),wither_valid=lookup('adapt',id,'keystone-wither10').get('accepted',''),top_accepted=best['accepted'],es_rejection_reason=es.get('rejection_reason',''),wither_rejection_reason=lookup('adapt',id,'keystone-wither10').get('rejection_reason','')))
export('summary.csv',summary)
def flatten(r):
    return dict(id=r['id'],case=r['case'],valid=r.get('valid',''),fit=r.get('fit',''),compatible=r.get('compatible',''),warnings=json.dumps(r['warnings'],ensure_ascii=False) if 'warnings' in r else '',accepted=r['accepted'],rejection_reason=r['rejection_reason'],file=r.get('file',''),supports=' + '.join(r.get('supports',[])),**r['metrics'])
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
