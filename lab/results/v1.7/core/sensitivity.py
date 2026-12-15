"""Alternative timer rules, same seed. Only change the indicated condition."""
from pathlib import Path
import csv, subprocess, re
src=Path('combat.cpp').read_text()
assert 'next=t+step;' in src and 'if(success&&' in src
def select_scene(s):
 return re.sub(r'for\(auto scene:vector<Scene>.*?\)\{','for(auto scene:vector<Scene>{{"still",4,0,0,1,0},{"move",4,1,0,1,0}}){',s,count=1)
lines=Path('study.in').read_text().splitlines()
assert len(lines)==85*29
with open('sensitivity.csv','w') as fout:
 w=csv.writer(fout,lineterminator='\n')
 w.writerow('tag scene rule total se main extra firstHitP50 hitBy5 risk riskHalf'.split())
 for rule,code in [('keep',src.replace('if(rain>0){end=', 'if(rain>0){bool fresh=t>end;end=').replace('next=t+step;','if(fresh)next=t+step;')),('immune',src.replace('if(success&&','if(false&&success&&'))]:
  Path('test.cpp').write_text(select_scene(code))
  subprocess.run(['g++','-std=c++17','-O3','test.cpp','-o','test'],check=True)
  inp=''.join('\n'.join(lines[i:i+29])+'\n' for i in range(0,len(lines),29) if (float(lines[i].split()[3])>0 if rule=='keep' else int(lines[i].split()[1])==0))
  out=subprocess.run(['./test'],input=inp,capture_output=True,check=True,text=True)
  for a in csv.DictReader(out.stdout.splitlines()):
   w.writerow([a['tag'],a['scene'],rule]+[a[k] for k in 'total se main extra hitP50 hitBy5 riskMana riskHalf'.split()])
