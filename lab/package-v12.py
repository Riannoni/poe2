#!/usr/bin/env python3
"""Package recovered, independently checked v1.2 profiles without changing XML.

Usage: python lab/package-v12.py RECOVERY_DIRECTORY
RECOVERY_DIRECTORY contains recovered/{daggers,swords-core,swords-recovery}
and fresh-summary.json. The latter is evidence from the separate native rerun.
"""
import argparse
import base64
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'lab/results/v1.2'
ENGINE = '3d6df1a6600976d50131baa5698e606f31e51db5'
GROUPS = {'daggers': 8, 'swords-core': 9, 'swords-recovery': 6}
METRICS = ['TotalDPS', 'EnergyShield', 'Life', 'Mana', 'PhysicalMaximumHitTaken',
           'FireMaximumHitTaken', 'ColdMaximumHitTaken', 'LightningMaximumHitTaken',
           'HitChance', 'ManaRegenRecovery', 'ManaPerSecondCost', 'Spirit', 'SpiritUnreserved',
           'FireResist', 'ColdResist', 'LightningResist', 'ChaosResist', 'netNoLeech']

def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def dump(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')

def clean(value):
    if isinstance(value, dict): return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list): return [clean(v) for v in value]
    if isinstance(value, str):
        value = re.sub(r'/home/[^/]+/projects/poe2-ideal-[^/\s]+(?:/|$)', 'recovered/', value)
        value = re.sub(r'/home/[^/]+/projects/[^/\s]+(?:/|$)', 'source/', value)
    return value

def close(a, b):
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-5)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('recovery', type=Path)
    args = ap.parse_args(); source = args.recovery / 'recovered'
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / 'profiles').mkdir(exist_ok=True)
    profile_index, codes, rows, audit_summary, records = [], {}, [], [], []
    with zipfile.ZipFile(DEST/'native-evidence.zip','w',zipfile.ZIP_DEFLATED,9) as rawzip:
        for group, expected_count in GROUPS.items():
            folder = source/group
            audit = load(folder/'final-audit.json')
            evidence = load(folder/'final-evidence-v12.json')
            prepared = load(folder/'prepared-v12.json')
            manifest = load(folder/'sha256.json')
            if 'profiles' in manifest:
                hashes = {x['file']:x['sha256'] for x in manifest['profiles']}
            else:
                hashes = manifest
            assert audit['engineCommit']==evidence['engineCommit']==ENGINE
            assert audit['status']=='pass' and not audit['errors'] and not evidence['errors'] and not prepared['errors']
            assert len(audit['results'])==len(evidence['results'])==expected_count
            audits = {x['id']:x for x in audit['results']}
            preparations = {(x['id'],x['mode']):x for x in prepared['results']}
            for record in evidence['results']:
                bid, mode = record['id'],record['mode']; key=f'{bid}/{mode}'; name=f'{bid}-{mode}.xml'
                entry = audits[key]; pre = preparations[(bid,mode)]
                assert entry['status']=='pass' and entry['failed']==0 and entry['warnings']==0
                assert pre['resourceStress']['valid']
                raw=(folder/name).read_bytes(); sha=hashlib.sha256(raw).hexdigest()
                expected_hash=hashes[name]
                if isinstance(expected_hash,dict): expected_hash=expected_hash['sha256']
                assert sha==expected_hash, f'SHA mismatch {name}'
                xml=ET.fromstring(raw); assert xml.tag=='PathOfBuilding2'
                saved={x.get('stat'):float(x.get('value')) for x in xml.findall('./Build/PlayerStat')}
                metrics=record['baseline']['metrics']
                for metric in METRICS:
                    assert close(metrics[metric], entry['metrics'][metric]),f'{key} audit/evidence {metric}'
                    if metric in saved: assert close(metrics[metric],saved[metric]),f'{key} XML {metric}'
                for name_res in ['FireResist','ColdResist','LightningResist','ChaosResist']:
                    assert metrics[name_res]>=75
                assert metrics['HitChance']>=99 and metrics['SpiritUnreserved']>=0
                globals_seen=[]
                for skill in record['skills']:
                    if skill['enabled']:
                        for gem in skill['gems'][1:]:
                            if gem['enabled'] and gem['name'].split()[0] in ['Clarity','Vitality','Herbalism','Cannibalism']:
                                globals_seen.append(gem['name'])
                assert len(globals_seen)==len(set(globals_seen)),f'{key}: duplicate persistent global support'
                (DEST/'profiles'/name).write_bytes(raw)
                code=base64.urlsafe_b64encode(zlib.compress(raw,9)).decode()
                assert zlib.decompress(base64.urlsafe_b64decode(code))==raw
                codes[key]=code
                index={'id':bid,'mode':mode,'file':'profiles/'+name,'sha256':sha,'bytes':len(raw),
                       'level':record['level'],'points':record['points'],'mainSkill':record['main'],
                       'className':entry['character']['className'],'ascendancy':entry['character']['ascendClassName']}
                profile_index.append(index)
                rows.append({'id':bid,'mode':mode,'level':record['level'],'ordinaryPoints':record['points']['ordinary'],
                             'ascendancyPoints':record['points']['asc'],'mainSkill':record['main'],
                             **{k:metrics[k] for k in METRICS},
                             'panelNetMana':pre['resourceStress']['netAfterUtility']})
                records.append({'index':index,'evidence':record,'prepared':pre})
            audit_summary.append({'group':group,'profiles':expected_count,'failed':0,'warnings':0,'status':'pass'})
            for file in sorted(folder.glob('*.json')):
                rawzip.writestr(group+'/'+file.name,json.dumps(clean(load(file)),ensure_ascii=False,allow_nan=False))
    assert len(profile_index)==23 and len(codes)==23
    fresh=clean(load(args.recovery/'fresh-summary.json'))
    assert fresh['summary.json']['status']=='pass' and fresh['summary.json']['count']==23
    for group in fresh['summary.json']['groups']:
        assert group['runnerExitCode']==group['validatorExitCode']==group['failed']==group['warnings']==0
        assert group['sourceXmlUnchanged'] and not group['metricDifferences']
    fresh['engineCommit']=ENGINE
    fresh['checkedAt']='2026-12-15T02:06:00+07:00'
    fresh['scope']='Fresh native PoB import and save/reload; no client or market validation.'
    dump(DEST/'fresh-validation.json',fresh)
    dump(DEST/'profile-index.json',profile_index)
    dump(DEST/'pob-codes.json',codes)
    dump(DEST/'audit-summary.json',{'engineCommit':ENGINE,'profiles':23,'failed':0,'warnings':0,
          'persistentGlobalSupportDuplicates':0,'groups':audit_summary,'scope':fresh['scope']})
    with (DEST/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    with zipfile.ZipFile(DEST/'verified-profiles.zip','w',zipfile.ZIP_DEFLATED,9) as z:
        for index in profile_index: z.write(DEST/index['file'],index['file'])
        for name in ['pob-codes.json','profile-index.json','summary.csv','audit-summary.json','fresh-validation.json']:
            z.write(DEST/name,name)
        z.writestr('IMPORT.txt','PoE 2 / Path of Building 2 v0.26.0. Import an XML, or paste its code from pob-codes.json.\n'
                   'practical90 is a level-90 target with good rares, not a quoted budget starter.\n'
                   'campaign100 means level 100 without Grand Expedition rewards, not campaign levelling.\n'
                   'ideal100/recovery100 require the completed Grand Expedition rewards.\n'
                   'Do not combine DPS from one variant with defences from another.\n')
    shutil.copyfile(source/'source/research-base-v12.zip',DEST/'optimization-research.zip')
    shutil.copyfile(source/'source/sword-finalize-provenance-v1.2.json',DEST/'sword-optimization-provenance.json')
    dump(DEST/'sword-optimization-provenance.json',clean(load(DEST/'sword-optimization-provenance.json')))
    for file in (args.recovery/'lab').iterdir():
        if file.suffix in ['.py','.lua','.sh']: shutil.copyfile(file,ROOT/'lab'/file.name)
    dump(args.recovery/'records.json',records)
    paths=sorted(p for p in DEST.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    (DEST/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(DEST)}\n' for p in paths))
    print(json.dumps({'packaged':len(profile_index),'failed':0,'warnings':0,'encodedRoundtrips':23,'destination':str(DEST)}))

if __name__=='__main__': main()
