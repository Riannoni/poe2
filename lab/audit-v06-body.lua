local report={}
for _,id in ipairs(ids) do if include(id) then
 setup(id);local orig=select(mainName(id));local points=count();assert(points.ordinary==110 and points.asc==8)
 local r={id=id,original=orig,states={},actions={},extras={},unsupported={}}
 standard(id);local base=select(mainName(id));r.base=base;r.actions=actions()
 local tests={
  {"map", {enemyIsBoss="None"}}, {"boss",{enemyIsBoss="Boss"}}, {"uber",{enemyIsBoss="Uber",enemyLevel=84}},
  {"pointblank",{enemyDistance=0}},{"distance4m",{enemyDistance=40}},{"distance6m",{enemyDistance=60}},
  {"shock15",{conditionEnemyShocked=true,conditionShockEffect=15}},
  {"shock30",{conditionEnemyShocked=true,conditionShockEffect=30}},
  {"blind",{conditionEnemyBlinded=true}},{"lowMana",{conditionLowMana=true}},
  {"recentKill",{conditionKilledRecently=true}},{"wind3",{windDancerStacks=3}},
  {"parry",{parryActive=true}},{"heavyStun",{conditionEnemyHeavyStunned=true}},
  {"stealth",{conditionInStealth=true}},
  {"melee",{enemyDamageType="Melee"}},{"spell",{enemyDamageType="Spell"}},{"dot",{enemyDamageType="DamageOverTime"}},
  {"phys2000",{enemyDamageType="Melee",enemyPhysicalDamage=2000,enemyFireDamage=0,enemyColdDamage=0,enemyLightningDamage=0,enemyChaosDamage=0,enemyCritChance=0}},
  {"ele2000pen25",{enemyDamageType="Spell",enemyPhysicalDamage=0,enemyFireDamage=2000,enemyFirePen=25,enemyColdDamage=0,enemyLightningDamage=0,enemyChaosDamage=0,enemyCritChance=0}},
  {"chaos2000",{enemyDamageType="Spell",enemyPhysicalDamage=0,enemyFireDamage=0,enemyColdDamage=0,enemyLightningDamage=0,enemyChaosDamage=2000,enemyCritChance=0}},
 }
 -- Reload independently for every state to prevent contamination by defaults.
 for _,t in ipairs(tests) do
  standard(id);setConfig(t[2]);r.states[t[1]]=select(mainName(id))
 end
 for _,extra in ipairs(dagger(id) and {"Eclipse","Despair","Enfeeble","Convalescence"} or {"Blade Conduit","Despair","Enfeeble","Elemental Weakness","Convalescence","Seething Metal"}) do
  standard(id)
  local ok,res=pcall(function()
   -- Alternative Spirit allocation for persistent options, not added over 100 Spirit.
   if extra=="Convalescence" or extra=="Seething Metal" then local _,g=group("Time of Need");g.enabled=false;build.skillsTab:ProcessSocketGroup(g);frame() end
   addSkill(extra,20)
   local m=select(extra);local result={action=m,valid=valid(m),main=select(mainName(id))}
   -- For manual curses, compare only explicit enabled condition.
   return result
  end)
  r.extras[extra]=ok and res or {error=tostring(res)}
 end
 if dagger(id) then
  standard(id);setConfig({conditionInStealth=true,conditionEnemyBlinded=true});r.ambushBlind=select(mainName(id),1,2)
  standard(id);r.ambush=select(mainName(id),1,2)
  standard(id);addSkill("Eclipse",20);r.eclipse={action=select("Eclipse"),main=select(mainName(id))}
  -- Capture exact allocated thematic nodes and unresolved native modifier lines.
  for _,n in pairs(build.spec.allocNodes) do
   local name=n.dn or n.name or ""
   if name:lower():find("shade",1,true) or name:lower():find("dark",1,true) or name:lower():find("ambush",1,true) or name=="Deceptive Coin" or name=="Dissimulation" then
    r.unsupported[#r.unsupported+1]={id=n.id,name=name,stats=n.sd or n.stats}
   end
  end
  table.sort(r.unsupported,function(a,b)return a.id<b.id end)
 end
 report[#report+1]=r
 print("AUDIT06",id,orig.TotalDPS,base.TotalDPS,r.states.uber.TotalDPS,r.states.shock15.TotalDPS,r.states.melee.TotalEHP,r.states.spell.TotalEHP,r.states.dot.TotalEHP,#r.actions)
end end
local suffix=(os.getenv("LAB_VARIANTS") or ""):gsub(",","_")
write("/out/audit-v06-"..(suffix=="" and "all" or suffix)..".json",json.encode({results=report},{indent=true}).."\n")
