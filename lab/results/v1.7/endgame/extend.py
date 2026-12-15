from pathlib import Path
s=Path('native.lua').read_text().replace("'/out/cases.json'","'/out/additional.json'").replace("'/out/inputs.json'","'/out/adjustments.json'")
s=s.replace(" probe(row,'mastery')"," if row.mode=='jack' then assert(build.calcsTab.mainEnv.grantedPassives[16618]) end\n probe(row,'mastery')")
Path('extra.lua').write_text(s)
