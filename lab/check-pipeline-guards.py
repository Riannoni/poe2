"""Offline archive regression and failure injection for historical pipeline guards."""
import argparse
import ast
import copy
import csv
import ctypes
import ctypes.util
import json
import math
from pathlib import Path
import re
import subprocess
import shutil
import sys
import tempfile
import zipfile

REPO = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--report', type=Path, help='Optional path for the JSON report')
REPORT = parser.parse_args().report
checks = []


def note(name, **details):
    checks.append(dict(name=name, status='pass', **details))
    print('PASS', name, details or '')


def run(script, *args, success=True):
    result = subprocess.run([sys.executable, str(REPO / 'lab' / script), *map(str, args)], text=True, capture_output=True)
    assert (result.returncode == 0) == success, (script, result.returncode, result.stdout[-2000:], result.stderr[-2000:])
    return result


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def unzip_json(archive, target, all_files=False):
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            assert '/' not in info.filename and '\\' not in info.filename, info.filename
            if all_files or info.filename.endswith('.json'):
                (target / info.filename).write_bytes(z.read(info))


with tempfile.TemporaryDirectory(prefix='poe2-guard-regression-') as tmp:
    root = Path(tmp)
    v09in, v09out = root / 'v09-in', root / 'v09-out'
    unzip_json(REPO / 'lab/results/v0.9/native-results.zip', v09in, all_files=True)
    run('pack-v09.py', v09in, v09out)
    for name in ('summary.csv', 'transfer.csv', 'adapt.csv', 'payoff.csv', 'donors.csv', 'donor-actions.csv'):
        before = read_csv(REPO / 'lab/results/v0.9' / name)
        after = read_csv(v09out / name)
        assert len(before) == len(after), name
        for old, new in zip(before, after):
            assert old == {key: new[key] for key in old}, (name, old.get('id'), old.get('case'))
    assert json.loads((v09out / 'pob-codes.json').read_text()) == json.loads((REPO / 'lab/results/v0.9/pob-codes.json').read_text())
    count = 0
    for name in ('transfer.csv', 'adapt.csv', 'payoff.csv'):
        for row in read_csv(v09out / name):
            count += 1
            assert row['accepted'] == row['valid'], (name, row['id'], row['case'])
            assert {'fit', 'compatible', 'warnings', 'rejection_reason'} <= row.keys()
    note('v09 archive decisions and all old CSV fields unchanged', scenarios=count, selected_builds=7, codes=44)

    tree = ast.parse((REPO / 'lab/pack-v09.py').read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'acceptance')
    scope = {'math': math}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), '<acceptance>', 'exec'), scope)
    acceptance = scope['acceptance']
    baseline = {'valid': True, 'case': 'weapon-top-level', 'fit': True, 'warnings': [], 'metrics': {'TotalDPS': 100}}
    assert acceptance(baseline)['accepted']
    for key, value, reason in [('fit', False, 'fit_not_passed'), ('compatible', False, 'compatible_not_passed'), ('warnings', ['synthetic'], 'item_warnings'), ('valid', False, 'metrics_not_valid')]:
        row = copy.deepcopy(baseline)
        row[key] = value
        decision = acceptance(row)
        assert decision == {'accepted': False, 'rejection_reason': reason}, (key, decision)
    missing = copy.deepcopy(baseline)
    del missing['fit']
    assert acceptance(missing) == {'accepted': False, 'rejection_reason': 'fit_not_recorded'}
    note('individual failed or missing recorded gates reject')

    modified = None
    for path in v09in.glob('payoff-v09*.json'):
        data = json.loads(path.read_text())
        for row in data['results']:
            if row['id'] == 'MM-07B' and row['case'] == 'weapon-top-level':
                row.update(fit=False, compatible=False, warnings=['synthetic unparsed modifier'])
                path.write_text(json.dumps(data))
                modified = path
                break
    assert modified
    badout = root / 'v09-rejected-winner'
    run('pack-v09.py', v09in, badout)
    winner = next(r for r in read_csv(badout / 'summary.csv') if r['id'] == 'MM-07B')
    assert winner['top_case'] == 'weapon-top-crit', winner
    rejected = next(r for r in read_csv(badout / 'payoff.csv') if r['id'] == 'MM-07B' and r['case'] == 'weapon-top-level')
    assert rejected['accepted'] == 'False' and rejected['fit'] == 'False' and rejected['compatible'] == 'False'
    assert 'synthetic unparsed modifier' in rejected['warnings']
    assert set(rejected['rejection_reason'].split('; ')) == {'fit_not_passed', 'compatible_not_passed', 'item_warnings'}
    note('rejected higher-DPS candidate cannot win summary', replacement=winner['top_case'])
    data = json.loads(modified.read_text())
    data['errors'] = [{'error': 'synthetic caught native failure'}]
    modified.write_text(json.dumps(data))
    run('pack-v09.py', v09in, root / 'v09-failed-report', success=False)
    note('packer refuses nonempty native errors')

    modelin = root / 'v06-model'
    for archive in ('native-audit.zip', 'native-special.zip'):
        unzip_json(REPO / 'lab/results/v0.6' / archive, modelin)
    run('model-v06.py', modelin)
    mappings = [('rotation-v06.csv', 'rotation.csv'), ('defence-v06.csv', 'defence.csv'), ('dagger-crossover.csv', 'dagger-crossover.csv')]
    total = 0
    for generated, archived in mappings:
        actual = read_csv(modelin / generated)
        expected = read_csv(REPO / 'lab/results/v0.6' / archived)
        assert actual == expected, generated
        total += len(actual)
    note('v06 positive-regeneration archive unchanged', rows=total, rotation_scenarios=88)

    tree = ast.parse((REPO / 'lab/model-v06.py').read_text())
    scope = {'math': math, 're': re, 'json': json, 'special': {}}
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef)], type_ignores=[]), '<model>', 'exec'), scope)
    base = {'ManaUnreserved': 100, 'ManaRegenRecovery': -5, 'ManaCost': 10, 'Speed': 2, 'TotalDPS': 200}
    scope['audit'] = {'MM-03B': {'base': base}}
    negative = scope['sim']('MM-03B', {'mode': 'direct', 'move': .2})
    assert json.loads(negative['actions'])['primary'] == 8, negative
    assert negative['min_mana_pct'] == 0 and negative['stalls'] > 0 and negative['dps'] == 13.33, negative
    base['ManaRegenRecovery'] = 0
    zero = scope['sim']('MM-03B', {'mode': 'direct', 'move': .2})
    assert json.loads(zero['actions'])['primary'] == 10 and zero['dps'] == 16.67, zero
    note('negative regeneration drains mana, clamps at zero, and reduces paid attacks', negative_casts=8, zero_regen_casts=10)

    # Execute the real Lua bodies with a controlled failing native-load stub.
    # This tests caught exceptions, report writing and exit propagation together.
    lua_command = shutil.which('luajit') or shutil.which('lua5.4') or shutil.which('lua')
    library = ctypes.util.find_library('lua5.4')
    assert lua_command or library, 'Lua executable or liblua5.4 required for fault-injection checks'
    lua = ctypes.CDLL(library) if library else None
    if lua is not None:
        lua.luaL_newstate.restype = ctypes.c_void_p
        lua.luaL_openlibs.argtypes = [ctypes.c_void_p]
        lua.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lua.lua_pcallk.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_longlong, ctypes.c_void_p]
        lua.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        lua.lua_tolstring.restype = ctypes.c_char_p
        lua.lua_close.argtypes = [ctypes.c_void_p]

    def execute_lua(code):
        if lua_command:
            result = subprocess.run([lua_command, '-'], input=code, text=True, capture_output=True)
            assert result.returncode == 0, (result.stdout, result.stderr)
            return
        state = lua.luaL_newstate()
        lua.luaL_openlibs(state)
        try:
            result = lua.luaL_loadstring(state, code.encode())
            if not result:
                result = lua.lua_pcallk(state, 0, 0, 0, 0, None)
            assert result == 0, lua.lua_tolstring(state, -1, None).decode()
        finally:
            lua.lua_close(state)

    for name in ('melee-transfer-v09', 'melee-adapt-v09', 'melee-payoff-v09'):
        body = (REPO / 'lab' / (name + '-body.lua')).read_text()
        if name != 'melee-transfer-v09':
            body = (REPO / 'lab/melee-adapt-v09-helpers.lua').read_text() + '\n' + body
        for failed in (False, True):
            prefix = '''
local wrote=false
local status=nil
local ids=IDS
local function include() return true end
local function read() return '' end
local function write() wrote=true end
local function frame() end
local function mainName() return 'dummy' end
local function standard() error('injected native load failure') end
local loadBuildFromXML=standard
local json={decode=function() return {cases={}} end,encode=function(r) assert(#r.errors==EXPECTED_ERRORS);return '{}' end}
print=function() end
io.open=function() return nil end
os.exit=function(n) status=n;error('__INTERCEPTED_EXIT__',0) end
local ok,message=pcall(function()
'''.replace('IDS', "{'SYNTHETIC'}" if failed else '{}').replace('EXPECTED_ERRORS', '1' if failed else '0')
            suffix = '\nend)\nassert(wrote)\n' + ("assert(not ok and status==1 and message=='__INTERCEPTED_EXIT__')" if failed else 'assert(ok and status==nil)')
            execute_lua(prefix + body + suffix)
    note('three real Lua bodies write caught errors then exit1; successful controls do not exit', cases=6, runtime=('Lua executable' if lua_command else 'liblua5.4') + ' stubbed native load; no server jobs')

    body = (REPO / 'lab/melee-adapt-v09-helpers.lua').read_text() + '\n' + (REPO / 'lab/melee-adapt-v09-body.lua').read_text()
    prefix = '''
local wrote=false
local status=nil
local ids={'SYNTHETIC'}
local function include() return true end
local function read() return '' end
local function write() wrote=true end
local function frame() end
local function mainName() return 'dummy' end
local function standard() end
local function setConfig() end
local function setSupports() end
local function valid() return true end
local function dagger() return true end
local function select() return {FireResist=75,ColdResist=75,LightningResist=75,ChaosResist=75,HitChance=100,netNoLeech=100} end
local build={spec={nodes={}}}
local json={decode=function() return {cases={}} end,encode=function(r) assert(#r.errors==1 and r.errors[1].phase=='keystone');return '{}' end}
print=function() end
io.open=function() return nil end
os.exit=function(n) status=n;error('__INTERCEPTED_EXIT__',0) end
local ok,message=pcall(function()
'''
    execute_lua(prefix + body + "\nend)\nassert(wrote and not ok and status==1 and message=='__INTERCEPTED_EXIT__')")
    note('unexpected nested keystone failure reaches the same nonzero exit gate')

if REPORT:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({'status': 'pass', 'checks': checks}, ensure_ascii=False, indent=2) + '\n')
print('ALL_PASS', len(checks))
