local rows,errors={},{}
local function scalarOutput()
 local r={};for k,v in pairs(build.calcsTab.mainOutput) do
  if type(k)=='string' and (type(v)=='number' and v==v and math.abs(v)<math.huge or type(v)=='boolean' or type(v)=='string') then r[k]=v end
 end;return r
end
local function supportProof(g)
 local r={}
 for j,a in ipairs(g.displaySkillList or {}) do
  local idx=group(g.gemList[1].nameSpec);build.mainSocketGroup=idx;g.mainActiveSkill=j;frame()
  local actual={};for _,e in ipairs(a.effectList or {}) do if e.grantedEffect.support then actual[#actual+1]=e.grantedEffect.name end end
  local triggered=a.triggeredBy
  r[#r+1]={index=j,name=a.activeEffect.grantedEffect.name,id=a.activeEffect.grantedEffect.id,supports=actual,output=scalarOutput(),triggeredBy=triggered and triggered.grantedEffect and triggered.grantedEffect.name or nil,triggeredByKeys=triggered and (function() local k={};for key,value in pairs(triggered) do if type(value)~='table' and type(value)~='function' then k[key]=value end end;return k end)() or nil}
 end
 return r
end
local profiles={{id='MM-07B',mode='practical90'},{id='MM-03B',mode='practical90'},{id='MM-01B',mode='practical90'},{id='MM-02A',mode='ideal100'}}
local cases={'baseline','manual','blasphemy','blasphemy-no-herald','crit','crit-no-herald','ailment-no-herald'}
for _,rec in ipairs(profiles) do
 for _,case in ipairs(cases) do
  local ok,err=xpcall(function()
   loadBuildFromXML(read('/out/input/'..rec.id..'-'..rec.mode..'.xml'),rec.id..'/'..case);frame()
   local isDagger=dagger(rec.id);local main=isDagger and 'Shadow Assault' or 'Charged Slash';local curse=isDagger and 'Despair' or 'Elemental Weakness'
   local before=select(main);local cfg=config();local beforeSlots
   if case:find('no%-herald') then local _,g=group('Herald of Thunder');if g then g.enabled=false;build.skillsTab:ProcessSocketGroup(g);frame() end end
   if case~='baseline' then
    local gem=case=='manual' and curse or case:find('blasphemy') and 'Blasphemy' or case:find('ailment') and 'Cast on Elemental Ailment' or 'Cast on Critical'
    local text=gem..' 20/0  1'
    if gem~=curse then text=text..'\n'..curse..' 20/0  1' end
    if case=='manual' then text=text..'\nHeightened Curse 1/0  1\nEfficiency II 1/0  1\nProlonged Duration II 1/0  1\nRapid Casting II 1/0  1' end
    build.skillsTab:PasteSocketGroup(text);frame()
   end
   local groupReports={}
   for _,g in ipairs(build.skillsTab.socketGroupList) do
    local n=g.gemList[1] and g.gemList[1].nameSpec
    if g.enabled~=false and (n==curse or n=='Blasphemy' or n=='Cast on Critical' or n=='Cast on Elemental Ailment') then
     groupReports[#groupReports+1]={name=n,source=g.source,gems=(function() local list={};for _,gem in ipairs(g.gemList) do list[#list+1]={name=gem.nameSpec,level=gem.level,reqLevel=gem.reqLevel,reqStr=gem.reqStr,reqDex=gem.reqDex,reqInt=gem.reqInt,known=not not gem.gemData} end;return list end)(),effects=supportProof(g)}
    end
   end
   local after=select(main);build.skillsTab:UpdateGlobalGemCountAssignments()
   local slots={used=GlobalGemAssignments.GemGroupCount,limit=build.calcsTab.mainEnv.player.modDB:Sum('BASE',nil,'SkillSlots')}
   rows[#rows+1]={id=rec.id,mode=rec.mode,case=case,before=before,after=after,skillSlots=slots,groups=groupReports,mainOutput=scalarOutput()}
   print('PROBE13',rec.id,rec.mode,case,after.TotalDPS,after.SpiritUnreserved,slots.used)
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=rec.id,mode=rec.mode,case=case,error=err};print('PROBE13_ERROR',rec.id,case,tostring(err)) end
 end
end
write('/out/automation-probe-v13.json',json.encode({engineCommit='3d6df1a6600976d50131baa5698e606f31e51db5',results=rows,errors=errors},{indent=true})..'\n')
if #errors>0 then os.exit(1) end
