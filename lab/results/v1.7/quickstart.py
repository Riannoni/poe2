"""Build the small selection from audited XML exports. Run from the repository root."""
from pathlib import Path
import zipfile
base=Path(__file__).resolve().parent
pick={
'core/profiles.zip': ['MM-07B-'+t+'.xml' for t in ('jack18','jack','budget-arc','budget-rain','budget-both','exact-arc','exact-rain','exact-both','dual-pair-guard','dual-pair-lean')],
'dagger/profiles.zip':['MM-'+t+'.xml' for t in ('01B-rush','01B-echo','02A-rush','02A-echo')],
}
with zipfile.ZipFile(base/'quickstart.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
 for group,names in pick.items():
  with zipfile.ZipFile(base/group) as z:
   for n in names:out.writestr(n,z.read(n))
 for p in ['spells/MM-06B-triple.xml','../v1.4/auto/MM-03B-practical90-aura.xml']:
  src=base.parent/'v1.6'/p
  out.writestr(src.name,src.read_bytes())
 out.writestr('START.txt',"""PoE 2, версия 1.0.0b. Избранные варианты 1.7 для Path of Building 2 v0.26.0
https://github.com/Riannoni/poe2/blob/main/docs/FINAL-v1.7.md

Файлы XML открывайте в PoB 2. Сохраните текущего героя отдельно. Каждый файл — отдельный пример на 90-м уровне.
Для прокачки и планов .build откройте https://github.com/Riannoni/poe2/blob/main/docs/START-v1.6.md

Грозовой лич, меч с фокусом
MM-07B-jack18 — стартовый контроль с Заряженным разрезом 18/20. MM-07B-jack — 20/20 и качество вещей, 188 духа.
MM-07B-budget — 205 духа с солнечным амулетом и исходным нагрудником. Без Оздоровления, Слабость остаётся.
MM-07B-exact — 235 духа с дополнительными 30 духа на Короне глаз. Возвращается Оздоровление.
В двух последних сериях выберите окончание файла -arc для подвижного босса, -rain для стоящего, -both для залпа из двух чар.
В каждом случае бейте обычным ударом разреза. Если мана проседает до 35%, возвращайтесь к защитному варианту.

Два меча
MM-07B-dual-pair-guard — дорогой Грозовой лич с редким шлемом и усиленной Слабостью. Для эксперимента с Цепью молний есть -lean, снимает ауру.
MM-06B-triple — Ткач бурь с молнией, бомбой и проклятием. Пример 1.6 с дополнительными испытаниями 1.7.
MM-03B-practical90-aura — Хрономант с защитной аурой. Исходный профиль 1.4. В обычной версии PoB не учтено действие Слабости на уникальных врагов.

Кинжал с фокусом
MM-01B — Лич. MM-02A — Хрономант. Начните с -rush без Мрачной сделки. При устойчивых повторных попаданиях попробуйте -echo.
В случае Хрономанта не забудьте три большие руны вдохновения для повторов.

Все результаты расчётные. Реальная доля попаданий, срабатывания при повторном шоке и расход маны в игре требуют замера.
""".encode('utf-8-sig'))
print('Quickstart:',len(out.namelist())-1,'XML')
