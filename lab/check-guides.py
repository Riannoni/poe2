"""Verify the assembled player guides, their plans and optionally the published HTTPS files."""
from pathlib import Path
import argparse
import base64
import gzip
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
import json
from urllib.parse import urlsplit, quote
from xml.etree import ElementTree as ET
import zipfile


def digest(body):
    return hashlib.sha256(body).hexdigest()



def validate_comparison(folder):
    page = (folder/'compare/index.html').read_text(encoding='utf-8')
    plans = {}
    for key, asc in [('01J','Witch3'), ('06RJ','Witch3'), ('07','Witch3'), ('10','Witch3'), ('08','Witch2'), ('09','Witch1')]:
        code = key[:2]
        filename = '10-90.build' if code == '10' else f'{key}-200.build'
        assert page.count(f'<article id="b{code}"') == 1
        assert f'href="{code}.xml" download' in page
        assert f'href="../plans/{filename}" download' in page
        data = plans[code] = json.loads((folder/'plans'/filename).read_bytes())
        assert data['ascendancy'] == asc
        points = data['passives']
        assert len(points) == len({p['id'] for p in points}) == 118
        assert sum(p['id'].startswith('jewel_slot') for p in points[:110]) == (4 if code=='10' else 3)
        assert all(p['id'].startswith('Ascendancy' + asc) for p in points[-8:])
        profile = folder/'compare'/(code+'.xml')
        doc = ET.parse(profile)
        assert doc.find('Build').get('level') == '90'
        assert doc.find('Tree/Spec').get('ascendancyInternalId') == asc
        skills = [s for s in doc.findall('Skills/SkillSet/Skill') if not s.get('source')
                  and s.get('enabled')!='false']
        assert len(skills) == len(data['skills'])
        by_id = {s['id'].split('/')[-1].lower(): s for s in data['skills']}
        for group in skills:
            gems = [g for g in group.findall('Gem') if g.get('enabled') != 'false']
            meta = gems[0].get('nameSpec') == 'Blasphemy'
            main = gems[1] if meta else gems[0]
            key = 'SkillGem' + main.get('nameSpec').replace(' ', '').replace("'", '')
            skill = by_id.pop(key.lower())
            if meta:
                assert gems[1].get('nameSpec') in ('Despair', 'Vulnerability', 'Elemental Weakness')
                if code == '10':
                    assert [s['id'] for s in skill['support_skills']] == [g.get('gemId') for g in gems[2:]]
                else:
                    assert not skill['support_skills']
                continue
            assert len(skill['support_skills']) == len(gems)-1 <= 5
            assert len({g['id'] for g in skill['support_skills']}) == len(skill['support_skills'])
        assert not by_id
        if code == '10':
            assert profile.read_bytes() == (folder/'v2/budget/Storm-90.xml').read_bytes()
            assert len(skills) == 9
            assert {'Rending Dash','Elemental Conflux','Time of Need','Herald of Thunder','Blasphemy'} <= {s[0].get('nameSpec') for s in skills}
        if code in ('01','06','07'):
            assert profile.read_bytes() == (folder/'v2/budget'/f'{code}-budget.xml').read_bytes()
    assert plans['06']['passives'][-8:] == plans['07']['passives'][-8:]
    path = json.loads((folder/'plans/07.build').read_bytes())['passives']
    budget_ids=[p['id'] for p in plans['07']['passives']]
    source_ids=[p['id'] for p in path[:110]+path[-8:]]
    assert [i for i,(a,b) in enumerate(zip(budget_ids,source_ids),1) if a!=b]==[103,104,105]
    assert budget_ids[102:105]==['intelligence56','intelligence45','intelligence58']
    assert source_ids[102:105]==['energy_shield21','energy_shield43','energy_shield38']
    for code in ('07', '10', '08', '09'):
        groups = {g['id'].split('/')[-1] for g in plans[code]['skills']}
        assert 'SkillGemEviscerate' in groups
        assert 'SkillGemEngage' in groups
        assert 'SkillGemSnipersMark' not in groups or code != '07'
    for profile in [folder/'compare/07.xml', *(folder/'v2/maximum').glob('07-*.xml')]:
        root = ET.parse(profile)
        tusks = {i.get('id') for i in root.findall('Items/Item') if 'Greentusk' in i.text.splitlines()}
        assert len(tusks)==2 and tusks=={i.get('itemId') for i in root.findall('Items/ItemSet/Slot')
                   if i.get('name') in ('Weapon 1 Swap','Weapon 2 Swap')}
        skills = {s.find('Gem').get('nameSpec'):s for s in root.findall('Skills/SkillSet/Skill') if not s.get('source') and s.get('enabled')!='false'}
        assert len(skills)==8 and 'Attrition' not in skills and skills['Engage'].find('Gem').get('level')=='13' and not root.findall(".//Gem[@skillId='SnipersMarkPlayer']")
        for n, hands in [('Engage',('false','true')), ('Eviscerate',('true','false')), ('Shock and Awe',('true','true')),
                         ('Herald of Thunder',('true','true')), ('Whispers of the Damned',('true','true'))]:
            assert (skills[n].get('set1'),skills[n].get('set2')) == hands


def validate_storm(folder, entry, groups, assets, check_tree):
    routes = json.loads((Path(__file__).resolve().parents[1]/'web/guides/storm-final-path.json').read_bytes())
    assert entry['file'] == '10.build' and len(entry['stages']) == 3
    assert len(entry['asc']) == 4 and entry['trials'] == routes['trials']
    slots = [43,53,78,93]
    assert routes['sockets']==slots
    stages = [
        ('10.build', 'Storm-85.xml', 85, 105, 8, slots),
        ('10-90.build', 'Storm-90.xml', 90, 110, 8, slots),
        ('10-target.build', 'Storm-95.xml', 95, 115, 8, slots),
    ]
    starts = {54447,23710}  # Witch and Lich start nodes are included in PoB.
    first_four = {26085,33141,33570,51142}
    last_four = {39241,58751,62797,23352}
    hands = {'Engage':('false','true'), 'Eviscerate':('true','false'),
             'Rending Dash':('true','false'), 'Blade Conduit':('true','false'),
             'Time of Need':('true','true'), 'Herald of Thunder':('true','true'),
             'Shock and Awe':('true','false'), 'Elemental Conflux':('true','true'),
             'Blasphemy':('true','true')}
    for i, (filename, profile, level, length, count, slots) in enumerate(stages):
        stage = entry['stages'][i]
        assert (stage['file'],stage['profile'],stage['level']) == (filename,profile,('85–89','90–94','95+')[i])
        assert all(stage[key] for key in ('label','clear','boss','goal'))
        assert stage['nodes'] == routes['nodes'][:length]
        assert sorted(stage['edges']) == sorted(e for e in routes['edges'] if max(e)<=length)
        plan = check_tree(stage, filename, length, entry['trials'])
        assert plan['passives'] == routes['passives'][:length] + routes['passives'][-8:]
        assert plan['passives'][-4]['id']=='AscendancyWitch3Small7'
        assert plan['passives'][-3]['id']=='AscendancyWitch3Small9'
        assert len(stage['runes']) == 6 and stage['spirit'] == '168 / 169'
        assert stage['stats']['SpiritUnreserved']==1 and stage['stats']['Spirit']==169
        assert stage['stats']['ManaCost'] == (253 if i==0 else 270)
        assert stage['stats']['AverageDamage'] == (28391 if i==0 else 36002)
        assert plan['link'].endswith(f'#10/{i+1}/tree')
        assert len(stage['gear'])==10 and len(stage['gems'])==len(slots)
        inventory = {g['inventory_id']:g['additional_text'] for g in plan['inventory_slots']}
        equipment = ('Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1','Boots1','Belt1','Amulet1','Ring1','Ring2')
        for slot, (title, icon, text, unique) in zip(equipment, stage['gear']):
            assert inventory[slot] == title + '\n' + text.split(' · Набор II · ')[0], (filename,slot)
        assert all('бивень' in inventory[k].lower() for k in ('Weapon2','Offhand2'))
        assets.update(g[1] for g in stage['gear'] + stage['gems'])
        xml = ET.parse(folder/'v2/budget'/profile)
        assert xml.find('Build').get('level') == str(level)
        spec = xml.find('Tree/Spec')
        assert spec.get('ascendancyInternalId') == plan['ascendancy'] == 'Witch3'
        allocated = list(map(int,spec.get('nodes').split(',')))
        ascendancy = first_four | (last_four if count==8 else set())
        assert len(allocated) == length + count + 2
        assert set(allocated) == {n[5] for n in stage['nodes']} | starts | ascendancy
        attr = spec.find('Overrides/AttributeOverride')
        for label,key in [('Сила','strNodes'),('Ловкость','dexNodes'),('Интеллект','intNodes')]:
            assert {n[5] for n in stage['nodes'] if n[0]==label} == set(map(int,attr.get(key).split(',')))
        assert [j for j,n in enumerate(stage['nodes'],1) if n[0]=='Гнездо для самоцвета'] == slots
        items = {x.get('id'):x.text for x in xml.findall('Items/Item')}
        jewels = {int(x.get('nodeId')):x.get('itemId') for x in spec.findall('Sockets/Socket')}
        assert set(jewels) == {stage['nodes'][j-1][5] for j in slots}
        kinds = {'ItemEmerald':'Emerald','ItemHeartOfTheWell':'Heart of the Well',
                 'ItemSapphire':'Sapphire'}
        for j, (name, icon, text) in zip(slots, stage['gems']):
            item = items[jewels[stage['nodes'][j-1][5]]]
            assert kinds[icon] in item.splitlines(), (filename,j,name)
        tusks = {key for key,text in items.items() if 'Greentusk' in text.splitlines()}
        assert len(tusks)==2 and tusks=={x.get('itemId') for x in xml.findall('Items/ItemSet/Slot')
                                       if x.get('name') in ('Weapon 1 Swap','Weapon 2 Swap')}
        cards = {g['id']:g['supports'] for g in stage['skills']}
        keys = {g['id']:g['key'] for g in stage['skills'] if g['key']}
        assert keys == {'SkillGemEngage':'A','SkillGemEviscerate':'X','SkillGemRendingDash':'Y',
                        'SkillGemBladeConduit':'L2','SkillGemShockAndAwe':'R2'}
        assert 'Brimstone Skewer' in items['81'] and '40% increased Elemental Damage with Attacks' in items['81']
        assert '50% increased Attack Damage against Rare or Unique Enemies' in items['80']
        assert 'Honour Creed' in items['940'] and 'Eagle Ruin' in items['501']
        assert cards['SkillGemEviscerate']==['Власть молний','Бой вплотную II','Разъярение II','Стихийное оружие II','Возвышенные заряды']
        assert cards['SkillGemTimeOfNeed'] == ['Ускорение перезарядки II', 'Знамение Утреда']
        assert cards['SkillGemElementalConflux'] == ['Мастерство молнии', 'Ясность ума I']
        assert cards['SkillGemBlasphemy'] == ['Уязвимость к стихиям', 'Увеличенная область II', 'Мастерство холода']
        assert cards['SkillGemRendingDash'] == ['Эффективность I', 'Ускорение перезарядки II', 'Быстрые атаки II', 'Власть молний']
        assert cards['SkillGemShockAndAwe'] == ['Продление II', 'Славная резня', 'Концентрация стихий', 'Стихийное оружие II']
        assets.update(cards)
        assert all(n in groups for links in cards.values() for n in links)
        skills = [s for s in xml.findall('Skills/SkillSet/Skill') if not s.get('source') and s.get('enabled')!='false']
        native = {s['id']:s for s in plan['skills']}
        assert len(cards)==len(stage['skills'])==len(native)==len(plan['skills'])==len(skills)==9
        assert {s[0].get('nameSpec') for s in skills} == hands.keys()
        for skill in skills:
            gem,*links = [g for g in skill.findall('Gem') if g.get('enabled')!='false']
            assert (skill.get('set1'),skill.get('set2')) == hands[gem.get('nameSpec')]
            key = gem.get('gemId')
            if gem.get('nameSpec')=='Blasphemy':
                curse,*supports = links
                assert curse.get('nameSpec')=='Elemental Weakness'
                assert [g.get('nameSpec') for g in supports] == ['Magnified Area II','Cold Mastery']
                planned = native.pop(curse.get('gemId'))['support_skills']
                assert [g['id'] for g in planned] == [g.get('gemId') for g in supports]
                assert cards.pop(key.rsplit('/',1)[1])[1:] == [g['additional_text'] for g in planned]
                continue
            if gem.get('nameSpec') in ('Time of Need', 'Rending Dash'):
                assert (gem.get('level'),gem.get('quality')) == ('15','20')
            if gem.get('nameSpec')=='Eviscerate':
                assert gem.get('level')==('19' if i==0 else '20')
            if gem.get('nameSpec')=='Herald of Thunder':
                assert gem.get('level')=='13' and gem.get('quality')=='20'
            supports = native.pop(key)['support_skills']
            assert [g['id'] for g in supports] == [g.get('gemId') for g in links], (filename,key)
            assert cards.pop(key.rsplit('/',1)[1]) == [g['additional_text'].split(' · ')[0] for g in supports], (filename,key)
        assert not cards and not native


def validate_catalog(folder, files, data):
    """Check all public routes, stage assets, and the standalone level-90 and level-100 plans."""
    index = json.loads((folder/'v2/catalog.json').read_bytes())
    order = ['01','06','07','10','08','09','02','03','04','05']
    assert list(index['builds']) == order
    assert {p for p in files if p.startswith('v2/guide-') and p.endswith('.json')} == {
        f'v2/guide-{code}.json' for code in order}
    assert len(index['rewards']) == 6 and all(index['rewards'])
    assert all(place and reward for act in index['rewards'] for place,reward in act)
    assets = set(index['groups'].values()) | {'lich','chrono','storm'}
    profiles = {'01':'01J-100-mh-charge-storm', '06':'06RJ-100-mh-wither-event', '07':'07-100-ma-wither-event'}
    ids = json.loads((Path(__file__).resolve().parents[1]/'web/guides/endplans.json').read_bytes())
    passives = {int(k):v for k,v in ids['passive'].items()}

    def check_tree(tree, filename, length, trials):
        path = 'plans/' + filename
        assert path in files and Path(filename).name == filename and filename.endswith('.build')
        plan = json.loads((folder/path).read_bytes())
        points = plan['passives']
        assert len(points) == len({p['id'] for p in points}) == length+len(trials), path
        assert len(trials) == 8
        for i,(p,name) in enumerate(zip(points[length:],trials),1):
            assert p['id'].startswith('Ascendancy' + plan['ascendancy'])
            assert p['additional_text'].splitlines()[0] == f'В{i} · {name}', (path,i)
        nodes = tree['nodes']
        edges = {tuple(e) for e in tree['edges']}
        assert len(edges) == len(tree['edges']) and all(1<=a<b<=length for a,b in edges)
        assert len(nodes) == len({n[5] for n in nodes}) == len({tuple(n[2:4]) for n in nodes}) == length
        for i,(name,prev,x,y,major,node) in enumerate(nodes,1):
            assert (i==1 and prev==0) or (0<prev<i and (prev,i) in edges), (path,i)
            point = points[i-1]
            assert point['additional_text'].splitlines()[0] == f'Шаг {i} · {name}', (path,i)
            assert passives.setdefault(node,point['id']) == point['id'], (path,i,node)
            assert point['id'].startswith('jewel_slot') == (name=='Гнездо для самоцвета'), (path,i)
        return plan

    for code,(name,style,revision) in index['builds'].items():
        path = f'v2/guide-{code}.json'
        assert files[path][:10] == revision, path
        entry = json.loads((folder/path).read_bytes())
        if code=='07':
            assert name == entry['name'] == 'Гибридный потрошитель'
        if code=='10':
            assert name == 'Грозовой потрошитель'
            assert name == entry['name'] and style == entry['style']
            validate_storm(folder, entry, index['groups'], assets, check_tree)
            continue
        if code in ('08','09'):
            assert entry['standalone'] and len(entry['stages'])==1
            assert entry['name']==name and entry['style']==style and len(entry['asc'])==4
            build = check_tree(entry,code+'-200.build',110,entry['trials'])
            assert build['link'].endswith(f'#{code}/8/tree')
            page = entry['stages'][0]
            assert len(page['gear'])==10 and len(page['gems'])==3 and len(page['flasks'])==5
            assert all(page[k] for k in ('clear','boss','goal','note','price'))
            assets.update(g[1] for g in page['gear']+page['gems'])
            assets.add('bloodmage' if code=='08' else 'infernalist')
            spec = ET.parse(folder/'compare'/(code+'.xml')).find('Tree/Spec')
            assert {n[-1] for n in entry['nodes']} <= set(map(int,spec.get('nodes').split(',')))
            assert {n[-1] for n in entry['nodes'] if n[0]=='Гнездо для самоцвета'}=={
                int(s.get('nodeId')) for s in spec.findall('Sockets/Socket') if s.get('itemId')!='0'}
            cards = {g['id']:g['supports'] for g in page['skills']}
            assert len(cards)==len(page['skills'])<=9
            assets.update(cards)
            assert all(n in index['groups'] for links in cards.values() for n in links)
            if code=='08':
                assert cards['SkillGemPerforate'][3]=='Точечные критические удары'
                assert cards.pop('SkillGemBlasphemy')==['Беззащитность','Возвышенное проклятие']
                cards['SkillGemVulnerability']=[]
            else:
                assert len(cards.pop('SkillGemInfernalStep'))==5
                assert not cards.pop('SkillGemSummonInfernalHound')
            assert cards=={g['id'].rsplit('/',1)[1]:[s['additional_text'] for s in g['support_skills']] for g in build['skills']}
            continue
        source = data['06R' if code=='06' else code]
        base = data['06']['pair'] if code=='06' else source
        assert entry['file'] == source['pairFile' if code=='06' else 'file']
        assert (name,style) == (entry['name'],entry['style']) == (source['name'],source['style'])
        assert len(entry['traits']) == 2 and all(entry['traits'])
        assert entry['trials'] == source['trials']
        assert entry['nodes'] == base['nodes'] and entry['edges'] == base['edges']
        normal = check_tree(entry,entry['file'],len(base['nodes']),entry['trials'])
        assert ('maps' in entry) == ('respec' in entry) == (code in ('03','04'))
        if 'maps' in entry:
            assert entry['maps'] == source['maps'] and entry['respec'] == source['respec']
            alt = check_tree(entry['maps'],entry['respec'],110,entry['trials'])
            assert alt['skills'] == normal['skills']
        assert ('peak' in entry) == (code in profiles)
        assert len(entry['stages']) == (9 if code in profiles else 8)
        if code in profiles:
            peak = entry['peak']
            assert peak['profile'] == profiles[code] and len(peak['stats']) == 4 and all(peak['stats'])
            assert peak['file'] == entry['file'].replace('.build','-max.build')
            final = check_tree(peak,peak['file'],123,entry['trials'])
            assert final['passives'][-8:] == normal['passives'][-8:]
            assert final['link'].endswith(f'#{code}/9/tree')
            # Extra edges and positions use the same PoB snapshot as the downloadable plan.
            if code=='07':
                target=json.loads((Path(__file__).resolve().parents[1]/'web/guides/hybrid-peak.json').read_bytes())
                for key in ('nodes','edges'):
                    assert peak[key]==target[key]
                assert [p['id'] for p in final['passives']]==[p['id'] for p in target['passives']]
            else:
                maps = data[code]['maps']
                assert peak['nodes'][:110] == maps['nodes'][:110]
                pos = {n[5]:i for i,n in enumerate(peak['nodes'],1)}
                expected = [e for e in maps['edges'] if max(e)<=110]
                expected += [sorted((pos[a],pos[b])) for a,b in ids['edges'] if a in pos and b in pos and max(pos[a],pos[b])>110]
                assert sorted(expected) == sorted(peak['edges']), code
                assert all(n[2:5]==ids['position'][str(n[5])] for n in peak['nodes'][110:])
            sockets = [p for p in final['passives'] if p['id'].startswith('jewel_slot')]
            gems = entry['stages'][8]['gems']
            assert len(gems) == len(sockets) == 3
            assert all(g[0] in p['additional_text'] for g,p in zip(gems,sockets)), code

        assert ('budget' in entry) == (code in ('01','06','07'))
        if 'budget' in entry:
            budget = entry['budget']
            assert budget['file'] == entry['file'].replace('.build','-200.build')
            assert budget['profile'] == code+'-budget'
            funded = check_tree(budget,budget['file'],110,entry['trials'])
            assert funded['passives'][-8:] == normal['passives'][-8:]
            assert funded['link'].endswith(f'#{code}/8/tree')
            expected = [n.copy() for n in peak['nodes'][:110]]
            storm = code=='01'
            for step in ((58,97,99) if storm else (91,92,93)):
                expected[step-1][0] = 'Интеллект' if storm else 'Ловкость'
            parent = entry if code=='07' else peak
            if code=='07':
                parent=json.loads((Path(__file__).resolve().parents[1]/'web/guides/hybrid-budget.json').read_bytes())
                expected=parent['nodes']
                assert [i for i,(a,b) in enumerate(zip(entry['nodes'],expected),1) if a!=b]==[103,104,105]
            assert budget['nodes'] == expected
            assert sorted(budget['edges']) == sorted(e for e in parent['edges'] if max(e)<=110)
            slots = [i for i,n in enumerate(expected,1) if n[0]=='Гнездо для самоцвета']
            assert slots == ([76,80,110] if storm else [49,65,110] if code=='07' else [61,101,106])
            if not storm:
                offers = budget['market']
                assert len(offers)==len({o['slot'] for o in offers})==(18 if code=='07' else 17)
                for offer in offers:
                    url = offer['url']
                    assert url.startswith('https://www.pathofexile.com/trade2/search/poe2/Conquerors%20of%20Wraeclast/')
                    raw = base64.urlsafe_b64decode(url.rsplit('/',1)[1]+'===')
                    query = json.loads(gzip.decompress(raw))
                    assert query['filters']['req_filters']['filters']['lvl']['max']==offer['level']
                    assert query['status']['option']=='securable'
                    assert url in (folder/'go'/(offer['slot']+'.html')).read_text()
            xml = ET.parse(folder/'v2/budget'/(budget['profile']+'.xml'))
            assert xml.find('Build').get('level')=='90' and xml.find('Build').get('ascendClassName')=='Lich'
            spec = xml.find('Tree/Spec')
            assert {n[5] for n in expected} <= set(map(int,spec.get('nodes').split(',')))
            attr = spec.find('Overrides/AttributeOverride')
            for label,key in [('Сила','strNodes'),('Ловкость','dexNodes'),('Интеллект','intNodes')]:
                assert {n[5] for n in expected if n[0]==label} == set(map(int,attr.get(key).split(',')))
            jewels = {int(s.get('nodeId')):s.get('itemId') for s in spec.findall('Sockets/Socket')}
            assert set(jewels) == {expected[i-1][5] for i in slots}
            items = {s.get('id'):s.text for s in xml.findall('Items/Item')}
            labels = ('Heart of the Well','Emerald','Emerald') if storm else ('Emerald','Heart of the Well','Emerald')
            for i,label in zip(slots,labels):
                assert label in items[jewels[expected[i-1][5]]]
            required = ('Herald of Thunder','Time of Need','Skewer','Clarity II') if storm else ('Blasphemy','Despair','Heightened Curse','Clarity II')
            assert set(required) <= {g.get('nameSpec') for g in xml.findall('.//Skill/Gem')}
            hands = {s['inventory_id'] for s in funded['inventory_slots']} & {'Weapon2','Offhand2'}
            assert hands==({'Weapon2','Offhand2'} if code=='07' else set())
            for i, level in ([] if storm else [(5,64),(6,76 if code=='07' else 75)]):
                gear = entry['stages'][i]['gear']
                byslot = {item['inventory_id']:item['additional_text'].splitlines()[0]
                          for item in normal['inventory_slots']
                          if item['level_interval'][0]<=level<=item['level_interval'][1]}
                for pos, slot in enumerate(('Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1',
                                            'Boots1','Belt1','Amulet1','Ring1','Ring2')):
                    assert byslot[slot]==gear[pos][0], (code,level,slot)
                assert byslot['Gloves1']=='Длань мудрости и деяния'
            assert [n['id'] for n in normal['passives'][-8:]] == [n['id'] for n in funded['passives'][-8:]]

        for i,stage in enumerate(entry['stages']):
            assert all(stage[k] for k in ('clear','boss','goal','skills'))
            assert len(stage['gear'])==10, (code,i)
            for title,icon,text,unique in stage['gear']:
                assert title and icon and text and unique in (0,1), (code,i,title)
                assets.add(icon)
            for title,icon,text in stage['gems']:
                assert title and icon and text, (code,i)
                assets.add(icon)
            shown = {}
            for gem in stage['skills']:
                assert gem['name'] and gem['id'] not in shown and 'tip' in gem and 'key' in gem
                assets.add(gem['id'])
                links = gem['supports']
                assert len(links)==len(set(links))<=5 and all(s in index['groups'] for s in links)
                shown[gem['id']] = links
            if code=='07' and i>=2:
                keys = {g['id']:g['key'] for g in stage['skills']}
                blade,engage,shock,cry=('L2','A','R2','R1') if i>=7 else ('LT+RB','RB','LB','LT+X')
                assert keys['SkillGemBladeConduit']==blade and keys['SkillGemEngage']==engage
                assert keys['SkillGemEviscerate']=='X' and 'SkillGemSnipersMark' not in keys
                if i>=4:
                    assert {v for v in keys.values() if v}==({engage,'X',blade} | ({shock} if i>=5 else set()) | ({cry} if i>=6 else set()))
                    assert not {'SkillGemChargedSlash','SkillGemRendingDash','SkillGemSkewer','SkillGemConvalescence'} & set(keys)
                if i>=5:
                    assert len(keys)==(8 if i>=6 else 7)
                    assert ('SkillGemWhispersOfTheDamned' in keys)==(i>=6)
                    if i>=6:
                        assert keys['SkillGemWhispersOfTheDamned']==cry
                        assert shown['SkillGemWhispersOfTheDamned']==['Свирепый клич']
                        assert len(shown['SkillGemEngage'])==4 and shown['SkillGemEngage'][-1]=='Поиск уязвимости'
                        assert all(g['tip'] for g in stage['skills'])
                    if i==6:
                        assert shown['SkillGemBlasphemy']==['Отчаяние','Увеличенная область II','Возвышенное проклятие']
                        assert shown['SkillGemEviscerate'][2:]==['Эффективность II','Сияние Иш','Возвышенные заряды']
                    assert keys['SkillGemShockAndAwe']==shock and not keys['SkillGemHeraldOfThunder']
                    assert shown['SkillGemShockAndAwe']==['Продление II','Славная резня','Тяжёлые снаряды II']
                    assert shown['SkillGemHeraldOfThunder']==['Власть молний','Живая молния II','Увеличенная область II']
                    assert 'SkillGemAttrition' not in keys
            if code not in profiles:
                assert shown == {g['id']:g['supports'] for g in source['stages'][i]['skills']}
                continue
            budget_stage = i==7 and 'budget' in entry
            assert len(stage['gems']) == (3 if budget_stage else (0,0,1,2,2,2,2,2,3)[i]), (code,i)
            level = (15,31,45,53,60,66,76,90,100)[i] if code=='07' else (15,31,45,53,60,65,75,90,100)[i]
            def live(g):
                lo,hi = g.get('level_interval',[1,100])
                return lo<=level<=hi
            available = [g for g in (final if i==8 else funded if budget_stage else normal)['skills'] if live(g)]
            native = {g['id'].split('/')[-1]:[s['additional_text'].split(' · ')[0]
                for s in g.get('support_skills',[]) if live(s)] for g in available}
            # The plan represents Blasphemy by the nested curse. Together they take a single slot.
            assert len(native)==len(available)==len(shown)<=9
            if budget_stage and code=='01':
                assert 'SkillGemBlasphemy' not in shown and 'SkillGemHeraldOfThunder' in shown
                assert shown['SkillGemSkewer'][-1]=='Концентрация стихий'
            elif budget_stage:
                assert 'SkillGemBlasphemy' in shown
                if code=='07':
                    assert shown['SkillGemEviscerate'][2:]==['Эффективность II','Сияние Иш','Возвышенные заряды']
                else:
                    assert shown['SkillGemSkewer'][-1]=='Эффективность II'
                assert 'Ясность ума II' in shown['SkillGemTimeOfNeed']
            if 'SkillGemBlasphemy' in shown:
                nested = shown.pop('SkillGemBlasphemy')
                assert nested[0] == 'Отчаяние'
                if budget_stage:
                    assert nested == ['Отчаяние','Возвышенное проклятие']+(['Увеличенная область II'] if code=='07' else [])
                if i==8:
                    assert nested == (['Отчаяние','Возвышенное проклятие','Увеличенная область II'] if code=='07' else ['Отчаяние'])
                shown['SkillGemDespair'] = []
            assert shown == native, (code,level,shown,native)
    for icon in sorted(assets):
        path = f'v2/art/{icon}.webp'
        assert icon.isascii() and icon.isalnum() and path in files, path
        with (folder/path).open('rb') as image:
            header = image.read(12)
        assert header[:4] == b'RIFF' and header[8:12] == b'WEBP', path



def validate(folder):
    assert not any(p.is_symlink() for p in folder.rglob('*'))
    files = {f.relative_to(folder).as_posix():digest(f.read_bytes()) for f in folder.rglob('*') if f.is_file()}
    html = (folder/'index.html').read_text(encoding='utf-8')
    data = json.loads((folder/'v2/heroes.json').read_bytes())
    validate_catalog(folder, files, data)
    for name in ('v2/guide.js', 'v2/guide.css', 'v2/catalog.json'):
        assert name+'?'+files[name][:10] in html
    assert list(data) == ['01','02','03','04','05','06','06R','07','07M']
    assert len({hero['file'] for hero in data.values()}) == 9
    art = json.loads((Path(__file__).resolve().parents[1]/'web/guides/assets.json').read_bytes())
    for name, (_, sha) in art.items():
        assert files['v2/art/'+name] == sha, name
    for code, hero in data.items():
        plan = json.loads((folder/'plans'/hero['file']).read_bytes())
        assert plan['name'].startswith(('01J' if code=='01' else code)+' · ')
        if code=='01':
            assert hero['file']=='01J.build' and hero['campaign']=='01J'
            assert files['plans/01J.build']==files['01j/01J.build']==files['witch/01J.build']
            assert len(hero['previous'])==len(hero['nodes'])==110
            assert len({n[5] for n in hero['nodes']})==110
            assert {n[5] for n in hero['previous']}=={n[5] for n in hero['nodes']}
            assert len({n[5] for n in hero['previous'][:51]} & {n[5] for n in hero['nodes'][:51]})==37
            assert [i for i,n in enumerate(hero['nodes'],1) if n[0]=='Гнездо для самоцвета']==[49,68]
            assert hero['nodes'][48][1]==47 and hero['nodes'][67][1]==67
            assert hero['trials'][:4]==['Здоровье','Бездушная форма','Мана','Проводник некромантии']
            goals=[s['goal'] for s in hero['stages']]
            assert 'шаге 49' in goals[2] and 'шаге 68' in goals[3]
            assert all('79 и 83' not in t and 'Socket}' not in t for t in goals)
            old=json.loads((folder/'plans/MM-07B.build').read_bytes())['passives']
            by_id={s[5]:p['id'] for s,p in zip(hero['previous'],old)}
            assert [by_id[n[5]] for n in hero['nodes']]==[p['id'] for p in plan['passives'][:-8]]
        if code in ('01','06','06R'):
            assert (folder/'witch'/hero['file']).read_bytes()==(folder/'plans'/hero['file']).read_bytes()
            for level in range(1,101):
                def on(obj):
                    lo,hi=obj.get('level_interval',[1,100])
                    return lo<=level<=hi
                live=[s for s in plan['skills'] if on(s)]
                ids={s['id'].split('/')[-1] for s in live}
                assert len(ids)==len(live) and len(ids)+int(code!='01' and level>=66)<=9
                if code=='01':
                    assert ('SkillGemSkewer' in ids) == (level >= 22)
                    if level>=22:
                        skewer=next(g for g in live if g['id'].endswith('/SkillGemSkewer'))
                        linked=[g['id'].split('/')[-1] for g in skewer['support_skills'] if on(g)]
                        expected=['SupportGemLightningInfusion',('SupportGemInspiration' if level<=30 else
                            'SupportGemMartialTempo' if level<=45 else 'SupportGemMartialTempoTwo')]
                        if level>=45:
                            expected.append('SupportGemInspiration' if level<76 else 'SupportGemInspirationTwo')
                        assert linked==expected,(level,linked)
                assert 'SkillGemEarthrend' not in ids
                assert ('SkillGemBladeConduit' in ids)==(level>=31)
                assert ('SkillGemRendingDash' in ids)==(level>=14)
                for gem in live:
                    ids2=[g['id'] for g in gem.get('support_skills',[]) if on(g)]
                    assert len(ids2)==len(set(ids2))<=5
            assert [i for i,p in enumerate(plan['passives'],1) if p['id'].startswith('jewel_slot')]==([49,68] if code=='01' else [65])
            assert all(g['id']!='SkillGemEarthrend' for stage in hero['stages'] for g in stage['skills'])
        if code not in ('02','05'):
            alt=json.loads((folder/'plans'/hero['respec']).read_bytes())
            assert alt['skills']==plan['skills'] and alt['passives'][-8:]==plan['passives'][-8:]
            assert len(alt['passives'])==len(plan['passives'])==len({p['id'] for p in alt['passives']})
            assert sum(p['id'].startswith('jewel_slot') for p in alt['passives'][:110])==(2 if code in ('03','04') else 3)
            maps=data[code if code=='07M' else code[:2]]['maps']
            assert len(maps['nodes'])==len(alt['passives'])-8
            assert len({n[5] for n in maps['nodes']})==len(maps['nodes'])
            for i,(name,prev,x,y,major,node_id) in enumerate(maps['nodes'],1):
                assert alt['passives'][i-1]['additional_text'].splitlines()[0]==f'Шаг {i} · {name}'
                assert (i==1 and prev==0) or (0<prev<i and [prev,i] in maps['edges'])
        route = data['06']['pair'] if code=='07M' else data[code[:2]]
        length = 123 if code.startswith(('06','07')) else 110
        assert len(route['nodes']) == length
        assert len(plan['passives']) == len({p['id'] for p in plan['passives']}) == length+8
        edges = {tuple(sorted(e)) for e in route['edges']}
        assert all(1 <= a < b <= length for a,b in edges)
        for i,(name,prev,x,y,major,node_id) in enumerate(route['nodes'],1):
            assert plan['passives'][i-1]['additional_text'].splitlines()[0] == f'Шаг {i} · {name}'
            assert (i == 1 and prev == 0) or (0 < prev < i and (prev,i) in edges)
        if 'late' in route:
            late = route['late']
            assert sorted(i for i,_ in late) == list(range(1,length+1))
            for i,(cur,prev) in enumerate(late,1):
                if i == 1:
                    assert prev == 0
                else:
                    assert 0 < prev < i and tuple(sorted([cur,late[prev-1][0]])) in edges
        for i,name in enumerate(hero['trials'],1):
            assert plan['passives'][length+i-1]['additional_text'].splitlines()[0] == f'В{i} · {name}'
        assert len(hero['trials']) == 8 and len(hero['stages']) == 8
        assert hero['stages'][4]['goal']!=hero['stages'][5]['goal']
        assert hero['stages'][4]['boss']!=hero['stages'][5]['boss']
        for pos,s in enumerate(hero['stages']):
            if code=='01':
                on_lb=[g for g in s['skills'] if g['key']=='LB']
                assert [g['id'] for g in on_lb]==(['SkillGemSkewer'] if pos else [])
                if pos:
                    assert 'LB' in s['boss']
                if pos>=2:
                    assert on_lb[0]['supports']==['Власть молний','Быстрые атаки I' if pos==2 else 'Быстрые атаки II',
                        'Эффективность I' if pos<7 else 'Эффективность II']
            assert len(s['items']) == 10 and all(s['items'])
            assert all(s[k] for k in ('clear','boss','goal','skills'))
            for gem in s['skills']:
                assert gem['id']+'.webp' in art and len(gem['supports']) <= 5
    # Match each chaos download to its tree and the skills shown for each checkpoint.
    route = data['06']
    for code in ('06','06R'):
        hero = data[code]
        base = json.loads((folder/'plans'/hero['file']).read_bytes())
        for key,slots in [('file',[65]),('pairFile',[49,65]),('lateFile',[76]),('respec',[61,101,106])]:
            alt = json.loads((folder/'plans'/hero[key]).read_bytes())
            assert len(alt['passives']) == len({p['id'] for p in alt['passives']}) == 131
            assert alt['passives'][-8:] == base['passives'][-8:]
            assert [i for i,p in enumerate(alt['passives'],1) if p['id'].startswith('jewel_slot')] == slots
            if key != 'lateFile':
                assert alt['skills'] == base['skills']
            if key == 'pairFile':
                tree = route['pair']
                assert len(tree['nodes']) == len({n[5] for n in tree['nodes']}) == 123
                edges = {tuple(sorted(e)) for e in tree['edges']}
                for i,(name,prev,x,y,major,node_id) in enumerate(tree['nodes'],1):
                    assert (i == 1 and prev == 0) or (0 < prev < i and (prev,i) in edges)
                    assert alt['passives'][i-1]['additional_text'].splitlines()[0] == f'Шаг {i} · {name}'
            if key == 'lateFile':
                assert [p['id'] for p in alt['passives'][:-8]] == [base['passives'][old-1]['id'] for old,_ in route['late']]
            checkpoints = [15,31,45,53,60,65,75,90]
            for level in range(1,101):
                def available(g):
                    lo,hi = g.get('level_interval',[1,100])
                    return lo <= level <= hi
                rows = [g for g in alt['skills'] if available(g)]
                active = {g['id'].split('/')[-1]:[s for s in g.get('support_skills',[]) if available(s)] for g in rows}
                assert len(active) == len(rows) and len(rows)+int(level>=66) <= 9
                assert ('SkillGemSkewer' in active) == (level >= 22)
                assert ('SkillGemBladeConduit' in active) == (level >= 31)
                assert ('SkillGemElementalWeakness' in active) == (45 <= level <= 53)
                assert 'SkillGemEarthrend' not in active
                for name,supports in active.items():
                    ids = {s['id'].split('/')[-1] for s in supports}
                    assert len(ids) == len(supports) <= 5
                    if name in ('SkillGemChargedSlash','SkillGemSkewer','SkillGemSandScour'):
                        assert ('SupportGemChaosInfusion' in ids) == (level >= (66 if key=='lateFile' else 54))
                if level in checkpoints:
                    index = checkpoints.index(level)
                    guide = data['01'] if key=='lateFile' and index in (4,5) else hero
                    shown = {g['id']:g['supports'] for g in guide['stages'][index]['skills']}
                    if level>=66:
                        assert shown.pop('SkillGemBlasphemy')[0] == 'Отчаяние'
                        shown['SkillGemDespair'] = []  # Manual insertion into Blasphemy in the client.
                    links = {k:[g['additional_text'].split(' · ')[0] for g in v] for k,v in active.items()}
                    assert links == shown, (code,key,level,links,shown)
    for code in ('07','07M'):
        checkpoints=[15,31,45,53,60,66,76,90] if code=='07' else [15,31,45,53,60,65,75,90]
        hero=data[code]
        assert files['plans/'+hero['file']]==files['witch/'+hero['file']]
        for key,source in (('file','pairFile'),('respec','respec')):
            plan=json.loads((folder/'plans'/hero[key]).read_bytes())
            original=json.loads((folder/'plans'/data['06R'][source]).read_bytes())
            if code=='07':
                src=Path(__file__).resolve().parents[1]/'web/guides/hybrid-path.json'
                assert plan['passives']==json.loads(src.read_bytes())['passives']
                assert files['plans/'+hero['file']]==files['plans/'+hero['respec']]
            else:
                assert plan['passives']==original['passives']
            for level in range(1,101):
                def available(g):
                    lo,hi=g.get('level_interval',[1,100])
                    return lo <= level <= hi
                swap={i['inventory_id'] for i in plan['inventory_slots'] if available(i)} & {'Weapon2','Offhand2'}
                assert swap==({'Weapon2','Offhand2'} if code=='07' and level>=41 else set())
                rows=[g for g in plan['skills'] if available(g)]
                active={g['id'].split('/')[-1]:[s for s in g.get('support_skills',[]) if available(s)] for g in rows}
                assert len(active)==len(rows) and len(rows)+int(level>=(64 if code=='07' else 66))<=9, (code,level,active)
                for gem,has in [('Skewer',level>=22 and (code!='07' or level<54)),('BladeConduit',level>=31),('SandScour',level<41),
                                ('Eviscerate',level>=41),('Engage',level>=41 and code=='07'),
                                ('WhispersOfTheDamned',level>=76 and code=='07'),
                                ('SnipersMark',level>=41 and code=='07M'),('Convalescence',code=='07' and level>=83)]:
                    assert ('SkillGem'+gem in active)==has, (code,level,gem)
                for v in active.values():
                    assert len({g['id'] for g in v})==len(v)<=5
                if level in checkpoints:
                    source = hero['stages'][checkpoints.index(level)]
                    if level>=83 and code=='07':
                        source = json.loads((folder/'v2/guide-07.json').read_bytes())['stages'][6]['t12']
                    shown={g['id']:g['supports'] for g in source['skills']}
                    if level>=(64 if code=='07' else 66):
                        assert shown.pop('SkillGemBlasphemy')[0]=='Отчаяние'
                        shown['SkillGemDespair']=[]
                    links={k:[g['additional_text'].split(' · ')[0] for g in v] for k,v in active.items()}
                    assert links==shown,(code,key,level,links,shown)
    # A granted action has its own supports but does not occupy a tenth gem slot.
    lich = json.loads((folder/'v2/guide-07.json').read_bytes())
    route=lich['nodes']
    assert [(route[i-1][1],route[i-1][5]) for i in (86,87,88,98)]==[(80,52191),(86,57724),(87,54883),(88,34473)]
    assert not {58016,55101,43893,26598} & {n[5] for n in route[:99]}
    assert route[97][0]=='Спагеттификация'
    assert [i for i,n in enumerate(route,1) if n[0]=='Гнездо для самоцвета']==[49,65,110]
    for i, stage in enumerate(lich['stages']):
        assert ('granted' in stage)==(i>=4)
        if i>=4:
            grant=stage['granted']
            assert grant['id']=='SkillGemTearThroughReality' and grant['key']=='Y'
            assert (folder/'v2/art'/f"{grant['id']}.webp").is_file()
            assert grant['supports']==['Быстрые атаки II','Ускорение перезарядки II']+(['Добивание II'] if i>=5 else [])
            assert all(skill['id']!=grant['id'] for skill in stage['skills'])
    for i,level,xml in [(5,64,'budget/07-act6.xml'),(5,65,'budget/07-65.xml'),(5,66,'budget/07-66.xml'),
                        (6,76,'budget/07-76.xml'),
                        (7,90,'budget/07-budget.xml'),(8,100,'maximum/07-100-ma-wither-event.xml')]:
        doc=ET.parse(folder/'v2'/xml)
        assert doc.find('Build').get('level')==str(level)
        spec = doc.find('Tree/Spec')
        route = lich['peak']['nodes'] if i==8 else lich['budget']['nodes'] if i==7 else lich['nodes'][:{5:80,6:99}[i]]
        roots = {54447,23710}
        asc = {26085,33141,33570,51142}
        if level>=76:
            asc.update([28431,36696])
        if level>=90:
            asc.update([62797,23352])
        assert {n[5] for n in route}|roots|asc == set(map(int,spec.get('nodes').split(','))), xml
        attr = spec.find('Overrides/AttributeOverride')
        for label,key in [('Сила','strNodes'),('Ловкость','dexNodes'),('Интеллект','intNodes')]:
            assert {n[5] for n in route if n[0]==label} == set(map(int,attr.get(key).split(','))), (xml,key)
        groups={s.find('Gem').get('nameSpec'):s for s in doc.findall('Skills/SkillSet/Skill') if s.get('enabled')!='false'}
        tear=groups['Tear Through Reality']
        assert tear.get('source').startswith('Item:') and tear.get('slot')=='Weapon 2'
        assert (tear.get('set1'),tear.get('set2'))==('true','false')
        assert [x.get('nameSpec') for x in tear.findall('Gem')[1:]]==['Rapid Attacks II','Cooldown Recovery II','Culling Strike II']
        plan_name = {5:'07',6:'07',7:'07-200',8:'07-max'}[i]
        plan = json.loads((folder/'plans'/(plan_name+'.build')).read_bytes())
        def live(g):
            lo,hi = g.get('level_interval',[1,100])
            return lo<=level<=hi
        active = {g['id']:[s['id'] for s in g.get('support_skills',[]) if live(s)] for g in plan['skills'] if live(g)}
        assert len(active)==(8 if level>=76 else 7 if level>=66 else 6)
        if level>=76:
            cry=groups['Whispers of the Damned']
            assert (cry.get('set1'),cry.get('set2'))==('true','true')
            assert (cry[0].get('level'),cry[0].get('quality'))==('17','20')
            assert [g.get('nameSpec') for g in cry[1:]]==['Raging Cry']
            assert len(groups['Engage'])==5 and groups['Engage'][4].get('nameSpec')=='Find Weakness'
            curse=next(g for g in plan['skills'] if live(g) and g['id'].endswith('/SkillGemDespair'))
            assert 'Возвышенное проклятие' in curse['additional_text'] and 'Увеличенная область II' in curse['additional_text']
            if level==76:
                for gem in [groups['Eviscerate'][0],groups['Blasphemy'][0],groups['Blasphemy'][1]]:
                    assert (gem.get('level'),gem.get('quality'))==('17','20')
                assert groups['Eviscerate'][5].get('nameSpec')=='Heightened Charges'
                assert (groups['Engage'].get('set1'),groups['Engage'].get('set2'))==('false','true')
                assert (groups['Eviscerate'].get('set1'),groups['Eviscerate'].get('set2'))==('true','false')
        if level>=66:
            assert 'Attrition' not in groups
            assert groups['Eviscerate'][3].get('nameSpec')=='Efficiency II'
            assert groups['Shock and Awe'][3].get('nameSpec')=='Heavy Projectiles II'
            assert groups['Herald of Thunder'][3].get('nameSpec')=='Magnified Area II'
            for name in ('Shock and Awe','Herald of Thunder'):
                assert tuple(groups[name].get(k) for k in ('set1','set2'))==('true','true')
        assert [g.get('nameSpec') for g in groups['Blade Conduit'][1:]] == ['Astral Projection','Find Weakness','Prolonged Duration II','Magnified Area II']
        nested=['Despair','Magnified Area II']
        if level>=76:
            nested.insert(2 if level==76 else 1,'Heightened Curse')
        assert [g.get('nameSpec') for g in groups['Blasphemy'][1:]]==nested
        assert len(lich['stages'][i]['skills'])==(8 if i>=6 else 7)
        for group in groups.values():
            if group.get('source'):
                continue
            main,*links = group
            if main.get('nameSpec')=='Blasphemy':
                main,links=links[0],[]
            assert active.pop(main.get('gemId'))==[s.get('gemId') for s in links], (i,main.attrib)
        assert not active
    assert 'Oblivion Keep' in lich['stages'][5]['gear'][3][2]
    base=json.loads((folder/'plans/07.build').read_bytes())
    def applicable(g,level):
        a,b=g.get('level_interval',[1,100])
        return a<=level<=b
    current=lich['stages'][6]['t12']
    assert [p[5] for p in lich['nodes'][102:110]]==[34006,4061,27491,40377,7554,23039,64770,344]
    assert 53150 not in {p[5] for p in lich['nodes']}
    assert current['granted']['supports'][-1]=='Очищающее пламя'
    assert current['granted']['key']=='Y'
    assert {s['key'] for s in current['skills']}=={'A','X','L1','L2','R1','R2',''}
    icons=json.loads((folder/'v2/catalog.json').read_bytes())['groups']
    for skill in current['skills']+[current['granted']]:
        assert (folder/'v2/art'/(skill['id']+'.webp')).is_file()
        assert all(name in icons and (folder/'v2/art'/(icons[name]+'.webp')).is_file() for name in skill['supports'])
    assert [s['key'] for s in current['skills']]==['A','X','R1','L2','','R2','','L1']
    assert all((folder/'v2/art'/(row[1]+'.webp')).is_file() for row in current['gear']+current['gems'])
    for level in range(83,101):
        links={g['id'].rsplit('/',1)[1]:[s['additional_text'] for s in g.get('support_skills',[]) if applicable(s,level)]
               for g in base['skills'] if applicable(g,level)}
        cards={g['id']:g['supports'] for g in current['skills']}
        assert cards.pop('SkillGemBlasphemy')==['Отчаяние','Увеличенная область II','Возвышенное проклятие']
        assert links==dict(cards,SkillGemDespair=[]) and len(links)==8
        assert links['SkillGemEviscerate'][2]=='Разъярение II'
        assert all(links['SkillGem'+k][3]=='Губительное прикосновение' for k in ('ShockAndAwe','HeraldOfThunder'))
        assert links['SkillGemConvalescence']==['Ускорение перезарядки II','Продление II','Ясность ума I','Точность I']
        from_slots=[g for g in base['inventory_slots'] if applicable(g,level)]
        for slot,row in zip(('Weapon1','Offhand1','BodyArmour1','Helm1','Gloves1','Boots1','Belt1','Amulet1','Ring1','Ring2'),current['gear']):
            assert [g['additional_text'].splitlines()[0] for g in from_slots if g['inventory_id']==slot]==[row[0]]
    for level in (64,65,66,75,76,79,82):
        links={g['id'].rsplit('/',1)[1]:[s['additional_text'].split(' · ')[0] for s in g.get('support_skills',[])
               if applicable(s,level)] for g in base['skills'] if applicable(g,level)}
        cards={g['id']:g['supports'][:] for g in lich['stages'][6 if level>=76 else 5]['skills']}
        assert cards['SkillGemEviscerate'][3:]==['Сияние Иш']+(['Возвышенные заряды'] if level>=76 else [])
        assert ('SkillGemWhispersOfTheDamned' in links)==(level>=76)
        assert len(links['SkillGemEngage'])==(4 if level>=76 else 3)
        if level<66:
            cards['SkillGemEviscerate'][2]='Эффективность I'
            assert cards.pop('SkillGemShockAndAwe') and cards.pop('SkillGemHeraldOfThunder')
            cards['SkillGemAttrition']=[]
        if level==64:
            cards['SkillGemEviscerate']=cards['SkillGemEviscerate'][:3]
        assert cards.pop('SkillGemBlasphemy')==['Отчаяние','Увеличенная область II']+(['Возвышенное проклятие'] if level>=76 else [])
        assert links==dict(cards,SkillGemDespair=[])
        assert links['SkillGemTimeOfNeed']==['Ускорение перезарядки II','Точность I','Каннибализм I']
        if level<66:
            assert links['SkillGemAttrition']==[]
        else:
            assert 'SkillGemAttrition' not in links and 'SkillGemShockAndAwe' in links
        slots=[v for v in base['inventory_slots'] if applicable(v,level) and v['inventory_id']!='Flask1']
        assert len(set(v['inventory_id'] for v in slots))==len(slots)==12
        if level<=79:
            assert 'Oblivion Keep' in next(v['additional_text'] for v in slots if v['inventory_id']=='Helm1')
        else:
            assert '403' in next(v['additional_text'] for v in slots if v['inventory_id']=='Helm1')
    storm_plans = {'10.build','10-90.build','10-target.build'}
    with zipfile.ZipFile(folder/'plans/liches.zip') as archive:
        assert set(archive.namelist()) == storm_plans | {key+suffix+'.build' for key in ('07','06RJ') for suffix in ('','-200','-max')}
        for filename in archive.namelist():
            assert digest(archive.read(filename)) == files['plans/'+filename]
    for variant,skill in [('chain','Eviscerate'),('thunder','Herald of Thunder')]:
        tree=ET.parse(folder/'v2/budget'/f'07-66-{variant}.xml')
        groups={s[0].get('nameSpec'):[g.get('nameSpec') for g in s[1:]]
                for s in tree.findall('Skills/SkillSet/Skill') if s.get('enabled')!='false'}
        assert ('Attrition' in groups)==(variant=='chain')
        assert groups['Eviscerate'][3]=="Esh's Radiance"
        assert groups[skill][-1]=='Living Lightning II'
        assert groups[skill][0]=='Lightning Attunement'
    campaign = ET.parse(folder/'v2/budget/07-act6.xml')
    assert campaign.find('Build').get('level')=='64'
    assert len(campaign.findall('Items/Item'))==14
    assert len(campaign.findall('Tree/Spec/Sockets/Socket'))==2
    gems = {s.find('Gem').get('nameSpec'):s for s in campaign.findall('Skills/SkillSet/Skill') if not s.get('source')}
    assert len(gems)==6 and gems['Engage'].find('Gem').get('level')=='14'
    assert gems['Eviscerate'].find('Gem').get('quality')=='20'
    assert gems['Engage'].get('set1')=='false' and gems['Eviscerate'].get('set2')=='false'
    for f in folder.rglob('*.xml'):
        assert ET.parse(f).getroot().tag=='PathOfBuilding2', f
    for f in folder.rglob('*.zip'):
        with zipfile.ZipFile(f) as z:
            assert not z.testzip() and len(set(z.namelist()))==len(z.namelist())
    for name in ('guide','witch'):
        text=(folder/name/'index.html').read_text(encoding='utf-8')
        assert 'OLD_PATH' not in text and 'location.replace' in text
    validate_comparison(folder)
    required = {'01J','06RJ','07','MM-01B','MM-02A','MM-03B','MM-06B','MM-03B-jewels','MM-06B-jewels',
                '01J-200','06RJ-200','07-200','08-200','09-200','01J-max','06RJ-max','07-max'}
    with zipfile.ZipFile(folder/'plans/current.zip') as archive:
        assert set(archive.namelist()) == storm_plans | {f+'.build' for f in required}
        for filename in archive.namelist():
            assert digest(archive.read(filename)) == files['plans/'+filename]
            doc = json.loads(archive.read(filename))
            assert doc['link'].startswith('https://xavoks-oura.jo3.org/poe2/#')
            for level in range(1,101):
                def available(row):
                    a,b=row.get('level_interval',[1,100])
                    return a<=level<=b
                skills=[g for g in doc['skills'] if available(g)]
                assert 0<len(skills)==len({g['id'] for g in skills})<=9,(filename,level)
                for gem in skills:
                    links = [g['id'] for g in gem.get('support_skills',[]) if available(g)]
                    assert len(links)==len(set(links))<=5,(filename,level,gem['id'])
                if filename.startswith(('MM-01B','MM-02A','MM-03B','MM-06B')):
                    for gem,minimum in [('ShadowAssault',14),('ShadowExtraction',22),('Eclipse',52),('RendingDash',14),('WindDancer',10)]:
                        assert not any(g['id'].endswith('/SkillGem'+gem) and level<minimum for g in skills)
    print('Local files verified:', len(files), flush=True)
    return files

def online(url, files):
    root=urlsplit(url)
    assert root.scheme=='https' and root.hostname and root.path.endswith('/')
    assert not root.query and not root.fragment and not root.username
    checks=list(files.items())+[('',files['index.html']), ('witch/',files['witch/index.html']), ('guide/',files['guide/index.html'])]
    checks += [('compare/', files['compare/index.html'])]
    checks += [(k+'?'+files[k][:10], files[k]) for k in ('v2/guide.js','v2/guide.css','v2/catalog.json')]
    def worker(part):
        connection=http.client.HTTPSConnection(root.hostname, root.port, timeout=16)
        try:
            for name,sha in part:
                for attempt in range(3):
                    try:
                        connection.request('GET',root.path+quote(name,safe='/?='),headers={'Cache-Control':'no-cache','Accept-Encoding':'identity'})
                        response=connection.getresponse()
                        body=response.read()
                        assert response.status==200 and digest(body)==sha,(name,response.status,len(body))
                        break
                    except (OSError,http.client.HTTPException,AssertionError):
                        connection.close()
                        if attempt==2:
                            raise
        finally:
            connection.close()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(worker,[checks[i::4] for i in range(4)]))
    print('HTTPS 200, SHA-256 matches:',len(checks))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--url')
    args=parser.parse_args()
    manifest=validate(args.folder)
    if args.url:
        online(args.url,manifest)
