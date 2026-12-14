-- Bounded local search, not a proof of global optimality. Adds 10 connected
-- ordinary points at level 100 (110 -> 120); no quest-point assumption beyond
-- the imported conservative budget. Then makes at most three 1-for-1 leaf swaps.
local source=assert(json.decode(read('/out/ideal-swords-v12-skills.json')))
local phase=os.getenv('LAB_IDEAL_PHASE')
assert(not phase or phase=='universal' or phase=='recovery','LAB_IDEAL_PHASE must be universal or recovery')
local modes=phase and {phase} or {'universal','recovery'}
local reportPath='/out/ideal-swords-v12-level100'..(phase and '-'..phase or '')..'.json'
local report,errors={},{ }
local function metricScore(m,base,mode)
 if not eligible(m) then return -1 end
 local d=m.TotalDPS/base.TotalDPS;local h=m.PhysicalMaximumHitTaken/base.PhysicalMaximumHitTaken;local e=m.EnergyShield/base.EnergyShield
 return mode=='recovery' and (h*e^.20*d^.20) or (d*h^.20*e^.10)
end
local function setEnabled(name,yes)
 local _,g=group(name);if g then g.enabled=yes;build.skillsTab:ProcessSocketGroup(g);frame() end
end
local function setLevel(name,level,q)
 local _,g=group(name);assert(g,name);g.gemList[1].level=level;g.gemList[1].quality=q or 0;g.enabled=true;build.skillsTab:ProcessSocketGroup(g);frame()
end
local function package()
 setEnabled('War Banner',false);addSkill('Herald of Thunder',15);setLevel('Herald of Thunder',15,20);setSupports('Herald of Thunder',{'Shock Siphon'})
 for _,n in ipairs({'Intimidate','Parry','Sword Slash'}) do setEnabled(n,false) end
 addSkill('Earthrend',20);setLevel('Earthrend',20,20);setSupports('Earthrend',{'Efficiency II','Lightning Attunement','Living Lightning II','Galvanising Blades II','Prolonged Duration II'})
 setLevel('Blade Conduit',15,20);setSupports('Blade Conduit',{'Efficiency II','Persistent Ground II','Shock Conduction II','Lasting Shock'})
 setLevel('Sand Scour',10,20);setSupports('Sand Scour',{'Efficiency II','Rage II','Defensive Stance','Cleaving Stance'})
end
local function journal()
 write(reportPath,json.encode({results=report,errors=errors,scope={phase=phase or 'both',level=100,ordinary=120,ascendancy=8,maxAddedPath=3,maxFrontierCandidates=24,maxLeafSwaps=3,maxPairChecks=12,globalOptimum=false}},{indent=true})..'\n')
end
local function export(id,label)
 local f='V12-'..id..'-'..label..'.xml';select('Charged Slash');write('/out/'..f,assert(build:SaveDB(f)));return f
end
local function catalysts(mode)
 local proofs={}
 for _,slot in ipairs({'Ring 1','Ring 2','Amulet'}) do
  local xml=assert(build:SaveDB('catalyst-control'));local base=swordSnapshot();local best,tested=nil,{}
  for _,c in ipairs({{id=1,name='Flesh'},{id=2,name='Neural'},{id=3,name='Carapace'},{id=7,name="Esh's"},{id=9,name='Reaver'}}) do
   loadBuildFromXML(xml,'catalyst');frame();local item=new('Item'):Item(equipped(slot):BuildRaw())
   assert(item.base.type=='Ring' or item.base.type=='Amulet','catalyst restricted to jewellery')
   item.catalyst=c.id;item.catalystQuality=20;item:BuildAndParseRaw();equip(slot,item)
   local m=swordSnapshot();local score=metricScore(m,base,mode)
   if mode=='universal' and score>0 then score=score*((m.netNoLeech+200)/(base.netNoLeech+200))^.15 end
   local r={catalyst=c.name,id=c.id,quality=20,metrics=m,score=score,raw=item:BuildRaw()};tested[#tested+1]=r
   if score>0 and (not best or score>best.score) then best=r end
  end
  assert(best,'no eligible catalyst candidate');loadBuildFromXML(xml,'catalyst');frame();equip(slot,new('Item'):Item(best.raw))
  proofs[#proofs+1]={slot=slot,pick=best,tested=tested}
 end
 return proofs
end
local function makeJewel(nodeId,mode)
 local base=mode=='recovery' and 'Sapphire' or 'Emerald'
 -- Lightning damage is dexjewel-only. Sapphire can roll Elemental Damage,
 -- Energy Shield (prefixes), Mana Regeneration and Critical Damage (suffixes).
 local mods=mode=='recovery' and {'JewelEnergyShield','JewelElementalDamage','JewelManaRegeneration','JewelCriticalDamage'} or {'JewelLightningDamage','JewelElementalDamage','JewelAttackSpeed','JewelCriticalDamage'}
 local item=new('Item'):Item('Rarity: RARE\nV12 Upper Ordinary Jewel\n'..base..'\nItem Level: 80\nImplicits: 0\n');item.explicitModLines={};local proof={};local groups,counts={}, {Prefix=0,Suffix=0}
 for _,id in ipairs(mods) do
  local m=assert(data.itemMods.Jewel[id]);assert(positive(m,item.base) and m.level<=80,'jewel pool '..id);assert(not groups[m.group]);groups[m.group]=true;counts[m.type]=counts[m.type]+1
  local lines={};for _,line in ipairs(m) do local s=rollMax(line);lines[#lines+1]=s;item.explicitModLines[#item.explicitModLines+1]={line=s,modTags=m.modTags,[m.type]=true} end
  proof[#proof+1]={id=id,group=m.group,type=m.type,level=m.level,lines=lines}
 end
 assert(counts.Prefix==2 and counts.Suffix==2);item:BuildAndParseRaw();parsed(item.explicitModLines,'level100 jewel');equip('Jewel '..nodeId,item)
 return {node=nodeId,base=base,affixes=proof,raw=item:BuildRaw()}
end
local function safe(n)
 return n and not n.ascendancyName and not n.unlockConstraint and not n.variantRequirement and n.type~='ClassStart' and n.type~='AscendClassStart' and n.type~='Keystone' and n.type~='Mastery' and not n.isMultipleChoice and not n.isMultipleChoiceOption and not n.isMultipleChoiceVariant
end
local function heuristic(n,mode)
 if n.type=='Socket' then return 75 end
 local s=table.concat(n.sd or n.stats or {},' '):lower();local v=0
 if s:find('energy shield',1,true) then v=v+(mode=='recovery' and 70 or 28) end
 if s:find('attack speed',1,true) or s:find('skill speed',1,true) then v=v+65 end
 if s:find('lightning damage',1,true) or s:find('elemental damage',1,true) or s:find('melee damage',1,true) or s:find('attack damage',1,true) then v=v+35 end
 if s:find('damage',1,true) then v=v+8 end
 if s:find('critical',1,true) then v=v+18 end
 if s:find('mana regeneration',1,true) or s:find('cost efficiency',1,true) then v=v+32 end
 if s:find('maximum mana',1,true) then v=v+12 end
 if s:find('life',1,true) and not s:find('leech',1,true) then v=v+10 end
 if s:find('spell',1,true) or s:find('minion',1,true) or s:find('totem',1,true) or s:find('trap',1,true) or s:find('mine',1,true) then v=v-80 end
 if s:find('penetrat',1,true) then v=v-15 end
 if s:find('on kill',1,true) or s:find('recently',1,true) then v=v-15 end
 return v
end
local function frontier(remaining,mode,onlyOne)
 local a={};for id,n in pairs(build.spec.nodes) do
  local cost=n.path and #n.path or 999
  if not n.alloc and safe(n) and not n.isAttribute and cost>=1 and cost<=math.min(remaining,onlyOne and 1 or 3) then
   local pathOK=true;for _,p in ipairs(n.path) do if not safe(p) then pathOK=false end end
   local score=heuristic(n,mode)/cost
   if pathOK and score>0 then a[#a+1]={id=id,cost=cost,heuristic=score,name=n.dn or n.name} end
  end
 end
 table.sort(a,function(x,y) return x.heuristic==y.heuristic and x.id<y.id or x.heuristic>y.heuristic end)
 while #a>24 do table.remove(a) end;return a
end
local function allocate(id,mode)
 local spec=build.spec;local n=assert(spec.nodes[id]);local before={};for k in pairs(spec.allocNodes) do before[k]=true end
 spec:AllocNode(n);assert(n.alloc);spec:BuildAllDependsAndPaths();frame()
 local added,jewels={},{}
 for k,a in pairs(spec.allocNodes) do if not before[k] then
  if a.isAttribute then spec:SwitchAttributeNode(k,assert(spec:GetAttributeIndexForNodeId(k,'Intelligence'))) end
  added[#added+1]={id=k,name=a.dn or a.name,stats=a.sd or a.stats,type=a.type}
 end end
 spec:BuildAllDependsAndPaths();frame()
 for _,a in ipairs(added) do if a.type=='Socket' then jewels[#jewels+1]=makeJewel(a.id,mode) end end
 local ok,changes=fixAttrs();table.sort(added,function(a,b)return a.id<b.id end)
 return added,jewels,changes,ok
end
local function leafIDs()
 local a={};for id,n in pairs(build.spec.allocNodes) do if safe(n) and not n.isAttribute and n.type=='Normal' then
  local links=0;for _,x in ipairs(n.linked or {}) do if x.alloc then links=links+1 end end
  if links==1 then a[#a+1]=id end
 end end;table.sort(a);return a
end
for _,id in ipairs(swordIDs) do if include(id) then
 local candidates={};for _,r in ipairs(source.results) do if r.id==id and r.valid then candidates[#candidates+1]=r end end
 local choices={}
 for _,r in ipairs(candidates) do
  if not r.cannotShock and (not choices.universal or r.metrics.TotalDPS>choices.universal.metrics.TotalDPS) then choices.universal=r end
  if not r.cannotShock and (not choices.recovery or r.metrics.PhysicalMaximumHitTaken>choices.recovery.metrics.PhysicalMaximumHitTaken) then choices.recovery=r end
 end
 for _,mode in ipairs(modes) do
  local ok,err=xpcall(function()
   local choice=assert(choices[mode],'no shock-capable candidate')
   loadBuildFromXML(read('/out/'..choice.file),id);frame();package();local catalystProof=catalysts(mode);local practical=swordSnapshot()
   local rec={id=id,mode=mode,input=choice.file,gearProof=choice.proof,catalysts=catalystProof,practical90=practical,steps={},leafRounds={},addedJewelProof={},supportChecks={}}
   rec.practicalFile=export(id,mode..'-practical90')
   build.characterLevelAutoMode=false;build.characterLevel=100;frame();select('Charged Slash')
   assert(count().ordinary==110 and count().asc==8)
   rec.addedJewelProof[#rec.addedJewelProof+1]=makeJewel(22613,mode)
   local base=swordSnapshot();rec.start100=base
   while count().ordinary<120 do
    local oldCount=count().ordinary;local remaining=120-oldCount;local xml=assert(build:SaveDB('greedy-base'));local options=frontier(remaining,mode,false)
    local best;local tested={}
    for _,candidate in ipairs(options) do
     loadBuildFromXML(xml,id);frame();local added,jewels,attrs,attrOK=allocate(candidate.id,mode);local m=swordSnapshot();local points=count().ordinary-oldCount
     local valid=eligible(m) and attrOK and points>=1 and points<=remaining
     local score=valid and metricScore(m,base,mode) or -1
     -- Gain per added point prevents a three-point path winning merely by cost.
     local current=metricScore(base,base,mode);local rank=valid and ((score/current)^(1/points)-1) or -1
     local r={node=candidate.id,name=candidate.name,points=points,metrics=m,valid=valid,score=score,rank=rank,added=added,jewels=jewels,attributes=attrs}
     tested[#tested+1]=r;if valid and (not best or r.rank>best.rank) then best=r end
    end
    assert(best,'no eligible connected extension');loadBuildFromXML(xml,id);frame();allocate(best.node,mode);base=swordSnapshot()
    rec.steps[#rec.steps+1]={before=oldCount,after=count().ordinary,pick=best,tested=tested}
    print('IDEAL_SWORDS12_TREE',id,mode,count().ordinary,best.node,base.TotalDPS,base.EnergyShield,base.PhysicalMaximumHitTaken)
   end
   -- One-point local exchange: score deletions and additions independently,
   -- then exactly test the best estimated 12 pairs, at most three rounds.
   for round=1,3 do
    local xml=assert(build:SaveDB('swap-base'));local baseSwap=swordSnapshot();local leaves={};local adds={}
    for _,nodeId in ipairs(leafIDs()) do
     loadBuildFromXML(xml,id);frame();local name=build.spec.nodes[nodeId].dn or build.spec.nodes[nodeId].name;build.spec:DeallocNode(build.spec.nodes[nodeId]);frame()
     if count().ordinary==119 then local m=swordSnapshot();leaves[#leaves+1]={node=nodeId,name=name,score=metricScore(m,baseSwap,mode),metrics=m} end
    end
    loadBuildFromXML(xml,id);frame()
    for _,candidate in ipairs(frontier(1,mode,true)) do
     loadBuildFromXML(xml,id);frame();allocate(candidate.id,mode);local m=swordSnapshot()
     if count().ordinary==121 then adds[#adds+1]={node=candidate.id,name=candidate.name,score=metricScore(m,baseSwap,mode),metrics=m} end
    end
    local pairs={};for _,a in ipairs(leaves) do for _,b in ipairs(adds) do if a.score>0 and b.score>0 then pairs[#pairs+1]={remove=a.node,add=b.node,estimate=a.score*b.score} end end end
    table.sort(pairs,function(a,b)return a.estimate>b.estimate end);while #pairs>12 do table.remove(pairs) end
    local tested,best={},nil
    for _,pair in ipairs(pairs) do
     loadBuildFromXML(xml,id);frame();build.spec:DeallocNode(build.spec.nodes[pair.remove]);frame()
     local n=build.spec.nodes[pair.add]
     if n.path and #n.path==1 then
      local added,jewels,attrs,attrOK=allocate(pair.add,mode);local m=swordSnapshot();local score=count().ordinary==120 and attrOK and metricScore(m,baseSwap,mode) or -1
      local r={remove=pair.remove,add=pair.add,metrics=m,score=score,jewels=jewels,attributes=attrs};tested[#tested+1]=r
      if score>1.002 and (not best or score>best.score) then best=r end
     end
    end
    loadBuildFromXML(xml,id);frame();rec.leafRounds[#rec.leafRounds+1]={round=round,leaves=leaves,adds=adds,tested=tested,pick=best}
    if not best then break end
    build.spec:DeallocNode(build.spec.nodes[best.remove]);frame();allocate(best.add,mode)
    print('IDEAL_SWORDS12_SWAP',id,mode,round,best.remove,best.add,best.score)
   end
   -- Recheck level 20 and efficient-vs-damage supports after the mana/passive changes.
   local xml=assert(build:SaveDB('support-base'));local _,sg=group('Charged Slash');local original={};for i=2,#sg.gemList do original[#original+1]=sg.gemList[i].nameSpec end
   local options={{name='unchanged',level=sg.gemList[1].level,supports=original},{name='level20',level=20,supports=original}}
   local hasMastery=false;for _,s in ipairs(original) do if s=='Lightning Mastery' then hasMastery=true end end
   if not hasMastery then local a,changed={},false;for i,s in ipairs(original) do a[i]=s;if s=='Efficiency II' then a[i]='Lightning Mastery';changed=true end end;if changed then options[#options+1]={name='level20-lightning-mastery',level=20,supports=a} end end
   local best
   for _,o in ipairs(options) do
    loadBuildFromXML(xml,id);frame();setLevel('Charged Slash',o.level,20);local _,compatible=setSupports('Charged Slash',o.supports);local attrOK=fixAttrs();local m=swordSnapshot();local valid=compatible and attrOK and eligible(m)
    local r={name=o.name,level=o.level,supports=o.supports,metrics=m,valid=valid};rec.supportChecks[#rec.supportChecks+1]=r
    if valid and (not best or m.TotalDPS>best.metrics.TotalDPS) then best=r end
   end
   assert(best);loadBuildFromXML(xml,id);frame();setLevel('Charged Slash',best.level,20);setSupports('Charged Slash',best.supports);fixAttrs()
   rec.final=swordSnapshot();rec.charged=actionData('Charged Slash');rec.earthrend=actionData('Earthrend');rec.conduit=actionData('Blade Conduit');rec.sand=actionData('Sand Scour');rec.count=count()
   assert(rec.count.ordinary==120 and rec.count.asc==8 and eligible(rec.final))
   rec.file=export(id,mode..'-aspirational100');report[#report+1]=rec;journal()
  end,debug.traceback)
  if not ok then errors[#errors+1]={id=id,mode=mode,error=tostring(err)};print('IDEAL_SWORDS12_LEVEL100_ERROR',id,mode,err);journal() end
 end
end end
journal();print('IDEAL_SWORDS12_LEVEL100_DONE',#report,#errors)
if #errors>0 then os.exit(1) end
