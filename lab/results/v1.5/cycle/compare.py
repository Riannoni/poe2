"""Compare real level-18 setups with the shared event model. Python 3.10+."""
import csv
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE.parents[1]/'v1.4/cycle'))
from model import simulate

TRIALS=json.loads(gzip.decompress((HERE/'trials.json.gz').read_bytes()))


def panel(test, trial):
    v = dict(test['panel'], strike=trial['strike'], shade=trial['shade'], limit=3)
    if 'finalSpeed' in trial:
        v['finalSpeed'] = trial['finalSpeed']
    return v


def run(test,trial,seconds,retreat,route):
    b = panel(test,trial)
    return simulate('v15',test['id'],route,seconds,retreat,custom={'boss':b})


def calc():
    out,events = [],[]
    for key,test in sorted(TRIALS.items()):
        assert test['costs']['valid'] or test['style']=='focus'
        for name, trial in sorted(test['trials'].items()):
            assert trial['ok']
            if name=='control':
                continue
            assert len(trial['supports'])==4 and trial['strike']['level']==18
            for seconds,retreat in ((30,1),(5,1),(60,1),(30,2),(30,0)):
                record=dict(setup=key,swap=name,seconds=seconds,movePct=20*retreat,valid=trial['valid'],
                    manaNet=round(trial['net'],2),opening=trial['opening'],
                    rate=round(trial['strike']['Speed'],4),
                    finisherRate=round(trial.get('finalSpeed',trial['strike']['Speed']),4),
                    dashRate=round(trial['shade']['Speed'],4))
                for route in ['hands','pair','three','fresh','locked','shroud','full','eclipse1']:
                    v = run(test, trial, seconds,retreat,route)
                    record[route]=v['dps']
                    if seconds==30 and retreat==1:
                        events.append(dict(setup=key,swap=name,route=route,dps=v['dps'],
                            strikes=v['main'],dashes=v['shade'],other=v['other'],
                            spent=v['manaCost'],minMana=v['minMana'],delayed=v['lateShade'],
                            waits=v['wait'],events=v['events']))
                assert record['hands']<=record['pair']<=record['three']
                assert record['locked']<=record['fresh']<=record['three']
                out.append(record)
    return out,events


def save(name,rows):
    with (HERE/name).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    rows,events=calc()
    save('comparison.csv',rows)
    save('events.csv',events)
    for r in rows:
        if r['seconds']==30 and r['movePct']==20:
            print(*(r[k] for k in ['setup','swap','valid','manaNet','pair','three','fresh','locked','shroud','full']))
    print(len(rows),len(events))
