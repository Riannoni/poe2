-- Recalculate the complete dagger action budget after final item/quest changes.
-- The caller passes the existing native select/group helpers; no custom mods,
-- leech, flask effects, simulated Glory uptime, or damage multipliers are added.
return function(build,selectSkill,lookupGroup,id)
 assert(id=='MM-01B' or id=='MM-02A','dagger resource helper received another build')
 local function action(name,effect)
  local _,g=lookupGroup(name)
  if not g or g.enabled==false then return nil end
  return selectSkill(name,effect or 1,1)
 end
 local main=assert(action('Shadow Assault'),'missing active Shadow Assault')
 local blade=assert(action('Blade of Night'),'missing active Blade of Night')
 local shroud=assert(action('Shroud'),'missing active Shroud')
 local ek=assert(action('Ethereal Knives'),'missing active Ethereal Knives')
 local eclipse=assert(action('Eclipse'),'missing active Eclipse')
 local conval=action('Convalescence',2)
 local rift=id=='MM-02A' and action('Temporal Rift') or nil
 assert(id~='MM-01B' or conval,'Lich recovery button is missing')
 assert(id~='MM-02A' or rift,'Chronomancer Temporal Rift is missing')
 local period=assert(shroud.Cooldown,'Shroud cooldown missing')
 assert(period>0,'nonpositive Shroud cooldown')
 local events={
  {name='Shroud',cost=shroud.ManaCost or 0,uses=1,period=period},
  {name='Ethereal Knives',cost=ek.ManaCost or 0,uses=2,period=period},
  {name='Blade of Night',cost=blade.ManaCost or 0,uses=1,period=6},
  {name='Eclipse',cost=eclipse.ManaCost or 0,uses=1,period=10},
 }
 for _,x in ipairs({{name='Convalescence',m=conval},{name='Temporal Rift',m=rift}}) do
  if x.m then events[#events+1]={name=x.name,cost=x.m.ManaCost or 0,uses=1,period=math.max(x.m.Cooldown or 30,1)} end
 end
 local extra,burst=0,main.ManaCost or 0
 for _,e in ipairs(events) do
  extra=extra+e.cost*e.uses/e.period
  burst=burst+e.cost*e.uses
 end
 local nativeNet=assert(main.netNoLeech,'native net mana field missing')
 local mapNet=assert(blade.netNoLeech,'native Blade net mana field missing')
 local mana=assert(main.Mana,'maximum Mana missing')
 local available=assert(main.ManaUnreserved,'unreserved Mana missing')
 local r={events=events,mainCost=main.ManaCost,mainManaPerSecond=main.ManaPerSecondCost,
  nativeNetNoLeech=nativeNet,mapNetNoLeech=mapNet,addedUtilityCostPerSecond=extra,netAfterUtility=nativeNet-extra,
  burstCost=burst,availableMana=available,manaAfterZeroRecoveryBurst=available-burst,
  boundActions={'Blade of Night','Shroud','Ethereal Knives','Shadow Assault','Eclipse'},
  assumption='Full native SA mana rate plus separate utility costs. Zero recovery credited during opening. This is a conservative resource stress, not a DPS schedule or an Eclipse/Glory uptime prediction.'}
 if conval then r.boundActions[#r.boundActions+1]='Convalescence' end
 if rift then r.boundActions[#r.boundActions+1]='Temporal Rift' end
 r.valid=r.netAfterUtility>=20 and mapNet>=20 and available>=burst
 if id=='MM-01B' then
  r.conduitThreshold=.35*mana
  r.valid=r.valid and r.manaAfterZeroRecoveryBurst>r.conduitThreshold
 end
 selectSkill('Shadow Assault',1,1)
 return r
end
