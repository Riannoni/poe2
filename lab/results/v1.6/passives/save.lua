local f=assert(io.open('/lab/lab/common-v06.lua'))
local body=f:read('*a')..'\n'..[==[
for _,id in ipairs({'MM-07B','MM-01B'}) do
local sword=id=='MM-07B'
local source=id..(sword and '-legacy' or '-mix')..'.xml'
newBuild()
loadBuildFromXML(read('/out/'..source),id)
frame()
local file=id..'-jewel.xml'
local notes=sword and 'В гнезде 22613 стоит изумруд с 10% увеличения урона от молнии, 10% урона от стихий, 3% скорости атаки и 15% бонуса критического урона. Для начала хватит 10% урона от атак и 3% скорости атаки.' or 'В гнезде 25809 стоит сапфир с 15% увеличения максимума энергетического щита, 10% урона от чар, 10% скорости регенерации маны и 15% бонуса критического урона. Для начала хватит 15% увеличения максимума щита и 15% бонуса критического урона.'
build.notesTab.controls.edit:SetText('Версия 1.6. '..notes..' Дополнительные очки не нужны. Основа и порядок действий сохранены.\n\n'..build.notesTab.controls.edit.buf)
local m=select(sword and "Charged Slash" or "Shadow Assault")
write('/out/'..file,assert(build:SaveDB(file)))
end
]==]
f:close();assert(loadstring(body))()
