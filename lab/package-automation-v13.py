#!/usr/bin/env python3
"""Package the seven selected, independently audited v1.3 alternatives."""
import base64
import csv
import gzip
import hashlib
import json
import shutil
import sys
import tarfile
import zlib
from pathlib import Path

out, package = map(Path, sys.argv[1:3])
target = package / 'lab/results/v1.3'
profiles = target / 'profiles'
profiles.mkdir(parents=True, exist_ok=True)
engine = '3d6df1a6600976d50131baa5698e606f31e51db5'
selected = json.loads((out / 'selected-automation-v13.json').read_text())['selected']
audit = json.loads((out / 'selected-audit-v13.json').read_text())
evidence = json.loads((out / 'selected-evidence-v13.json').read_text())
sweep = json.loads((out / 'automation-transfer-v13-progress.json').read_text())
assert audit['status'] == 'pass' and not audit['errors']
assert len(audit['results']) == len(selected) == len(evidence['results']) == 7
assert not evidence['errors'] and len(sweep['results']) == 50 and not sweep['errors']
audits = {row['id']: row for row in audit['results']}
fresh = {(row['id'], row['mode']): row for row in evidence['results']}
additions, codes, comparisons = [], {}, []

for row in selected:
    build, mode, base = row['id'], row['newProfileId'], row['baseProfile']
    proof = audits[build + '/' + mode]
    assert proof['status'] == 'pass' and proof['failed'] == 0 and not proof['warnings']
    native = fresh[build, mode]
    metrics = {k: v for k, v in native['metrics'].items() if isinstance(v, (int, float, str, bool))}
    for key in ['TotalDPS', 'EnergyShield', 'Life', 'PhysicalMaximumHitTaken', 'SpiritUnreserved']:
        assert abs(metrics[key] - proof['metrics'][key]) < 1e-6
    filename = build + '-' + mode + '.xml'
    xml = (out / filename).read_bytes()
    (profiles / filename).write_bytes(xml)
    code = base64.urlsafe_b64encode(zlib.compress(xml, 9)).decode().rstrip('=')
    codes[build + '/' + mode] = code
    automatic = mode.endswith('-auto')
    main_buttons = len(row['resourceStress']['boundActions']) + (0 if automatic else 1)
    summary = (
        '«Отчаяние» применяется автоматически в области «Богохульства». Цена: здоровье на нагруднике заменено на Дух; защита и восстановление изменяются.'
        if automatic else
        'Ручное «Отчаяние»: одна дополнительная кнопка. Защита основы сохранена; прирост компонента после учёта времени произнесения указан отдельно.'
    )
    if row['changes']:
        summary += ' Убрано Jagged Edge: его дополнительный вклад impale не входит в показанный прирост Shadow Assault.'
    addition = {
        'buildId': build, 'baseProfile': base, 'stageBaseProfile': base,
        'newProfileId': mode,
        'label': 'Автоматическое «Отчаяние»' if automatic else 'Ручное «Отчаяние»',
        'xmlPath': 'lab/results/v1.3/profiles/' + filename,
        'code': code, 'metrics': metrics,
        'netAfterUtility': row['resourceStress']['netAfterUtility'],
        'skills': native['skills'], 'items': native['items'], 'tree': native['tree'],
        'notes': row['notesRU'], 'summary': summary,
        'automation': {
            'mode': 'aura' if automatic else 'manual',
            'mainPanelButtons': main_buttons, 'curse': 'Despair',
            'additionalManualButtons': 0 if automatic else 1,
            'requiresAuraRange': automatic,
            'nativeAura': row['curse']['isAura'],
            'triggeredBy': row['curse'].get('triggeredBy'),
        },
        'recommendedForStage': not automatic and not (build == 'MM-02A' and base == 'ideal100'),
        'manualSteadyComponentRatio': row['manualSteadyComponentRatio'] if not automatic else None,
        'manualRefreshPeriod': row['manualRefreshPeriod'] if not automatic else None,
        'manualCastFraction': row['manualCastFraction'] if not automatic else None,
        'damageRatio': row['damageRatio'], 'physicalMaxHitRatio': row['physicalMaxHitRatio'],
        'before': row['before'], 'resourceStress': row['resourceStress'],
        'curse': row['curse'], 'changes': row['changes'], 'bodyPrefix': row.get('bodyPrefix'),
        'nativeProof': {
            'engineCommit': engine, 'status': proof['status'],
            'failed': proof['failed'], 'warnings': proof['warnings'],
            'sha256': hashlib.sha256(xml).hexdigest(),
            'independentReimport': True, 'afterFinalRussianNotes': True,
            'auditFile': 'lab/results/v1.3/selected-audit-v13.json.gz',
            'scope': 'Один компонент Shadow Assault; не суммарный урон полной ротации.',
        },
    }
    additions.append(addition)
    comparisons.append({
        'buildId': build, 'profile': mode, 'baseProfile': base,
        'componentDpsBefore': row['before']['TotalDPS'], 'componentDpsAfter': metrics['TotalDPS'],
        'componentRatio': row['damageRatio'],
        'castAdjustedComponentRatio': addition['manualSteadyComponentRatio'],
        'energyShield': metrics['EnergyShield'], 'physicalMaxHit': metrics['PhysicalMaximumHitTaken'],
        'physicalMaxHitRatio': row['physicalMaxHitRatio'], 'life': metrics['Life'],
        'freeSpirit': metrics['SpiritUnreserved'],
        'netAfterUtility': row['resourceStress']['netAfterUtility'],
        'mainPanelButtons': main_buttons, 'freshAudit': 'pass',
    })

def write_json(name, data):
    (target / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

write_json('website-overlay.json', {
    'schemaVersion': 1, 'engineCommit': engine, 'nativeModel': 'stock-pinned-v0.26',
    'scope': 'Семь проверенных дополнений к v1.2. Значения урона относятся к компоненту Shadow Assault.',
    'additions': additions,
})
write_json('pob-codes.json', codes)
write_json('selected-comparison-v13.json', comparisons)
with (target / 'selected-comparison-v13.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(comparisons[0]))
    writer.writeheader(); writer.writerows(comparisons)

def normalize(value):
    if isinstance(value, dict): return {k: normalize(v) for k, v in value.items()}
    if isinstance(value, list): return [normalize(v) for v in value]
    if isinstance(value, str):
        value = value.replace(str(out), 'lab/results/v1.3')
        if value.startswith('/out/'):
            return 'lab/results/v1.3/' + ('profiles/' if value.endswith('.xml') else '') + value[5:]
    return value

for source, dest in [
    ('selected-audit-v13.json', 'selected-audit-v13.json.gz'),
    ('selected-evidence-v13.json', 'selected-evidence-v13.json.gz'),
    ('selected-automation-v13.json', 'selected-automation-v13.json.gz'),
    ('community-benchmark-v13.json', 'community-benchmark-v13.json.gz'),
]:
    data = normalize(json.loads((out / source).read_text()))
    (target / dest).write_bytes(gzip.compress(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode(), mtime=0))
sweep.update({'engineCommit': engine, 'scope': '50 native component/automation cases; all completed. Fresh audit required separately for selected recommendations.'})
(target / 'automation-transfer-v13.json.gz').write_bytes(gzip.compress(json.dumps(normalize(sweep), ensure_ascii=False, separators=(',', ':')).encode(), mtime=0))
write_json('automation-ledger-v13.json', [
    {key: row.get(key) for key in ['id', 'mode', 'case', 'damageRatio', 'physicalMaxHitRatio',
        'manualSteadyComponentRatio', 'acceptedPreaudit', 'rejectionReasons', 'changes', 'requirements']}
    | {'netAfterUtility': row['resourceStress']['netAfterUtility'],
       'freeSpirit': row['after']['SpiritUnreserved'],
       'selected': any(row['id'] == s['id'] and row['mode'] == s['baseProfile'] and row['case'] == s['case'] for s in selected)}
    for row in sweep['results']
])
# Keep native runner paths in the explicitly named rerun manifests.
for source in ['selected-inputs-v13.json', 'selected-audit-inputs-v13.json']:
    shutil.copyfile(out / source, target / source)

files = sorted(p for p in target.rglob('*') if p.is_file() and p.name != 'SHA256SUMS.native')
(target / 'SHA256SUMS.native').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + str(p.relative_to(target)) + '\n' for p in files))
archive = package.with_suffix('.tar.gz')
with tarfile.open(archive, 'w:gz') as tar:
    tar.add(package / 'lab', arcname='lab')
print(json.dumps({'archive': str(archive), 'bytes': archive.stat().st_size, 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'profiles': len(additions)}))
