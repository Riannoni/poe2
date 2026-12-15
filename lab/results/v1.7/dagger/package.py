"""Pack only verified exports, using stable names and no host paths."""
from pathlib import Path
import json,subprocess,sys,zipfile,xml.etree.ElementTree as ET
here=Path(__file__).resolve().parent
assert len(sys.argv)==3
files={}
for i,path in enumerate(map(Path,sys.argv[1:])):
    rows=json.loads((path/('choir.json' if i else 'rows.json')).read_bytes())
    ids=[r['id']+'-'+r['tag'] for r in rows if r['valid'] and r['tag'] not in ('ref','slow')]
    subprocess.run([sys.executable,str(here.parents[2]/'validate-reimport-audit-v11.py'),
                    str(path/'audit.json'),'--ids',','.join(ids)],check=True)
    files['choir-audit.json' if i else 'audit.json']=(path/'audit.json').read_bytes()
    files['choir.json' if i else 'rows.json']=(path/('choir.json' if i else 'rows.json')).read_bytes()
    for name in ids:
        xml=(path/(name+'.xml')).read_bytes()
        doc=ET.fromstring(xml)
        active={s.find('Gem').get('nameSpec') for s in doc.findall('.//SkillSet/Skill') if s.get('enabled')!='false' and s.find('Gem') is not None}
        assert 'Grim Bargain' not in active
        assert 'Shadow Assault' in active
        assert xml.count(b'Rune: Greater Inspiration Rune')==(3 if name.startswith('MM-02A') else 0)
        files[name+'.xml']=xml
assert all(b'/home/' not in data and b'@' not in data for data in files.values())
with zipfile.ZipFile(here/'profiles.zip','w') as archive:
    for name,data in sorted(files.items()):
        archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
