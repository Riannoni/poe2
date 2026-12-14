local armours=assert(json.decode(read("/out/melee-defence-v09.json"))).cases
local jewelry=assert(json.decode(read("/out/jewelry-v10.json"))).cases
local function equip(items,fixres)
 for _,it in ipairs(items) do
  local raw=it.raw
  if fixres and it.slot=="Body Armour" then
   for _,a in ipairs(it.affixes) do
    if a.group=="FireResistance" or a.group=="ColdResistance" then
     local lo,hi=a.templates[1]:match("%((%d+)%-(%d+)%)")
     assert(tonumber(lo)<=34 and tonumber(hi)>=34)
     local old=a.rolls[1]
     local new=old:gsub("33","34",1)
     local at=assert(raw:find(old,1,true));raw=raw:sub(1,at-1)..new..raw:sub(at+#old)
    end
   end
  end
  local x=new("Item"):Item(raw);assert(x.base,it.base)
  for _,m in ipairs(x.explicitModLines) do assert(not m.extra and m.modList and #m.modList>0,m.line) end
  build.itemsTab:AddItem(x,true);assert(build.itemsTab.slots[it.slot],it.slot):SetSelItemId(x.id)
 end
 frame()
end
for _,id in ipairs({"MM-01B","MM-02A"}) do
 for _,mode in ipairs({"es","hybrid"}) do
  loadBuildFromXML(read("/out/V09-"..id.."-matched.xml"),id);frame()
  for _,a in ipairs(armours) do if a.mode==mode and a.cap==70 then equip(a.items,true) end end
  for _,j in ipairs(jewelry) do if j.cap==70 and j.dmg=="PhysicalDamage" and j.spirit then equip(j.items,false) end end
  activate("Viper Strike",20)
  local m,co=setSupports("Viper Strike",{"Chaos Attunement","Close Combat II","Efficiency II","Heft","Rapid Attacks II"});assert(co)
  quality("Blade of Night",20);quality("Viper Strike",20)
  local _,g=group("Ghost Dance");setSupports("Ghost Dance",{"Clarity II"})
  local f=fix("Viper Strike");fix("Blade of Night")
  local map=select("Blade of Night");local b=select("Viper Strike")
  local ok=f and eligible(b) and eligible(map)
  local r={id=id,case="G2-"..mode,metrics=b,map=map,valid=ok}
  if ok then r.file=save("V10-"..id.."-G2-"..mode) end
  report[#report+1]=r
  print("G2REPAIR10",id,mode,ok,b.TotalDPS,b.netNoLeech,b.PhysicalMaximumHitTaken,b.FireResist,b.ColdResist)
 end
end
write("/out/g2-repair-v10.json",json.encode({results=report,errors=errors},{indent=true}).."\n")
