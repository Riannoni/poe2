-- Conservative action-resource bound, not a reconstruction of Ready/Spin DPS.
-- Full continuous Base Charged Slash mana rate is retained while utility costs
-- are added, so time spent performing those utility actions is not credited.
return function(build,selectSkill,lookupGroup,id)
 assert(id=='MM-07B' or id=='MM-03B' or id=='MM-06B','sword resource helper received another build')
 local function action(name,effect)
  local _,g=lookupGroup(name);if not g or g.enabled==false then return nil end
  return selectSkill(name,effect or 1,1)
 end
 local main=assert(action('Charged Slash'),'missing Charged Slash')
 local sand=assert(action('Sand Scour'),'missing Ready enabler')
 local earth=assert(action('Earthrend'),'missing Earthrend')
 local conduit=assert(action('Blade Conduit'),'missing Blade Conduit')
 local conval=action('Convalescence',2)
 local travel=id=='MM-03B' and action('Temporal Rift') or action('Rending Dash')
 local awe=action('Shock and Awe')
 local events={
  {name='Earthrend',cost=earth.ManaCost or 0,uses=1,period=6,assumption='One preparation every 6 seconds; this does not assert 10 nearby blades'},
  {name='Blade Conduit',cost=conduit.ManaCost or 0,uses=1,period=math.max(conduit.Cooldown or 5,1)},
 }
 for _,x in ipairs({{name='Convalescence',m=conval},{name=id=='MM-03B' and 'Temporal Rift' or 'Rending Dash',m=travel}}) do
  if x.m then events[#events+1]={name=x.name,cost=x.m.ManaCost or 0,uses=1,period=math.max(x.m.Cooldown or 6,1)} end
 end
 if awe then events[#events+1]={name='Shock and Awe',cost=awe.ManaCost or 0,uses=1,period=math.max(awe.Duration or 10,10),assumption='Resource stress at duration boundary only, not a claim that Glory is always ready'} end
 local extra,burst=0,(main.ManaCost or 0)+(sand.ManaCost or 0)
 for _,e in ipairs(events) do extra=extra+e.cost*e.uses/e.period;burst=burst+e.cost*e.uses end
 local net=assert(main.netNoLeech);local available=assert(main.ManaUnreserved);local scenarios={}
 for _,rate in ipairs({1/3,1,2}) do scenarios[#scenarios+1]={sandUsesPerSecond=rate,addedUtilityCostPerSecond=extra+(sand.ManaCost or 0)*rate,netAfterUtility=net-extra-(sand.ManaCost or 0)*rate} end
 local r={events=events,sandCost=sand.ManaCost,mainManaPerSecond=main.ManaPerSecondCost,nativeNetNoLeech=net,scenarios=scenarios,
  selectedSandUsesPerSecond=1,addedUtilityCostPerSecond=scenarios[2].addedUtilityCostPerSecond,netAfterUtility=scenarios[2].netAfterUtility,
  burstCost=burst,availableMana=available,manaAfterZeroRecoveryBurst=available-burst,
  assumption='Full native Base Charged Slash mana rate plus separate utility costs and one Sand Scour tap per second. No attack downtime recovery credit, leech or flask use. A stress envelope, not measured Ready-cycle timing; 1/3 Hz and 2 Hz sensitivities are also recorded.'}
 r.valid=r.netAfterUtility>=20 and available>=burst
 if id=='MM-07B' then r.conduitThreshold=.35*assert(main.Mana);r.valid=r.valid and r.manaAfterZeroRecoveryBurst>r.conduitThreshold end
 selectSkill('Charged Slash',1,1);return r
end
