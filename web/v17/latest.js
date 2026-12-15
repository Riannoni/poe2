  // Research XML are separate from the level-specific .build and passive tree.
  const source17='https://github.com/Riannoni/poe2/blob/main/lab/results/v1.7/';
  function researchLink17(file,label='XML для PoB') {
    const directory=Object.hasOwn(state.data.research17,file)?'downloads/v1.7/':'downloads/';
    return `<a class="source-link xml17" href="./${directory}${encodeURIComponent(file)}" download title="${esc(file)}">${esc(label)} ↓</a>`;
  }

  function lich17() {
    const groups=[
      ['188','Мессер и фокус','Оставьте «Мастера на все руки» и усиленную «Слабость». Проверяйте, что мана остаётся выше 35%.',
        [['jack18','Разрез 18/20'],['jack','Разрез 20/20'],['fort','Больше щита']]],
      ['205','Солнечный амулет','100 духа за кампанию, 44 на нагруднике, 15 и 46 на амулете. Для чар снимите «Вестник грома», «Возвышенное проклятие» и «Оздоровление». «Богохульство» 18/20 со «Слабостью» и «Час нужды» с «Ясностью II» остаются.','budget'],
      ['235','С «Оздоровлением»','К набору на 205 добавляется 30 духа на осквернённой «Короне глаз». Верните «Оздоровление». При других вещах проверьте общую сумму духа и сопротивления.','exact'],
      ['240','Запас в 5 духа','Пример с 52 духа на нагруднике, 14 и 44 на солнечном амулете и 30 на шлеме. «Оздоровление» активно.','full'],
      ['209','Дорогие мечи','Верхний комплект с двумя калгуурскими мечами. Для защиты берите редкий шлем и ауру. В вариантах с чарами аура снята, в «Цепи молний» стоит «Эффективность II». При половинной регенерации маны от этой замены лучше отказаться.',
        [['dual-pair-guard','Редкий шлем · аура'],['dual-pair-lean','Редкий шлем · чары'],['dual-crownpair-guard','Корона · аура'],['dual-crownpair-lean','Корона · чары']]]
    ];
    return `<p>Для подвижного босса выбирайте «Цепь молний». Для долгой стоянки начните с «Грозы». Пара чар требует пяти шоков и 193 маны. Выигрыш зависит от того, как обновляется таймер «Грозы».</p>
    <p class="note17">Один босс 82-го уровня. Каждые 5 секунд бьём 4 секунды и отходим на одну. Урон в секунду усреднён за 30 секунд. Время первого залпа дано по медиане.</p>
    ${groups.map(([spirit,title,tip,choices])=>{
      const list=Array.isArray(choices)?choices:[[choices,'Аура без чар'],[choices+'-arc','Цепь молний'],[choices+'-rain','Гроза'],[choices+'-both','Оба заклинания']];
      return `<details class="round17" ${spirit==='205'?'open':''}><summary><strong>${spirit} духа</strong> · ${title}</summary><p>${tip}</p>
        <div class="rows17">${list.map(([tag,label])=>{
          const file='MM-07B-'+tag+'.xml', v=state.data.research17[file].model;
          return `<article><h4>${label}</h4>
            <dl><div><dt>Босс стоит</dt><dd>${fmt(v.still)}</dd></div><div><dt>Движется</dt><dd>${fmt(v.move)}</dd></div>
            <div><dt>Первый залп</dt><dd>${v.delay<0?'—':fmt(v.delay,2)+' с'}</dd></div>
            <div><dt>Мана/с</dt><dd>${signed(v.net)}</dd></div></dl>${researchLink17(file,tag+' · XML')}</article>`;
        }).join('')}</div></details>`;
    }).join('')}`;
  }

  function hero17(b) {
    if (b.id==='MM-07B') return ['Меч с фокусом или два меча', 'На первых картах используйте вращение против групп, обычный разрез против босса. В длинном бою совместите «Свирепость III» и «Быстрые атаки II». Начните с защитного комплекта на 188 духа.','core',lich17()];
    if (b.id==='MM-03B') return ['Два меча и защитная аура','Наносите обычные удары «Заряженным разрезом». Перед «Временным разрывом» проверьте, где стояли несколько секунд назад. Это место возврата.','storm',
      `<p>В «Слабости» расчётный предел физического удара — 10 795. Вне ауры — 9 500. В PoB 0.26 защита от уникальных целей требует отдельной поправки, поэтому в исходном XML видна меньшая цифра.</p>
       <p>Для повторной проверки взят исходный профиль с аурой. Расчёты тройного запуска Ткача к Хрономанту не относятся.</p>
       ${researchLink17('MM-03B-auto-practical90-aura.xml','Хрономант с аурой · XML')}`];
    if (b.id==='MM-06B') return ['Три заклинания от ударов мечами','Первого босса проще изучать с аурой «Слабости». Для атакующих чар смените её на «Сотворение чар при стихийном состоянии» с «Проводником молнии», «Морозной бомбой» и «Уязвимостью к стихиям».','storm',
      `<div class="rows17">
       <article><h4>Тройка для длинной фазы</h4><p>Первый залп в среднем через 2,86 с. За 30 с прибавка к серии мечами составляет 4,13–4,72%. На пике остаётся +31,09 маны/с.</p>${researchLink17('MM-06B-triple90.xml','Три заклинания · XML')}</article>
       <article><h4>Пара для короткой фазы</h4><p>Бомба и проклятие дают +7,80% за 30 с. При непрерывных атаках расход превышает восстановление на 35,49 маны/с.</p>${researchLink17('MM-06B-pair.xml','Бомба и проклятие · XML')}</article></div>
       <p class="note17">Для босса 82-го уровня бомба и проклятие нужны как минимум 18-го уровня.</p>`];
    const witch=b.id==='MM-01B';
    const [rush,miss,hit,limit]=witch?['12 950','10 520','17 225','36,25']:['9 311','7 514','12 396','36,81'];
    return ['Кинжал с фокусом и три тени','На группах используйте «Клинок ночи», против босса доводите «Нападение из тени» до завершающего удара. Начните со «Свирепостью III» и «Быстрыми атаками II». Отключите «Мрачную сделку».','dagger',
      `<div class="rows17">
      <article><h4>Ускорение</h4><p>${rush} урона/с за 30 секунд при трёх живых тенях. Подходит для частых перемещений.</p>${researchLink17(b.id+'-rush.xml','Быстрые атаки · XML')}</article>
      <article><h4>Повтор</h4><p>Если вторая волна промахивается, останется ${miss} урона/с. При полном попадании — ${hit}. Порог выгоды — ${limit}% возможного урона второй волны.</p>${researchLink17(b.id+'-echo.xml','Крещендо · XML')}</article></div>
      <p class="note17">${witch?'При уходе босса из-под повторных рывков вернитесь к ускорению. Держите ману выше 35%.':'Для повторов поставьте три большие руны вдохновения в шлем, перчатки и сапоги. В расчёте остаётся +21,83 маны/с.'}</p>`];
  }

  function latestPanel(b) {
    const [title,how,report,body]=hero17(b);
    const files=Object.entries(state.data.research17).filter(([,v])=>v.hero===b.id).sort(([a],[c])=>a.localeCompare(c));
    return `<section id="latest-result" data-hero="${b.id}">
      <div class="eyebrow">Итоги 1.7 · ${esc(b.name)} · уровень 90</div>
      <h3>${title}</h3><p>${how}</p>${body}
      <p class="note17">Здесь показаны расчёты PoB и модели боя. Файлы XML открываются в PoB 2. Для подсказок в игре выберите этап во вкладке «Прокачка».</p>
      <div class="foot17"><a class="source-link" href="${source17}${report}/README.md" target="_blank" rel="noopener">Условия и расчёты ↗</a>
      <a class="source-link" href="./downloads/v1.7/quickstart.zip" download>16 избранных XML ↓</a>
      <a class="source-link" href="./downloads/v1.7/all-132.zip" download>Все 132 XML ↓</a>
      <a class="source-link" href="https://github.com/Riannoni/poe2/blob/main/docs/FINAL-v1.7.md" target="_blank" rel="noopener">Общий гайд 1.7 ↗</a></div>
      ${files.length?`<details class="round17"><summary>Файлы исследования для этого героя · ${files.length}</summary>
       <p>Включены контрольные опыты и варианты с высоким расходом маны.</p>
       <div class="filelist17">${files.map(([name,v])=>researchLink17(name,v.level+' · '+name.replace(b.id+'-',''))).join('')}</div></details>`:''}
      <details class="round17"><summary>Отдельные проверки · Кузнец Китавы и «Живая молния»</summary>
       <p>Для сравнения с Личом 18/20 Кузнецу нужно попадать минимум 39,36% снарядов «Огненного шторма» при четырёх секундах контакта из пяти. Частота попаданий в самой игре пока неизвестна.</p>
       <div class="foot17">${[['storm','Огненный шторм'],['wide','Шторм с Мастерством огня'],['light','Шторм 18-го уровня'],['orb','Сфера солнца'],['ball','Огненный шар'],['ember','Янтарный шквал'],['duo','Шквал и шар']].map(([key,title])=>researchLink17('Smith-'+key+'.xml',title+' · XML')).join('')}
       <a class="source-link" href="${source17}smith/README.md" target="_blank" rel="noopener">Кузнец Китавы ↗</a>
       <a class="source-link" href="${source17}living/README.md" target="_blank" rel="noopener">Живая молния ↗</a></div></details>
    </section>`;
  }
