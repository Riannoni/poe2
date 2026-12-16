"""Assemble the public 1.7 edition from the checked 1.6 planner and 1.7 PoB reports."""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'lab/results/v1.7'
UI = ROOT / 'web/v17'
GH = 'https://github.com/Riannoni/poe2/blob/main/'


def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Unexpected planner template near {old!r}')
    return text.replace(old, new)


def records(file):
    with (LAB/'core'/file).open() as source:
        return list(csv.DictReader(source))


def research(target):
    folder = target/'downloads/v1.7'
    folder.mkdir()
    entries = {}
    groups = {'core': 85, 'endgame': 19, 'dagger': 20, 'smith': 7, 'storm': 1}

    def add(group, file, raw):
        if not re.fullmatch(r'[\w.-]+\.xml', file, re.ASCII) or file in entries:
            raise ValueError(file)
        root = ET.fromstring(raw)
        assert root.tag == 'PathOfBuilding2'
        key = 'Smith' if group == 'smith' else file[:6]
        assert key in ('MM-07B','MM-02A','MM-01B','MM-06B','Smith')
        entries[file] = dict(hero=key, group=group, level=int(root.find('Build').get('level')))
        (folder/file).write_bytes(raw)

    for group, n in groups.items():
        before = len(entries)
        if group == 'storm':
            file = 'MM-06B-pair.xml'
            add(group, file, (LAB/group/file).read_bytes())
        else:
            filename = 'MM-07B-endgame.zip' if group == 'endgame' else 'profiles.zip'
            with zipfile.ZipFile(LAB/group/filename) as z:
                assert not z.testzip()
                for file in z.namelist():
                    if file.endswith('.xml'):
                        add(group, file, z.read(file))
        assert len(entries)-before == n

    shutil.copyfile(LAB/'quickstart.zip', folder/'quickstart.zip')
    with zipfile.ZipFile(folder/'quickstart.zip') as z:
        assert not z.testzip()
        for file in z.namelist():
            if not file.endswith('.xml'):
                continue
            if file in entries:
                assert z.read(file) == (folder/file).read_bytes()
            else:
                previous = {'MM-03B-practical90-aura.xml':'MM-03B-auto-practical90-aura.xml',
                            'MM-06B-triple.xml':'MM-06B-triple90.xml'}
                assert (folder.parent/previous[file]).read_bytes() == z.read(file)

    with zipfile.ZipFile(folder/'all-132.zip', 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name in sorted(entries):
            z.writestr(zipfile.ZipInfo(name, (2026,12,15,0,0,0)), (folder/name).read_bytes(),
                       compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(folder/'all-132.zip') as z:
        assert len(z.namelist()) == 132 and not z.testzip()

    values = {row['tag']: {'spirit':int(row['spirit']), 'net':float(row['net'])}
              for row in records('limits.csv')}
    for row in records('combat.csv'):
        if row['scene'] not in ('move', 'still'):
            continue
        model = values[row['tag']]
        model[row['scene']] = round(float(row['total']))
        model['delay'] = float(row['firstP50'])
    assert len(values)==85
    for tag, result in values.items():
        assert 'still' in result and 'move' in result
        entries['MM-07B-'+tag+'.xml']['model'] = result
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='New, empty destination for public files')
    target = parser.parse_args().destination.resolve()
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise ValueError('Destination must be empty')
    source = ROOT/'dist'
    data = json.loads((source/'data.json').read_bytes())
    assert data['meta']['revision']=='1.6'
    assert len(data['builds'])==5
    # Copy only known public files. Leave build caches, inputs, and audit reports outside the site.
    files = {'downloads/'+n for n in ('campaign-profiles.zip','verified-profiles.zip','poe2-game-v1.6.zip')}
    for b in data['builds']:
        for p in b['variants']+b['campaignProfiles']:
            files.update([p['download'], 'downloads/game/'+p['game']['file']])
    assert len(files)==403
    for rel in sorted(files):
        item = source/rel
        assert item.resolve().is_relative_to((source/'downloads').resolve()) and item.is_file()
        (target/rel).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(item, target/rel)
    shutil.copyfile(ROOT/'poe2-game-v1.5.zip', target/'downloads/poe2-game-v1.5.zip')
    data['research17'] = research(target)
    m = data['meta']
    m['revision'] = '1.7'
    m['notice'] = ('200 профилей прокачки и экипировки из планировщика 1.6. В разделе «Итоги 1.7» '
                   'отдельно собраны 132 проверенных XML для PoB, включая контрольные сборки. '
                   'Оценки основаны на расчётах. Реальный бой и наличие предметов на рынке требуют проверки.')
    m['sources'][:0] = [dict(title='Какую сборку выбрать · 1.7', url=GH+'docs/FINAL-v1.7.md'),
                          dict(title='Исходные таблицы и проверки', url=GH+'lab/results/v1.7/check.py')]
    (target/'data.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',',':')))

    html = (source/'index.html').read_text().replace('?v=16','?v=113')
    html = one(html, '<title>Мили-маги · PoE 2</title>', '<title>Мили-маги 1.13 · PoE 2</title>')
    html = one(html, '<div id="build-selector"', (UI/'intro.html').read_text().strip()+'\n          <div id="build-selector"')
    html = html.replace('Пять мили-билдов','Шесть мили-билдов')
    (target/'index.html').write_text(html)
    js = (source/'app.js').read_text()
    js = one(js, './data.json?v=16', './data.json?v=113')
    js = one(js, "['roadmap', 'Прокачка']", "['roadmap', 'Прокачка'], ['latest', 'Итоги 1.7']")
    js = one(js, '  function renderPanel() {', (UI/'latest.js').read_text()+'\n  function renderPanel() {')
    js = one(js, '    const renderers = { review:',
             "    $('#build-detail').classList.toggle('view-latest',state.tab==='latest');\n"
             "    const renderers = { latest: () => latestPanel(b), review:")
    js = one(js, 'if (tab && state.data) { state.tab', "if (tab && state.data) { const wasLatest=state.tab==='latest'; state.tab")
    js = one(js, "if($('#content-panel').getBoundingClientRect().top>innerHeight*.62)",
             "if(wasLatest||state.tab==='latest'||$('#content-panel').getBoundingClientRect().top>innerHeight*.62)")
    js = one(js, "if (fromTable) $('#build-detail')", "if (fromTable || state.tab==='latest') $('#build-detail')")
    marker = "</span></button>`).join('');"
    chaos = ('<a class="build-choice chaos-guide" href="./guide/#growth">'
             '<span class="choice-top">Ведьма · два меча</span>'
             '<span class="choice-name">Лич хаоса ↗</span>'
             '<span class="choice-weapon">06 · Гайд, пассивки и PoB</span></a>')
    js = one(js, marker+"\n  }\n  function gemLine", marker[:-1]+"+"+json.dumps(chaos,ensure_ascii=False)+";\n  }\n  function gemLine")
    js = js.replace('Профили всех пяти билдов', 'Профили 01–05 · версия 1.7')
    (target/'app.js').write_text(js)
    (target/'styles.css').write_text((source/'styles.css').read_text()+'\n'+(UI/'latest.css').read_text())
    (target/'guide').mkdir()
    shutil.copyfile(UI/'guide.html', target/'guide/index.html')
    (target/'witch').mkdir()
    shutil.copyfile(ROOT/'lab/results/v1.8/paths.zip', target/'witch/paths.zip')
    for filename in ('index.html', 'MM-07B.build', 'MM-01B.build', 'MM-03B.build', 'MM-06B.build', 'MM-02A.build', 'MM-08B.build', 'MM-08R.build'):
        shutil.copyfile(ROOT/'builds/witch'/filename, target/'witch'/filename)
    release = ROOT/'lab/results/v1.11'
    shutil.copyfile(release/'optimization/profiles.zip', target/'witch/chaos-pob.zip')
    with zipfile.ZipFile(release/'elements/evidence.zip') as archive:
        (target/'witch/04-fire.xml').write_bytes(archive.read('04-fire24-check.xml'))
    release = ROOT/'lab/results/v1.12'
    profiles = {f.name: f.read_bytes() for f in (release/'attacks').glob('*.xml')}
    for group in ('gear', 'wither', 'tree', 'cap', 'combos'):
        with zipfile.ZipFile(release/group/'profiles.zip') as archive:
            for name in archive.namelist():
                assert Path(name).name == name and name.endswith('.xml') and name not in profiles
                profiles[name] = archive.read(name)
    assert len(profiles) == 46
    (target/'witch/112').mkdir()
    with zipfile.ZipFile(target/'witch/chaos-112.zip', 'w') as archive:
        for name, payload in sorted(profiles.items()):
            (target/'witch/112'/name).write_bytes(payload)
            archive.writestr(zipfile.ZipInfo(name, (2026, 12, 16, 0, 0, 0)), payload,
                             compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    xml = ROOT/'lab/results/v1.13/rupture/06R-MODEL-rupture-full-Skewer9.xml'
    shutil.copyfile(xml, target/'witch'/xml.name)
    count = sum(p.is_file() for p in target.rglob('*'))
    assert count==602, count
    print('Public guide 1.13 with planner 1.7:',count,'files, 200 planner profiles, 132 research XML')


if __name__ == '__main__':
    main()
