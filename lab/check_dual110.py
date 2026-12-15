"""Verify the published guide against the archived PoB and combat results."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile


def verify(folder):
    root = Path(__file__).resolve().parent / 'results/v1.10'
    page = (folder / 'guide/index.html').read_text()

    def rows(name):
        with (root / name).open(encoding='utf-8-sig', newline='') as source:
            return list(csv.DictReader(source))

    for anchor in ('dual', 'dual01', 'dual02', 'dual03', 'dual04', 'dual05', 'chaos', 'kills'):
        assert page.count('id="' + anchor + '"') == 1, anchor
    pairs = [r for r in rows('twohand/comparisons.csv') if r['control'].startswith('pair-')]
    assert len(pairs) == 48
    assert all(float(r['normalPct']) < 0 and float(r['spinRawPct']) < 0 for r in pairs)
    mixed = [r for r in rows('mixed/checks.csv') if r['mode'] == 'mixed']
    assert len(mixed) == 96 and all(r['disabled'] == '1' for r in mixed)
    packs = rows('rupture/packs.csv')
    for r in packs:
        p = 100 * (1 - 0.67 ** int(r['eligibleKills']))
        assert abs(float(r['atLeastOnePct']) - p) < 0.00001
    assert '86,5%' in page
    assert len(rows('lineage/phases.csv')) == 2016
    lineup = {r['case']: r for r in rows('lineage/comparison.csv')}
    for hero in ('MM-01B', 'MM-02A'):
        name = hero + '-aura-u'
        a, b = lineup[name+'0'], lineup[name+'1']
        assert b['removed'] == 'Brutality II' and b['passes_margin'] == 'True'
        assert all(a[k] == b[k] for k in ('mana_net', 'phys_max', 'es', 'mana_one', 'life'))
        pct = 100 * (float(b['total']) / float(a['total']) - 1)
        assert f'{pct:.1f}%'.replace('.', ',') in page
    assert len(rows('benevolence/passives.csv')) == 40
    for r in rows('benevolence/rupture.csv'):
        assert f"{float(r['base']):,.0f}".replace(',', ' ') in page
        assert float(r['afterBurst']) > float(r['conduitLimit'])
    for name, count in (('chaos/campaign.zip', 3), ('chaos/dual.zip', 8),
                        ('lineage/profiles.zip', 4), ('rupture/pob.zip', 6)):
        with ZipFile(root / name) as z:
            assert z.testzip() is None
            assert sum(n.endswith('.xml') for n in z.namelist()) == count
    with ZipFile(root / 'swords/evidence.zip') as archive:
        assert archive.testzip() is None
        for name in ('phases', 'peak', 'budget', 'runes', 'chaos', 'loadouts'):
            file = name + '.csv'
            dest = 'chaos' if name in ('chaos', 'loadouts') else 'swords'
            assert archive.read('snapshot/' + file) == (root / dest / file).read_bytes()
        audit = json.loads(archive.read('audit.json'))
        assert audit['status'] == 'pass' and len(audit['results']) == 8
        early = json.loads(archive.read('early-audit.json'))
        assert not early['errors'] and len(early['results']) == 3
        for rec in early['results']:
            failures = {c['name'] for c in rec['checks'] if c['status'] != 'pass'}
            expected = {'capped_resistances'}
            if '-17-' in rec['id']:
                expected.add('main_spam_mana_margin')
            assert failures == expected
    assert len(rows('swords/phases.csv')) == 111
    for r in rows('swords/phases.csv'):
        if r['case'] == 'immune':
            assert float(r['launches']) == 0 and float(r['swordPct']) == 0
    print('Dual wield guide checked: 5 routes, 48 two-hand controls, 96 mixed cases, 2127 phase comparisons.')
