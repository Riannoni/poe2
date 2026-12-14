-- Curse delivery is a separate choice: manual full magnitude or aura plus a
-- real reservation trade. No addition of unrelated hit/proc DPS.
local inputs=assert(json.decode(read('/out/finish-inputs.json')))
local rows,errors,picks={},{},{}
local function boss(id)return dagger(id) and 'Viper Strike' or 'Charged Slash' end
local function disable(name)
 local _,g=group(name);if g then g.enabled=false;build.skillsTab:ProcessSocketGroup(g) end;frame()
end
local function eligible(m)
 return valid(m) and m.FireResist>=75 and m.ColdResist>=75 and m.LightningResist>=75 and m.ChaosResist>=75 and (m.HitChance or 0)>=99 and m.netNoLeech>=20
end
local function reset(rec)
 loadBuildFromXML(read(rec.path),rec.id);frame();disableCurses();disable('Blasphemy');select(boss(rec.id))
end
local function soulMeridian()
 local slot=assert(build.itemsTab.slots.Amulet)
 local item=new('Item'):Item(assert(build.itemsTab.items[slot.selItemId]):BuildRaw())
 for i=#item.enchantModLines,1,-1 do if item.enchantModLines[i].line:match('^Allocates ') then table.remove(item.enchantModLines,i) end end
 assert(not build.spec.allocNodes[52971],'Soul Meridian already allocated')
 item.enchantModLines[#item.enchantModLines+1]={line='Allocates The Soul Meridian',enchant=true}
 item:BuildAndParseRaw();build.itemsTab:AddItem(item,true);slot:SetSelItemId(item.id);frame()
 assert(build.calcsTab.mainEnv.grantedPassives[52971],'missing Soul Meridian')
end
local function enabled(name)
 local _,g=group(name);return g and g.enabled~=false or false
end
local function clarityOneOnConvalescence()
 local _,g=group('Convalescence');assert(g and g.enabled~=false,'missing active Convalescence')
 for i=#g.gemList,2,-1 do
  if g.gemList[i].nameSpec=='Clarity I' or g.gemList[i].nameSpec=='Clarity II' then table.remove(g.gemList,i) end
 end
 g.gemList[#g.gemList+1]={nameSpec='Clarity I',level=1,quality=0,enabled=true,count=1,enableGlobal1=true,enableGlobal2=true}
 build.skillsTab:ProcessSocketGroup(g);frame()
 local gem=g.gemList[#g.gemList]
 assert(gem.supportEffect and next(gem.supportEffect.isSupporting or {}),'Clarity I did not support Convalescence')
end
local function deliveryMode(id,mode)
 soulMeridian()
 assert(enabled('Convalescence'),'recovery baseline lacks Convalescence')
 if mode=='soul-meridian-replace-banner' then
  assert(not dagger(id),'banner mode is for swords')
  assert(enabled('War Banner') or enabled('Herald of Thunder'),'no offensive reservation to replace')
  disable('War Banner');disable('Herald of Thunder')
  assert(enabled('Time of Need'),'Time of Need must be preserved')
  return {keepRecovery=true,removed={'previous amulet anoint','War Banner or Herald of Thunder'},tradeoff='Gives up the previous anoint and the replaced offensive reservation; preserves Time of Need, Convalescence and their supports.'}
 elseif mode=='soul-meridian-replace-grim-bargain' then
  assert(dagger(id) and enabled('Grim Bargain'),'missing dagger Grim Bargain')
  disable('Grim Bargain');assert(enabled('Time of Need'),'Time of Need must be preserved')
  return {keepRecovery=true,removed={'previous amulet anoint','Grim Bargain'},tradeoff='Gives up the previous anoint, Darkness regeneration and increased Darkness consumption effect; preserves both recovery skills. Eclipse sustain is not preserved.'}
 elseif mode=='soul-meridian-replace-time-clarity1' then
  assert(dagger(id) and enabled('Grim Bargain') and enabled('Time of Need'),'missing dagger recovery baseline')
  disable('Time of Need');clarityOneOnConvalescence()
  return {keepRecovery=false,removed={'previous amulet anoint','Time of Need and its attached supports'},manaSupport='Clarity I on Convalescence',tradeoff='Keeps Grim Bargain and Convalescence, loses periodic Time of Need recovery, and uses Clarity I instead of the former Clarity support. Mana eligibility must pass again.'}
 end
 error('unknown aura delivery mode '..mode)
end
local function record(rec,tag,extra)
 local m=select(boss(rec.id));local map
 if dagger(rec.id) then map=select('Blade of Night');m=select(boss(rec.id)) end
 local r={id=rec.id,case=tag,metrics=m,map=map,valid=eligible(m) and (not map or eligible(map))}
 for k,v in pairs(extra or {}) do r[k]=v end
 rows[#rows+1]=r;return r
end
for _,rec in ipairs(inputs) do if include(rec.id) then
 local ok,err=xpcall(function()
  reset(rec);local baseline=record(rec,'no-curse')
  local best,keepRecovery,bestManual
  for _,curse in ipairs({'Despair','Elemental Weakness'}) do
   reset(rec);addSkill(curse,20)
   local _,g=group(curse);g.gemList[1].level=20;g.gemList[1].quality=20;g.gemList={g.gemList[1]};build.skillsTab:ProcessSocketGroup(g);frame()
   local c=select(curse)
   c.CurseDelay=build.calcsTab.mainOutput.CurseDelay
   local r=record(rec,'manual-'..curse,{curse=curse,curseMetrics=c,delivery='manual',uptime='conditional'})
   -- One cast every ten seconds. Full-curse native DPS is conditional, not
   -- sustained rotation DPS. The explicit estimate loses main-attack time to
   -- casting and allows gaps when curse duration is shorter than the interval.
   assert(type(c.Speed)=='number' and c.Speed>0,'missing manual curse cast rate')
   assert(type(c.Duration)=='number' and c.Duration>0,'missing manual curse duration')
   assert(type(c.ManaCost)=='number' and c.ManaCost>=0,'missing manual curse cost')
   r.castSeconds=1/c.Speed
   r.refreshSeconds=10
   r.refreshManaPerSecond=c.ManaCost/r.refreshSeconds
   r.curseUptimeModel=math.min(c.Duration/r.refreshSeconds,1)
   r.mainAttackUptimeModel=math.max(0,1-r.castSeconds/r.refreshSeconds)
   r.conditionalTooltipDPS=r.metrics.TotalDPS
   r.fullRotationDPSModel=r.mainAttackUptimeModel*(r.curseUptimeModel*r.metrics.TotalDPS+(1-r.curseUptimeModel)*baseline.metrics.TotalDPS)
   r.netNoLeechAfterRefresh=r.metrics.netNoLeech-r.refreshManaPerSecond
   r.netNoLeechCycleModel=(r.metrics.ManaRegenRecovery or 0)-(r.metrics.ManaPerSecondCost or 0)*r.mainAttackUptimeModel-r.refreshManaPerSecond
   r.modelNote='Steady repeating cast schedule only; curse uptime and main-attack time treated as uniform fractions. Excludes movement, first application delay, other buttons, and measured encounter timing. Mana eligibility conservatively charges full primary attack rate plus curse refresh.'
   if r.map then
    r.mapNetNoLeechAfterRefresh=r.map.netNoLeech-r.refreshManaPerSecond
    r.mapFullRotationDPSModel=r.mainAttackUptimeModel*(r.curseUptimeModel*r.map.TotalDPS+(1-r.curseUptimeModel)*baseline.map.TotalDPS)
   end
   r.valid=r.valid and r.netNoLeechAfterRefresh>=20 and (not r.map or r.mapNetNoLeechAfterRefresh>=20)
   if r.valid and (not bestManual or r.fullRotationDPSModel>bestManual.fullRotationDPSModel) then
    r.file='V11-'..rec.id..'-manual-curse.xml'
    write('/out/'..r.file,assert(build:SaveDB(r.file)));bestManual=r
   end
   local modes=dagger(rec.id) and {'soul-meridian-replace-grim-bargain','soul-meridian-replace-time-clarity1'} or {'soul-meridian-replace-banner'}
   for _,mode in ipairs(modes) do
   for _,heightened in ipairs({false,true}) do
    reset(rec)
    local delivery=deliveryMode(rec.id,mode)
    local raw='Blasphemy 20/20  1\n'..curse..' 20/20  1\n'..(heightened and 'Heightened Curse 1/0  1\n' or '')
    build.skillsTab:PasteSocketGroup(raw);frame()
    local aura=select('Blasphemy');local _,bg=group('Blasphemy')
    assert(bg.enabled~=false,'Blasphemy group disabled')
    local support=assert(bg.gemList[1].supportEffect,'missing Blasphemy support instance')
    assert(support.grantedEffect.id=='SupportBlasphemyPlayer','wrong Blasphemy hidden support')
    local supported=0;for _ in pairs(support.isSupporting or {}) do supported=supported+1 end
    assert(supported==1,'Blasphemy must reserve for exactly one socketed curse')
    local found,proof=false,nil
    for _,a in ipairs(bg.displaySkillList or {}) do
     if a.activeEffect.grantedEffect.name==curse then
      found=true
      assert(a.skillTypes[SkillType.Aura],'socketed curse was not converted to an aura')
      assert(a.triggeredBy and a.triggeredBy.grantedEffect.id=='SupportBlasphemyPlayer','socketed curse is being treated as self-cast')
      local hidden=false
      for _,effect in ipairs(a.effectList or {}) do if effect.grantedEffect.id=='SupportBlasphemyPlayer' then hidden=true end end
      assert(hidden,'Blasphemy effect missing from actual curse support list')
      proof={hiddenSupport='SupportBlasphemyPlayer',aura=true,socketedCurses=supported,curseEffectMore=a.skillModList:More(a.skillCfg,'CurseEffect')}
      if heightened then
       local active=false;for _,effect in ipairs(a.effectList or {}) do if effect.grantedEffect.name=='Heightened Curse' then active=true end end
       assert(active,'Heightened Curse not applied')
      end
     end
    end
    assert(found,'missing socketed curse')
    local tag='aura-'..curse..(heightened and '-heightened' or '')..'-'..mode
    local r=record(rec,tag,{curse=curse,heightened=heightened,delivery='aura',mode=mode,removed=delivery.removed,tradeoff=delivery.tradeoff,manaSupport=delivery.manaSupport,keepRecovery=delivery.keepRecovery,aura=aura,curseProof=proof,uptime='enemy must remain in aura'})
    assert(r.metrics.SpiritUnreserved==aura.SpiritUnreserved,'aura reservation changed with selected main skill')
    if r.valid and (not best or r.metrics.TotalDPS>best.metrics.TotalDPS) then
     r.file='V11-'..rec.id..'-curse-aura.xml';write('/out/'..r.file,assert(build:SaveDB(r.file)));best=r
    end
    if delivery.keepRecovery and r.valid and (not keepRecovery or r.metrics.TotalDPS>keepRecovery.metrics.TotalDPS) then
     r.recoveryFile='V11-'..rec.id..'-curse-aura-keep-recovery.xml';write('/out/'..r.recoveryFile,assert(build:SaveDB(r.recoveryFile)));keepRecovery=r
    end
   end
   end
  end
  picks[rec.id]={maximum=best,keepRecovery=keepRecovery,manual=bestManual};print('CURSE11_ID',rec.id,best and best.metrics.TotalDPS or 'none',keepRecovery and keepRecovery.metrics.TotalDPS or 'none',bestManual and bestManual.fullRotationDPSModel or 'none')
 end,debug.traceback)
 if not ok then errors[#errors+1]={id=rec.id,error=tostring(err)};print('CURSE11_ERROR',rec.id,err) end
end end
write('/out/curse-v11.json',json.encode({results=rows,picks=picks,errors=errors},{indent=true})..'\n')
print('CURSE11_DONE',#rows,#errors)
if #errors>0 then os.exit(1) end
