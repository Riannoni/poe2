"""Preserve PoB XML including item-sourced skill identifiers, localise notes, prepare native audit."""
import sys,json,re
from pathlib import Path
w=Path(sys.argv[1])
r=json.loads((w/'extra.json').read_bytes())['MM-01B-penRepeat-Essence Drain']
m=r['primary']
name='MM-01B-choir.xml'
notes="""Лич, 90-й уровень. Эксперимент с «Хором бури» и фокусом. Сохраните прежний амулет для возврата к «Мрачной сделке» и «Затмению».

Для расчётного результата проверьте, что «Удар грома» с амулета достиг 20-го уровня и доступны пять поддержек у обоих умений. На поясе замените сопротивление молнии на +33% к сопротивлению огню. Проверьте четыре сопротивления и 106 силы.

На «Нападении из тени» пятая поддержка — «Точечные критические удары». С «Крещендо II» дайте пройти обоим завершающим ударам по боссу в зоне «Отчаяния». «Удар грома» с амулета срабатывает сам. Энергия для него не нужна. Учитывайте потерю жизни и бонуса от тьмы. Против групп используйте «Клинок ночи».

Панель из пяти действий. Держите «Покров» для выхода из опасной зоны. «Бесплотные ножи» можно применить из скрытности перед завершающим ударом. Восстанавливайте щит и сохраняйте больше 35% маны. В уроне основной атаки нет рывков теней и молний."""
raw=(w/'MM-01B-penRepeat-Essence Drain-scan.xml').read_text()
raw,n=re.subn(r'<Notes>.*?</Notes>','<Notes>\n'+notes+'\n</Notes>',raw,flags=re.S)
assert n==1
(w/name).write_text(raw)
fields='TotalDPS EnergyShield Life Mana ManaUnreserved HitChance ManaRegenRecovery ManaPerSecondCost PhysicalMaximumHitTaken SpiritUnreserved'
expected=dict(level=90,className='Witch',ascendClassName='Lich',mainSkill='Shadow Assault',points=dict(ordinary=110,ascendancy=8),metrics={k:m[k]for k in fields.split()})
(w/'audit-inputs.json').write_text(json.dumps([dict(id='MM-01B',path='/out/'+name,expected=expected)]))
