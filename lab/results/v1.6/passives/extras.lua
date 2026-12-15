local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
local resource=dofile('/lab/lab/sword-resource-v12.lua')
local rows=json.decode(read('/out/trials.json'))
for _,case in ipairs({'quick','guard'}) do
local id='MM-07B'
local source=id..'-'..case..'.xml'
newBuild()
loadBuildFromXML(read('/out/'..source),id)
frame()
local file=id..'-'..case..'-jewel.xml'
local notes='В гнезде 22613 стоит изумруд с 10% увеличения урона от атак и 3% скорости атаки.'
build.notesTab.controls.edit:SetText('Версия 1.6. '..notes..' Дополнительные очки не нужны.\n\n'..build.notesTab.controls.edit.buf)
local m=select("Charged Slash")
assert(build.calcsTab.mainEnv.player.itemList["Jewel 22613"].baseName=="Emerald")
write('/out/'..file,assert(build:SaveDB(file)))
local r=resource(build,select,group,id)
assert(r.valid and valid(m))
rows[#rows+1]={id=id,case=case..'-jewel',metrics=m,resource=r}
end
write('/out/expanded.json',json.encode(rows))
]==]
f:close();assert(loadstring(body))()
