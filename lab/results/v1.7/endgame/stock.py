from prepare import *
cs=[dict(row,export=True) for row in cases if row['mode']=='orig']
json.dump(cs,open('stock.json','w'))
s=Path('native.lua').read_text().replace("'/out/cases.json'","'/out/stock.json'").replace("'/out/inputs.json'","'/out/endpoints.json'").replace("'/out/rows/'","'/out/stockrows/'")
s=s.replace(" probe(row,'mastery')","")
a=s.index("  'Слабость через Богохульство.")
b=s.index("'Держите больше 35%",a) if "'Держите больше 35%" in s[a:] else s.index("Держите больше 35%",a)
s=s[:a]+"  'Исходный профиль с заменой «Мастерства молнии» на «Свирепость III». "+s[b:]
Path('endpoints.lua').write_text(s)
Path('stockrows').mkdir(exist_ok=True)
