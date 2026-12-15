-- Run from pinned PoB src, mount lab as /lab/lab and working dir with 5 input XML as /out.
local function file(p) local f=assert(io.open(p));local x=f:read('*a');f:close();return x end
local code=file('/lab/lab/common-v06.lua')..'\n'..assert(file('/lab/lab/automation-transfer-v13-body.lua'):match('^(.-)for _,id in ipairs%(builds%) do'))
assert(loadstring(code..[====[
for _,r in ipairs(json.decode(read('/out/cases.json'))) do
 local id=r.id
 local tag=r.tag
 local filename=id..'-'..tag..'.xml'
 local main=dagger(id) and 'Shadow Assault' or 'Charged Slash'
 local raw=read('/out/'..filename)
 local n=0
 raw=raw:gsub('level="16" nameSpec="([^"]+)"',function(s)
    if s=='Blasphemy' or s=='Despair' or s=='Enfeeble' or s=='Elemental Weakness' then
      n=n+1;return 'level="18" nameSpec="'..s..'"'
    end
    return 'level="16" nameSpec="'..s..'"'
 end)
 assert(n==2,filename)
 newBuild();loadBuildFromXML(raw,id);frame()
 local m=select(main);local req=requirements(main)
 assert(req.ok and m.Int>=137 and m.SpiritUnreserved==r.free and m.EnergyShield==r.es and m.Life==r.life and m.Mana==r.mana and m.PhysicalMaximumHitTaken==r.phys and math.min(m.FireResist,m.ColdResist,m.LightningResist,m.ChaosResist)==75,filename)
 r.old=r.dps; r.dps=m.TotalDPS;r.combined=m.CombinedDPS
 if tag=='curse' then
   for _,nr in ipairs({1,5,10}) do setConfig({conditionEnemyCriticalWeakness=true,enemyCriticalWeaknessStacks=nr});r['crit'..nr]=snap().TotalDPS end
   setConfig({conditionEnemyCriticalWeakness=false,enemyCriticalWeaknessStacks=0});m=select(main)
 end
 build.notesTab.controls.edit:SetText('Вторая рука · '..id..' · 90. Проклятие и «Богохульство» 18-го уровня. Условие действия — находиться в радиусе ауры. Изменения экипировки и сопоставление ротаций приведены в гайде. В расчёте нет заранее набранных зарядов критической уязвимости. Порог физического удара без прибавки за «Слабость».')
 write('/out/'..filename,assert(build:SaveDB(filename)))
 auditManifest(id..'-'..tag,filename,main,m)
 rows[#rows+1]=r
 print('AURA18',id,tag,m.TotalDPS,req.ok,m.Int);io.stdout:flush()
 write('/out/results.json',json.encode({rows=rows,errors=errors}))
 write('/out/audit-inputs.json',json.encode(audits))
end
]====],'aura18'))()
