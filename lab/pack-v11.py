#!/usr/bin/env python3
"""Package the completed v1.1 native experiment: pack-v11.py OUT DST.

Export requires the immutable manifests and successful independent audits.
Only generated artifacts and DST/profiles are replaced; README is untouched.
All DPS fields are native primary-hit snapshots or explicitly labelled models.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
IDS = ['MM-07B', 'MM-01B', 'MM-03B', 'MM-02A', 'MM-06B']
ENGINE = '3d6df1a6600976d50131baa5698e606f31e51db5'
SCENARIO_COUNTS = {'augment': 110, 'passive-finish': 46, 'curse': 43}
EXPECTED_METRICS = ('TotalDPS', 'EnergyShield', 'ManaPerSecondCost', 'ManaRegenRecovery', 'PhysicalMaximumHitTaken', 'SpiritUnreserved')
CHECK_METRICS = EXPECTED_METRICS + ('Mana', 'ManaUnreserved', 'ManaCost', 'Life', 'Str', 'Dex', 'Int', 'ReqStr', 'ReqDex', 'ReqInt', 'HitChance', 'FireResist', 'ColdResist', 'LightningResist', 'ChaosResist', 'TotalEHP')
CONFIGS = {
    'baseline': ('audit-inputs.json', 'reimport-audit-v11.json', None),
    'core': ('core-audit-inputs.json', 'core-reimport-audit-v11.json', 'core'),
    'maximum': ('maximum-audit-inputs.json', 'maximum-reimport-audit-v11.json', 'aura-maximum'),
    'keepRecovery': ('keepRecovery-audit-inputs.json', 'keepRecovery-reimport-audit-v11.json', 'aura-keep-recovery'),
    'manual': ('manual-audit-inputs.json', 'manual-reimport-audit-v11.json', 'manual'),
}
SCOPE = 'Native PoB primary-hit calculations; no in-game DPS, encounter TTK, GUI import, market price, or full rotation validation.'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def close(a, b):
    return number(a) and number(b) and math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-5)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_json(path):
    def reject_constant(value):
        raise ValueError(f'{path.name}: nonfinite JSON constant {value}')
    return json.loads(path.read_text(encoding='utf-8-sig'), parse_constant=reject_constant)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()


def compare_metrics(left, right, keys, context):
    for key in keys:
        require(close(left.get(key), right.get(key)), f'{context}: {key} mismatch or missing ({left.get(key)!r} versus {right.get(key)!r})')


def input_path(out, value):
    require(isinstance(value, str) and value, 'Missing input path')
    if value.startswith('/out/'):
        path = out / value[5:]
    else:
        path = Path(value)
        if not path.is_absolute():
            path = out / path
    path = path.resolve()
    require(path.is_relative_to(out), f'Input outside OUT: {value}')
    require(path.is_file(), f'Missing input: {path.name}')
    return path


def xml_stats(raw, context):
    root = ET.fromstring(raw)
    require(root.tag == 'PathOfBuilding2', f'{context}: not a PoE2 build')
    stats = {}
    for node in root.findall('./Build/PlayerStat'):
        key, value = node.get('stat'), node.get('value')
        require(key is not None and value is not None, f'{context}: malformed PlayerStat')
        parsed = float(value)
        require(number(parsed), f'{context}: nonfinite PlayerStat {key}')
        stats[key] = parsed
    for key in CHECK_METRICS:
        require(number(stats.get(key)), f'{context}: missing saved {key}')
    return stats


def expected_metrics(rec):
    expected = rec.get('expected', {})
    require(isinstance(expected, dict), f'{rec["id"]}: malformed expected')
    # Accept both the original flat manifest and the corrected nested schema.
    return expected.get('metrics', expected)


def manifest(out, name, complete, expected=True):
    records = load_json(out / name)
    require(isinstance(records, list), f'{name}: expected an array')
    ids = [r.get('id') for r in records]
    require(len(ids) == len(set(ids)) and set(ids) <= set(IDS), f'{name}: duplicate or unknown IDs')
    require(not complete or set(ids) == set(IDS), f'{name}: incomplete five-build cohort')
    result = {}
    for rec in records:
        path = input_path(out, rec.get('path'))
        require(path.suffix.lower() == '.xml', f'{name}: non-XML profile')
        raw = path.read_bytes()
        require(re.fullmatch(r'[0-9a-f]{64}', rec.get('sha256', '')) is not None, f'{name}: missing SHA256 for {rec["id"]}')
        require(digest(raw) == rec['sha256'], f'{name}: changed XML for {rec["id"]}')
        stats = xml_stats(raw, path.name)
        metrics = expected_metrics(rec)
        if expected:
            compare_metrics(metrics, stats, EXPECTED_METRICS, name + ':' + rec['id'])
        result[rec['id']] = dict(record=rec, path=path, raw=raw, saved=stats)
    return result


def sweep(out, stem):
    data = load_json(out / (stem + '-v11.json'))
    require(data.get('errors') == [], stem + ': errors present or missing')
    rows = data.get('results')
    require(isinstance(rows, list) and len(rows) == SCENARIO_COUNTS[stem], f'{stem}: expected exactly {SCENARIO_COUNTS[stem]} cases')
    require({r.get('id') for r in rows} == set(IDS), stem + ': incomplete result pool')
    require(isinstance(data.get('picks'), dict) and set(data['picks']) == set(IDS), stem + ': incomplete picks')
    for row in rows:
        require(isinstance(row.get('valid'), bool), stem + ': missing validity flag')
        require(isinstance(row.get('metrics'), dict), stem + ': missing metrics')
        for key in EXPECTED_METRICS:
            require(number(row['metrics'].get(key)), f'{stem}: {row["id"]} missing/nonfinite {key}')
    return data


def audit(out, report_name, entries):
    if not entries:
        return {}, {'status': 'not-applicable', 'reason': 'No selected optional profiles', 'count': 0}
    path = out / report_name
    require(path.is_file(), 'Missing independent audit: ' + report_name)
    ordered = [id_ for id_ in IDS if id_ in entries]
    result = subprocess.run([sys.executable, str(HERE / 'validate-reimport-audit-v11.py'), str(path), '--ids', ','.join(ordered)], text=True, capture_output=True)
    require(result.returncode == 0, f'{report_name}: validator failed\n{result.stdout}\n{result.stderr}')
    data = load_json(path)
    require(data.get('engineCommit') == ENGINE, report_name + ': wrong engine')
    rows = {r['id']: r for r in data['results']}
    require(set(rows) == set(entries), report_name + ': audit/manifest ID mismatch')
    for id_, entry in entries.items():
        row = rows[id_]
        require(input_path(out, row.get('path')) == entry['path'], f'{report_name}: audited the wrong XML for {id_}')
        compare_metrics(row['metrics'], entry['saved'], CHECK_METRICS, report_name + ':' + id_)
        expected = expected_metrics(entry['record'])
        for key, value in expected.items():
            if number(value):
                require(close(value, row['metrics'].get(key)), f'{report_name}: expected {key} differs for {id_}')
        require(close(row['metrics']['netNoLeech'], row['metrics']['ManaRegenRecovery'] - row['metrics']['ManaPerSecondCost']), f'{report_name}: inconsistent mana balance')
    return rows, {'status': 'pass', 'count': len(rows), 'ids': ordered, 'report': report_name, 'reportSha256': digest(path.read_bytes()), 'binding': 'manifest SHA256, exact audited path, and saved/reimported metrics'}


def pick_matches(out, picked, entry, context, file_key='file'):
    require(isinstance(picked, dict) and picked.get('valid') is True, context + ': invalid pick')
    require(picked.get('id') == entry['record']['id'], context + ': pick ID mismatch')
    require(picked.get('compatible', True) is True, context + ': incompatible support pick')
    require(not picked.get('error'), context + ': pick has an error')
    require(input_path(out, picked.get(file_key)) == entry['path'], context + ': manifest selected another file')
    compare_metrics(picked['metrics'], entry['saved'], EXPECTED_METRICS, context)


def optional_picks(curses, variant):
    result = {}
    for id_ in IDS:
        by_mode = curses['picks'][id_]
        require(isinstance(by_mode, dict) or by_mode == [], 'Malformed curse picks for ' + id_)
        picked = by_mode.get(variant) if isinstance(by_mode, dict) else None
        if picked is not None:
            require(isinstance(picked, dict), 'Malformed optional pick')
            result[id_] = picked
    return result


def verify_delivery(row, baseline, variant):
    if variant == 'manual':
        require(row.get('delivery') == 'manual', 'Manual profile has the wrong delivery')
        c = row.get('curseMetrics', {})
        for key in ('Speed', 'Duration', 'ManaCost'):
            require(number(c.get(key)), 'Missing manual curse ' + key)
        refresh = row.get('refreshSeconds')
        require(number(refresh) and refresh > 0 and c['Speed'] > 0, 'Invalid curse refresh/cast time')
        require(c['ManaCost'] <= row['metrics']['ManaUnreserved'], 'Cannot pay the manual curse cast')
        cast, share = 1 / c['Speed'], min(c['Duration'] / refresh, 1)
        attack = max(0, 1 - cast / refresh)
        model = attack * (share * row['metrics']['TotalDPS'] + (1 - share) * baseline['TotalDPS'])
        require(close(row.get('castSeconds'), cast) and close(row.get('curseUptimeModel'), share) and close(row.get('mainAttackUptimeModel'), attack), 'Manual timing model mismatch')
        require(close(row.get('conditionalTooltipDPS'), row['metrics']['TotalDPS']) and close(row.get('fullRotationDPSModel'), model), 'Manual DPS model mismatch')
        net = row['metrics']['netNoLeech'] - c['ManaCost'] / refresh
        require(close(row.get('netNoLeechAfterRefresh'), net) and net >= 20, 'Manual refresh mana gate failed')
        if row.get('map'):
            require(number(row.get('mapNetNoLeechAfterRefresh')) and row['mapNetNoLeechAfterRefresh'] >= 20, 'Manual map mana gate failed')
    else:
        proof = row.get('curseProof', {})
        require(row.get('delivery') == 'aura' and proof.get('aura') is True and proof.get('hiddenSupport') == 'SupportBlasphemyPlayer' and proof.get('socketedCurses') == 1, 'Aura delivery not proven')
        require(close(row['metrics']['SpiritUnreserved'], row.get('aura', {}).get('SpiritUnreserved')), 'Aura Spirit reservation mismatch')
        require(isinstance(row.get('keepRecovery'), bool) and bool(row.get('tradeoff')), 'Missing aura recovery tradeoff')
        if variant == 'keepRecovery':
            require(row['keepRecovery'] is True, 'Recovery profile does not preserve recovery')


def published_metadata(row, core):
    """Correct descriptions relative to the selected core without editing raw rows."""
    tradeoff = row.get('tradeoff', '')
    removed = list(row.get('removed', []))
    retained = row.get('delivery') == 'aura' and core.get('anoint', {}).get('id') == 52971
    if retained:
        removed = [item for item in removed if item != 'previous amulet anoint']
        tradeoff = re.sub(r'the previous anoint(?:,\s*|\s+and\s+)', '', tradeoff, flags=re.IGNORECASE)
        tradeoff = 'The Soul Meridian retained; ' + (tradeoff[:1].lower() + tradeoff[1:])
    return {'tradeoff': tradeoff, 'removed': removed, 'retainedSoulMeridian': retained}


def csv_bytes(rows):
    require(bool(rows), 'Cannot export an empty CSV')
    fields = list(dict.fromkeys(key for row in rows for key in row))
    text = io.StringIO(newline='')
    writer = csv.DictWriter(text, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return ('\ufeff' + text.getvalue()).encode()


def zip_bytes(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(files.items()):
            require(not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts, 'Unsafe archive member')
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    raw = stream.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.testzip() is None, 'Archive CRC failure')
    return raw


def sums(files):
    return ''.join(f'{digest(raw)}  {name}\n' for name, raw in sorted(files.items())).encode()


def sanitizer(out):
    private = re.compile(r'(?<![A-Za-z0-9])/(?:home|workspace|root|tmp|Users|mnt|var/log)/[^\s\"\'<>\]\[{}()]*|[A-Za-z]:\\(?:Users|Documents and Settings)\\[^\s\"\'<>]*')
    ipv4 = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
    def text(value):
        value = value.replace(str(out), '/out').replace(str(HERE.parent), '/lab')
        value = re.sub(r'ssh-mcp-[0-9a-f]+', '[redacted-job]', value)
        return ipv4.sub('[redacted-ip]', private.sub('[redacted-path]', value))
    def clean(value):
        if isinstance(value, dict):
            return {key: clean(item) for key, item in value.items()}
        if isinstance(value, list):
            return [clean(item) for item in value]
        return text(value) if isinstance(value, str) else value
    return text, clean


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('dst', type=Path)
    args = parser.parse_args()
    out, dst = args.out.resolve(), args.dst.resolve()
    require(out.is_dir(), 'OUT is not a directory')
    require(not out.is_relative_to(dst) and not dst.is_relative_to(out), 'OUT and DST must not contain one another')
    text, clean = sanitizer(out)
    setup = runpy.run_path(str(HERE / 'prepare-v11.py'))
    provenance = load_json(out / 'provenance.json')
    require(provenance.get('pobCommit') == ENGINE and provenance.get('baselineRepoCommit') == setup['BASE_COMMIT'], 'Wrong provenance baseline/engine')
    stages = {stem: sweep(out, stem) for stem in SCENARIO_COUNTS}
    entries, audits, audit_summary = {}, {}, {}
    for variant, (manifest_name, audit_name, _) in CONFIGS.items():
        entries[variant] = manifest(out, manifest_name, variant in ('baseline', 'core'), expected=variant != 'baseline')
        audits[variant], audit_summary[variant] = audit(out, audit_name, entries[variant])
    for id_ in IDS:
        require(entries['baseline'][id_]['record']['sha256'] == setup['HASHES'][id_], 'Baseline is not published v1.0: ' + id_)
    augmented = manifest(out, 'augment-finish-inputs.json', True)
    chosen = {'core': stages['passive-finish']['picks']}
    for id_ in IDS:
        controls = [r for r in stages['augment']['results'] if r['id'] == id_ and r.get('case') == 'reimported-control']
        require(len(controls) == 1, 'Missing/duplicate augment control: ' + id_)
        compare_metrics(controls[0]['metrics'], audits['baseline'][id_]['metrics'], EXPECTED_METRICS, 'augment baseline:' + id_)
        matches = [r for r in stages['augment']['picks'][id_].values() if r.get('file') and input_path(out, r['file']) == augmented[id_]['path']]
        require(len(matches) == 1, 'Ambiguous augmented input: ' + id_)
        require(matches[0] in stages['augment']['results'], 'Augmented pick absent from recorded cases: ' + id_)
        pick_matches(out, matches[0], augmented[id_], 'augmented:' + id_)
        core = chosen['core'][id_]
        require(core in stages['passive-finish']['results'], 'Core pick absent from recorded cases: ' + id_)
        require(core.get('reimport', {}).get('passed') is True, 'Missing passive roundtrip: ' + id_)
        require(input_path(out, core.get('input')) == augmented[id_]['path'], 'Passive sweep started from another input: ' + id_)
        compare_metrics(core['metrics'], core['reimport']['metrics'], EXPECTED_METRICS, 'passive helper roundtrip:' + id_)
        pick_matches(out, core, entries['core'][id_], 'core:' + id_)
        controls = [r for r in stages['curse']['results'] if r['id'] == id_ and r.get('case') == 'no-curse']
        require(len(controls) == 1, 'Missing/duplicate curse control: ' + id_)
        compare_metrics(controls[0]['metrics'], audits['core'][id_]['metrics'], EXPECTED_METRICS, 'curse core control:' + id_)
    for variant in ('maximum', 'keepRecovery', 'manual'):
        chosen[variant] = optional_picks(stages['curse'], variant)
        require(set(chosen[variant]) == set(entries[variant]), 'Optional manifest/picks mismatch: ' + variant)
        for id_, picked in chosen[variant].items():
            require(picked in stages['curse']['results'], 'Curse pick absent from recorded cases: ' + id_)
            pick_matches(out, picked, entries[variant][id_], variant + ':' + id_, 'recoveryFile' if variant == 'keepRecovery' else 'file')
            verify_delivery(picked, audits['core'][id_]['metrics'], variant)

    corrections = [dict(id=id_, stage='curse', delivery='aura', retainedAnoint='The Soul Meridian', coreAnointId=52971, correction='Published tradeoff/removed metadata retains the existing anoint and lists only actual skill/support losses. The raw native report remains unchanged.', scope='Descriptive metadata only; numeric results, XML and native audits unchanged.') for id_ in IDS if chosen['core'][id_].get('anoint', {}).get('id') == 52971 and any(r['id'] == id_ and r.get('delivery') == 'aura' for r in stages['curse']['results'])]
    files, codes, index = {}, {}, []
    selected_rows = []
    for variant, (_, audit_name, directory) in CONFIGS.items():
        if directory is None:
            continue
        for id_ in IDS:
            if id_ not in entries[variant]:
                continue
            entry, row = entries[variant][id_], chosen[variant][id_]
            filename = f'profiles/{directory}/{id_}.xml'
            code = base64.urlsafe_b64encode(zlib.compress(entry['raw'], 9)).decode().rstrip('=')
            require(zlib.decompress(base64.urlsafe_b64decode(code + '=' * (-len(code) % 4))) == entry['raw'], 'PoB code roundtrip failed')
            files[filename], codes[directory + '/' + id_] = entry['raw'], code
            metadata = published_metadata(row, chosen['core'][id_])
            index.append(dict(id=id_, variant=directory, file=filename, sha256=digest(entry['raw']), source=entry['path'].relative_to(out).as_posix(), independentAudit=audit_name, nativePrimaryHitDPS=audits[variant][id_]['metrics']['TotalDPS'], conditional=variant != 'core', delivery=row.get('delivery', 'core'), tradeoff=metadata['tradeoff'], removed=metadata['removed'], keepRecovery=row.get('keepRecovery'), modelNote=row.get('modelNote'), scope=SCOPE))
            selected_rows.append((variant, row, filename))
    summary = []
    for id_ in IDS:
        base, core = audits['baseline'][id_]['metrics'], audits['core'][id_]['metrics']
        require(base['TotalDPS'] > 0, 'Invalid baseline DPS: ' + id_)
        passive = chosen['core'][id_]
        row = dict(id=id_, baseline_primary_hit_dps=base['TotalDPS'], core_primary_hit_dps=core['TotalDPS'], core_gain_pct=(core['TotalDPS'] / base['TotalDPS'] - 1) * 100, baseline_es=base['EnergyShield'], core_es=core['EnergyShield'], baseline_phys_max_hit=base['PhysicalMaximumHitTaken'], core_phys_max_hit=core['PhysicalMaximumHitTaken'], baseline_net_mana=base['netNoLeech'], core_net_mana=core['netNoLeech'], core_spirit_unreserved=core['SpiritUnreserved'], core_anoint=passive.get('anoint', {}).get('name', 'none'), core_jewel=passive.get('jewel', False), core_map_primary_hit_snapshot=passive.get('map', {}).get('TotalDPS', ''), core_file=f'profiles/core/{id_}.xml', scope=SCOPE)
        for variant in ('maximum', 'keepRecovery', 'manual'):
            prefix = {'maximum': 'aura_maximum', 'keepRecovery': 'aura_keep_recovery', 'manual': 'manual'}[variant]
            picked = chosen[variant].get(id_)
            row[prefix + '_available'] = picked is not None
            if picked is None:
                continue
            metrics = audits[variant][id_]['metrics']
            metadata = published_metadata(picked, passive)
            row.update({prefix + '_conditional_primary_hit_dps': metrics['TotalDPS'], prefix + '_curse': picked.get('curse', ''), prefix + '_net_mana_snapshot': metrics['netNoLeech'], prefix + '_spirit_unreserved': metrics['SpiritUnreserved'], prefix + '_tradeoff': metadata['tradeoff'] or 'Requires repeated manual curse casting', prefix + '_file': f'profiles/{CONFIGS[variant][2]}/{id_}.xml'})
            if variant == 'manual':
                row.update(manual_cycle_primary_hit_dps_model=picked['fullRotationDPSModel'], manual_net_mana_after_refresh=picked['netNoLeechAfterRefresh'], manual_cast_seconds=picked['castSeconds'], manual_refresh_seconds=picked['refreshSeconds'], manual_curse_uptime_model=picked['curseUptimeModel'], manual_attack_uptime_model=picked['mainAttackUptimeModel'], manual_first_application_delay=picked.get('curseMetrics', {}).get('CurseDelay', ''), manual_model_note=picked['modelNote'])
            else:
                row[prefix + '_keeps_recovery'] = picked['keepRecovery']
                row[prefix + '_condition'] = 'Enemy remains inside curse aura; reservation and listed recovery tradeoffs apply'
        summary.append(row)

    variants = []
    for stage, data in stages.items():
        for raw in data['results']:
            selected = [variant for variant, picked, _ in selected_rows if picked == raw]
            source_file = raw.get('file', '')
            saved_match = ''
            if source_file:
                saved = xml_stats(input_path(out, source_file).read_bytes(), source_file)
                saved_match = all(close(raw['metrics'].get(key), saved.get(key)) for key in EXPECTED_METRICS)
            supports = raw.get('supports', [])
            if isinstance(supports, dict):
                supports = supports.get('expected', [])
            metadata = published_metadata(raw, chosen['core'][raw['id']])
            tradeoff = metadata['tradeoff']
            if stage == 'passive-finish':
                tradeoff = 'Replaces amulet anoint; jewel variant reallocates ordinary points at fixed 110/8' if raw.get('jewel') else 'Amulet anoint alternative at fixed 110/8'
            elif stage == 'augment':
                tradeoff = 'Quality, augment sockets and support alternative; acquisition price not tested'
            variants.append(dict(stage=stage, id=raw['id'], case=raw.get('case', ''), preset=raw.get('preset', ''), anoint=raw.get('anoint', {}).get('name', 'none') if stage == 'passive-finish' else '', jewel=raw.get('jewel', ''), valid_recorded=raw['valid'], compatible=raw.get('compatible', ''), selected_profiles='; '.join(selected), independent_final_audit_pass=bool(selected), conditional=raw.get('delivery') in ('manual', 'aura'), delivery=raw.get('delivery', ''), condition=raw.get('uptime', ''), primary_hit_dps_native=raw['metrics']['TotalDPS'], primary_hit_dps_cycle_model=raw.get('fullRotationDPSModel', ''), map_primary_hit_snapshot=raw.get('map', {}).get('TotalDPS', ''), energy_shield=raw['metrics']['EnergyShield'], physical_max_hit=raw['metrics']['PhysicalMaximumHitTaken'], net_mana=raw['metrics'].get('netNoLeech', ''), net_mana_after_refresh=raw.get('netNoLeechAfterRefresh', ''), spirit_unreserved=raw['metrics']['SpiritUnreserved'], supports=' + '.join(supports), tradeoff=tradeoff, keep_recovery=raw.get('keepRecovery', ''), model_note=raw.get('modelNote', ''), unparsed_native_mods=json.dumps(raw.get('unparsed', []), ensure_ascii=False), source_file=source_file, saved_xml_matches_snapshot=saved_match, note='Candidate filenames can be overwritten by later improvements within a preset; only matched and independently audited selected profiles are exported.'))
            variants[-1]['removed'] = json.dumps(metadata['removed'], ensure_ascii=False)

    files['summary.csv'] = csv_bytes(clean(summary))
    files['variants.csv'] = csv_bytes(clean(variants))
    files['pob-codes.json'] = json_bytes(codes)
    files['profile-index.json'] = json_bytes({'scope': SCOPE, 'profiles': clean(index)})
    files['audit-summary.json'] = json_bytes({'status': 'pass', 'scope': SCOPE, 'scenarioCounts': SCENARIO_COUNTS, 'audits': audit_summary, 'exportedProfiles': len(index), 'metadataCorrections': corrections})
    files['provenance.json'] = json_bytes(clean({**provenance, 'metadataCorrections': corrections}))
    native, source_index = {}, {}
    for path in sorted(out.rglob('*')):
        if not path.is_file() or path.suffix.lower() not in ('.json', '.xml', '.log'):
            continue
        require(not path.is_symlink() and path.resolve().is_relative_to(out), 'Symlink/outside file in native archive')
        name, raw = path.relative_to(out).as_posix(), path.read_bytes()
        if path.suffix.lower() == '.json':
            exported = json_bytes(clean(load_json(path)))
        elif path.suffix.lower() == '.log':
            lines = raw.decode(errors='replace').splitlines()
            useful = [line for line in lines if re.search(r'AUGMENT11|PASSIVE_FINISH11|CURSE11|REIMPORT11|PASS fresh|FAIL|ERROR|EXIT|Prepared ', line)]
            compact = '\n'.join((useful or lines)[-80:])[-20000:]
            exported = (text(compact) + '\n').encode()
            name = 'logs/' + name
        else:
            exported = raw
            require(text(raw.decode()) == raw.decode(), 'Private path/IP found in XML; refusing to alter an audited profile')
        native[name] = exported
        source_index[name] = {'sourceSha256': digest(raw), 'exportedSha256': digest(exported), 'normalization': 'private paths normalized; logs compacted' if exported != raw else 'byte-identical'}
    native['native-source-index.json'] = json_bytes(source_index)
    native['SHA256SUMS'] = sums(native)
    files['native-results.zip'] = zip_bytes(native)
    verified = {name: raw for name, raw in files.items() if name.startswith('profiles/') or name in ('pob-codes.json', 'profile-index.json', 'summary.csv', 'audit-summary.json', 'provenance.json')}
    verified['SHA256SUMS'] = sums(verified)
    files['verified-profiles.zip'] = zip_bytes(verified)
    regression = dst / 'pipeline-guard-regression.json'
    if regression.is_file():
        existing = load_json(regression)
        require(existing.get('status') == 'pass' and len(existing.get('checks', [])) == 8 and all(c.get('status') == 'pass' for c in existing['checks']), 'Existing pipeline guard regression is not passing all eight groups')
        files[regression.name] = regression.read_bytes()
    files['SHA256SUMS'] = sums(files)

    # Nothing is published until every audit, content binding and archive passes.
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pack-v11-', dir=dst.parent) as temp:
        staged = Path(temp)
        for name, raw in files.items():
            target = staged / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        dst.mkdir(parents=True, exist_ok=True)
        target_profiles = dst / 'profiles'
        require(not target_profiles.is_symlink(), 'Refusing a symlink at DST/profiles')
        if target_profiles.exists():
            require(target_profiles.is_dir(), 'DST/profiles is not a directory')
            backup = staged / 'previous-profiles'
            target_profiles.replace(backup)
        (staged / 'profiles').replace(target_profiles)
        for name in files:
            if not name.startswith('profiles/') and name != 'pipeline-guard-regression.json':
                (staged / name).replace(dst / name)
    print('PACK11', json.dumps({'scenarioCounts': SCENARIO_COUNTS, 'profiles': len(index), 'audits': {k: v['count'] for k, v in audit_summary.items()}, 'scope': SCOPE}))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError) as error:
        print('PACK11_FAIL', str(error), file=sys.stderr)
        raise SystemExit(1)
