"""The 1.13 campaign uses the original 1.12 passive route to isolate the gem changes."""
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
import zipfile

folder = Path(os.environ['R'])/'lab/results'
with zipfile.ZipFile(folder/'v1.13/campaign/evidence.zip') as archive:
    prepare = archive.read('prepare.py').decode()
exec(compile(prepare,'campaign/prepare.py','exec'))
tree = ET.parse('65.xml')
tree.find('Build').set('level','66')
tree.write('66.xml',encoding='utf-8')
shutil.copyfile(folder/'v1.12/attacks/06-MODEL-heart-full-Skewer9.xml','06.xml')
shutil.copyfile(folder/'v1.13/rupture/06R-MODEL-rupture-full-Skewer9.xml','06R.xml')
