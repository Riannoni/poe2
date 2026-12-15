(() => {
  'use strict';

  const state = { data: null, buildId: null, variants: {}, tab: 'roadmap', mode: 'ratings', treeMode: 'main' };
  const $ = (selector) => document.querySelector(selector);
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const arr = (value) => Array.isArray(value) ? value : [];
  const number = (value) => value !== null && value !== undefined && value !== '' && Number.isFinite(Number(value)) ? Number(value) : null;
  const fmt = (value, digits = 0) => number(value) === null ? '—' : new Intl.NumberFormat('ru-RU', { maximumFractionDigits: digits }).format(Number(value));
  const percent = (value) => number(value) === null ? '—' : `${fmt(value, 1)}%`;
  const signed = (value) => number(value) === null ? '—' : `${Number(value) > 0 ? '+' : ''}${fmt(value, 1)}`;
  const list = (items, tag = 'ul', className = '') => arr(items).length ? `<${tag}${className ? ` class="${className}"` : ''}>${items.map((item) => `<li>${esc(item)}</li>`).join('')}</${tag}>` : '';
  const empty = (text) => `<div class="empty-state">${esc(text)}</div>`;
  const url = (value) => {
    if (!value) return '';
    try { const parsed = new URL(String(value), location.href); return ['https:', 'http:'].includes(parsed.protocol) ? esc(parsed.href) : ''; } catch { return ''; }
  };
  const colors = ['#d8b67d', '#b7a0e9', '#78c7b5', '#a8b7e5', '#8ccbd3'];
  const categories = [
    ['early', 'Акты 1–3'], ['late', 'Акты 4–6'], ['boss', 'Боссы · основной урон в секунду'],
    ['clear', 'Зачистка'], ['defence', 'Защита'], ['comfort', 'Удобство'],
  ];
  const tabs = [['roadmap', 'Прокачка'], ['skills', 'Камни'], ['rotation', 'Бой'], ['items', 'Экипировка'], ['passives', 'Дерево'], ['review','Сообщество'], ['tests','Эксперименты']];
  const icons = {
    download: '<svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    copy: '<svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><rect x="6" y="6" width="10" height="11" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="M13 6V3H3v11h3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };
  let treeView = null;

  function selectedBuild() { return state.data.builds.find((b) => b.id === state.buildId) || state.data.builds[0]; }
  function allProfiles(build) { return [...arr(build.variants), ...arr(build.campaignProfiles)]; }
  function selectedVariant(build) { return allProfiles(build).find((v) => v.id === state.variants[build.id]) || arr(build.variants)[0] || {}; }
  function manaScope(profile) { return profile.manaScope === 'wholepanel' ? 'Вся активная панель' : profile.manaScope || (profile.kind === 'campaign' ? 'Основная атака без вспомогательных умений и флакона' : ''); }
  function color(build) { return colors[state.data.builds.indexOf(build) % colors.length]; }
  function accent(build) { return `style="--accent:${color(build)}"`; }
  function defaultVariant(build) {
    return arr(build.variants).find(v=>v.id==="entry90") || arr(build.variants).find((v) => /practical.?90/i.test(`${v.id} ${v.label}`)) || arr(build.variants).find((v) => /practical|практич/i.test(`${v.id} ${v.label}`)) || arr(build.variants)[0];
  }
  function presetVariant(build, preset) {
    const exact = allProfiles(build).find(v=>v.id===preset);
    if(exact) return exact;
    if(['boss90','auto90','boss100'].includes(preset)){
      const base = preset==='boss100'?'ideal100':'practical90';
      return build.variants.find(v=>v.id===base+(preset==='auto90'?'-auto':'-manual'))||build.variants.find(v=>v.id===base);
    }
    const find = (name) => arr(build.variants).find((v) => `${v.id} ${v.label}`.toLowerCase().replace(/[-_\s]/g, '').includes(name));
    return find(preset) || (preset === 'recovery100' ? find('ideal100') : null) || (preset === 'practical90' ? arr(build.variants).find((v) => number(v.level) === 90) : null) || defaultVariant(build);
  }
  function comparisonPresets() {
    return `<div class="comparison-presets"><span>Профили всех пяти билдов</span><div class="preset-buttons">${[['campaign-A1','Акт 1'],['campaign-A6','Акт 6'],['campaign-M75','Карты'],['entry90','Покупки · 18'],['swap90','Клинки и руны'],['quality90','Доводка 20%'],['field90','Редкие вещи'],['solo-shield','Щит'],['solo-focus','Фокус'],['solo-lightAura','Фокус и аура'],['solo-curse','Скипетр и аура'],['upgrade90','Оружие с уровнями'],['practical90','Эталон · 90'],['auto-practical90-aura','Дорогая аура'],['ideal100','Урон 100'],['recovery100','Защита 100']].map(([id,label]) => {
      const active=state.data.builds.every((b) => selectedVariant(b).id === presetVariant(b,id)?.id);
      return `<button type="button" class="profile-tab ${active?'is-active':''}" data-comparison-preset="${id}" aria-pressed="${active}">${label}</button>`;
    }).join('')}</div></div>`;
  }
  function updateHash() {
    const params = new URLSearchParams({ build: state.buildId, profile: String(state.variants[state.buildId] || ''), tab: state.tab });
    history.replaceState(null, '', `#${params.toString()}`);
  }

  function renderMetadata() {
    $('#profile-count').textContent=state.data.builds.reduce((sum,b)=>sum+allProfiles(b).length,0);
    const m = state.data.meta || {};
    $('#meta-badges').innerHTML = [m.gameVersion && `<span class="meta-badge">PoE 2 · ${esc(m.gameVersion)}</span>`, m.revision && `<span class="meta-badge">Ревизия ${esc(m.revision)}</span>`, m.pobVersion && `<span class="meta-badge">PoB ${esc(m.pobVersion)}</span>`, m.checkedAt && `<span class="meta-date">Проверено: ${esc(m.checkedAt)}</span>`].filter(Boolean).join('');
    if (url(m.githubUrl)) $('#github-link').href = new URL(m.githubUrl, location.href).href;
    $('#data-notice').textContent = m.notice || '';
    $('#data-notice').hidden = !m.notice;
    const sources = arr(m.sources).filter((s) => url(s.url));
    $('#sources-list').innerHTML = sources.map((s) => `<a class="source-link" href="${url(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.title || s.url)}</a>`).join('') || '<p class="section-caption">Ссылки на источники не включены в этот набор данных.</p>';
  }

  function rankCell(ranking) {
    if (!ranking) return '<span class="quiet-label">—</span>';
    const rank = number(ranking.rank);
    return `<div class="rating"${ranking.reason ? ` title="${esc(ranking.reason)}"` : ''}><span class="rank ${rank === 1 ? 'is-first' : ''}">${rank === null ? '—' : fmt(rank)}</span><span class="rating-label">${esc(ranking.label || '')}</span></div>`;
  }

  function buildCell(build, showProfile = false) {
    const v = selectedVariant(build);
    return `<button type="button" class="table-build" data-select-build="${esc(build.id)}" ${accent(build)}><span class="build-dot" aria-hidden="true"></span><span>${esc(build.shortName || build.name)}<small>${esc(showProfile ? v.label || '' : build.weapon || build.className || '')}</small></span></button>`;
  }

  function metricCell(build, key, max) {
    const value = number(selectedVariant(build)[key]);
    const width = value === null || !max ? 0 : Math.max(0, Math.min(100, value / max * 100));
    return `<div ${accent(build)}><span class="compare-number">${fmt(value)}</span><div class="micro-track" aria-hidden="true"><div class="micro-fill" style="width:${width.toFixed(2)}%"></div></div></div>`;
  }

  function renderComparison() {
    document.querySelectorAll('[data-compare-mode]').forEach((button) => {
      const active = button.dataset.compareMode === state.mode;
      button.classList.toggle('is-active', active); button.setAttribute('aria-pressed', String(active));
    });
    const builds = state.data.builds;
    if (state.mode === 'ratings') {
      $('#comparison-caption').textContent = 'Оценки пяти исходных сборок. Первое место — лучший результат по этому критерию. Возможны одинаковые оценки. Время убийства в игре не измерено. Выберите строку, чтобы открыть подробный гайд и пояснения.';
      $('#comparison-content').innerHTML = `<div class="table-shell" tabindex="0" role="region" aria-label="Сравнение пяти билдов по этапам и стилю игры"><table class="compare-table"><thead><tr><th scope="col">Билд</th>${categories.map(([, title]) => `<th scope="col">${title}</th>`).join('')}</tr></thead><tbody>${builds.map((b) => `<tr class="${b.id === state.buildId ? 'selected' : ''}"><td>${buildCell(b)}</td>${categories.map(([key]) => `<td>${rankCell(b.rankings?.[key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="scroll-hint">Таблица прокручивается по горизонтали</p>`;
    } else {
      $('#comparison-caption').textContent = 'Числа для выбранного профиля каждого билда. Уровень и комплект вещей влияют на результат — сравнивайте сопоставимые этапы развития. Вклад всей ротации не учтён.';
      const maxima = Object.fromEntries(['dps', 'es', 'physMaxHit', 'eleMaxHit'].map((key) => [key, Math.max(0, ...builds.map((b) => number(selectedVariant(b)[key]) || 0))]));
      $('#comparison-content').innerHTML = `${comparisonPresets()}<div class="table-shell" tabindex="0" role="region" aria-label="Сравнение расчётных показателей Path of Building"><table class="compare-table"><thead><tr><th scope="col">Билд / профиль</th><th scope="col">Уровень</th><th scope="col">Урон в секунду</th><th scope="col">Энерг. щит</th><th scope="col">Физ. макс. удар</th><th scope="col">Стих. макс. удар</th><th scope="col">Баланс маны/с</th></tr></thead><tbody>${builds.map((b) => { const v = selectedVariant(b); return `<tr class="${b.id === state.buildId ? 'selected' : ''}"><td>${buildCell(b, true)}</td><td><span class="compare-number">${fmt(v.level)}</span></td>${['dps', 'es', 'physMaxHit', 'eleMaxHit'].map((key) => `<td>${metricCell(b, key, maxima[key])}${key==='dps'&&v.mode==='manual'?`<small class="compare-scope">${fmt(v.steadyDps)} с учётом времени на чары</small>`:''}</td>`).join('')}<td><span class="compare-number ${number(v.netMana) < 0 ? 'negative' : number(v.netMana) > 0 ? 'positive' : ''}">${signed(v.netMana)}</span>${v.kind === 'campaign' ? '<small class="compare-scope">Только основная атака</small>' : ''}</td></tr>`; }).join('')}</tbody></table></div>${builds.some((build) => selectedVariant(build).kind === 'campaign') ? '<p class="metric-footnote campaign-mana-notice">В профилях кампании баланс маны рассчитан только для основной атаки, без вспомогательных умений и флакона. Он не описывает расход всей активной панели.</p>' : ''}<p class="metric-footnote">«Босс» и «Аура» меняют кинжальные профили. Для мечей остаётся базовый комплект того же уровня. «Защита 100» выбирает профиль восстановления, если он предусмотрен; иначе остаётся основной профиль 100-го уровня. Профиль каждого билда также можно изменить отдельно. Полосы нормированы внутри каждого столбца.</p><p class="scroll-hint">Таблица прокручивается по горизонтали</p>`;
    }
  }

  const storeKey='melee-mages-progress-15';
  let saved={};
  try { saved=JSON.parse(localStorage.getItem(storeKey)||'{}')||{} } catch {}
  const marked=(b,i)=>!!saved[b.id+'-'+i];
  const dagger=b=>['MM-01B','MM-02A'].includes(b.id);
  function hand(b,v) {
    const off=v.items.find(x=>x.slot==='Левая рука');
    const base=dagger(b)?'Кинжал':'Меч';
    if(!off)return base+' · две руки';
    if(/фокус/i.test(off.name))return base+' и фокус';
    if(/щит/i.test(off.name))return base+' и щит';
    if(/скипетр/i.test(off.name))return base+' и скипетр';
    return dagger(b)?'Два кинжала':'Два меча';
  }
  const styles={'MM-07B':'Простой старт','MM-03B':'Физическая защита','MM-06B':'Шок и стихии','MM-01B':'Тени и урон','MM-02A':'Тени и возврат'};
  const sigils={
    'MM-07B':'M25 5 10 23h10l-4 12 15-19H21z',
    'MM-03B':'M10 6h20M10 34h20M13 6v6l14 16v6M27 6v6L13 28v6M16 31h8',
    'MM-06B':'M20 3 8 21h9l-5 10 20-17h-9l2-5M4 20a16 16 0 0 0 27 11M36 20A16 16 0 0 0 10 8',
    'MM-01B':'M9 10 18 5l1 10-10 14 2 5 5-2M31 10 22 5l-1 10 10 14-2 5-5-2M5 22l10 6m20-6-10 6',
    'MM-02A':'M19 4a16 16 0 1 0 17 20A15 15 0 0 1 19 4ZM26 6v11m-5-5h10M15 20v9m-4-5h8'
  };
  function renderSelector() {
    $('#build-selector').innerHTML=state.data.builds.map(b=>`<button type="button" class="build-choice ${b.id===state.buildId?'is-active':''}" data-select-build="${b.id}" aria-pressed="${b.id===state.buildId}" ${accent(b)}>
      <svg class="sigil" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${sigils[b.id]}"/></svg>
      <span class="choice-top">${esc(b.className)} · ${esc(hand(b,selectedVariant(b)))}</span><span class="choice-name">${esc(b.shortName)}</span><span class="choice-weapon">${styles[b.id]}</span></button>`).join('');
  }
  function gemLine(g) {
    return `<div class="gem-chain"><strong class="main-gem">${esc(g.name)}</strong><div class="support-list">${g.supports.map((x,i)=>`<span class="support-chip"><b>${i+1}</b> ${esc(x)}</span>`).join('')}</div></div>`;
  }
  function gameLink(v){
    const attrs=window.OFFLINE||location.pathname.endsWith('/web/')?'data-game':`href="downloads/game/${esc(v.game.file)}" download`;
    const tag=attrs==='data-game'?'button':'a';
    return `<${tag} class="button game-button" ${attrs}>${icons.download} Для игры · .build</${tag}>`;
  }
  function highlights(b,v){
    const main=v.skills.find(s=>s.enabled&&shortSkill(s)===v.mainSkill);
    const spirit=v.spirit.total-v.spirit.unreserved;
    return `<div class="at-glance">
      <div><span class="eyebrow">${esc(hand(b,v))} · ${fmt(v.level)} УР.</span><h3>${esc(v.kind==='campaign'?v.plan.title:v.choice)}</h3><p>${esc(v.advice)}</p>${v.research?'<span class="model-note">Модель боя · без замеров в игре</span>':''}</div>
      <div><span class="eyebrow">${v.mainSkill==='Нападение из тени'?'СВЯЗКА ДЛЯ БОССА':'ОСНОВНАЯ СВЯЗКА'}</span>${gemLine(main)}<button class="small-action" data-jump="skills">Все камни →</button></div>
    </div><div class="vitals"><span>Жизнь <b>${fmt(v.life)}</b></span><span>Щит <b>${fmt(v.es)}</b></span><span>Дух <b>${v.level===5?"не нужен":fmt(spirit)+" из "+fmt(v.spirit.total)}</b></span><span>Мана <b>${signed(v.netMana)}/с</b></span></div>`
  }



  function stat(label, value, detail = '', className = '') {
    return `<div class="stat"><span class="stat-label">${esc(label)}</span><span class="stat-value ${className}">${value}</span>${detail ? `<span class="stat-detail">${esc(detail)}</span>` : ''}</div>`;
  }

  function renderBuild() {
    const b = selectedBuild(), v = selectedVariant(b);
    renderSelector();
    const link = !window.OFFLINE && !location.pathname.endsWith('/web/') ? url(v.download) : '', guide = url(b.guideUrl);
    const manaClass = number(v.netMana) < 0 ? 'negative' : number(v.netMana) > 0 ? 'positive' : '';
    const resists = v.resists || {};
    const hasResists = ['fire', 'cold', 'lightning', 'chaos'].some((key) => number(resists[key]) !== null);
    $('#build-detail').style.setProperty('--accent', color(b));
    $('#build-detail').innerHTML = `
      <header class="detail-header"><div class="detail-heading"><div class="detail-kicker">${esc(b.className)} · ${esc(b.ascendancy)} · ${b.id}</div><h2>${esc(b.name)}</h2></div><a class="source-link" href="${guide}" target="_blank" rel="noopener noreferrer">Гайд на GitHub ↗</a></header>
      <div class="detail-body">${stagePicker(b,v)}${highlights(b,v)}
        <details class="calc"><summary>Характеристики и условия расчёта · ${fmt(v.dps)} урона/с основной атакой</summary>
      <div class="stats-grid">${stat('Основная атака / с', fmt(v.dps), v.mainSkill+(v.mode==='manual'?' · '+fmt(v.steadyDps)+' с учётом времени на чары':''))}${stat('Энергетический щит', fmt(v.es), `Жизнь: ${fmt(v.life)}`)}${stat('Физ. макс. удар', fmt(v.physMaxHit), 'При условиях профиля')}${stat('Стих. макс. удар', fmt(v.eleMaxHit), 'При условиях профиля')}${stat('Баланс маны / с', signed(v.netMana), `${manaScope(v) ? manaScope(v) + '. ' : ''}Запас: ${fmt(v.mana)}`, manaClass)}</div>
      <div class="secondary-stats"><span>Шанс попадания <b>${percent(v.hitChance)}</b></span><span>Дух <b>${fmt(v.spirit?.unreserved)} / ${fmt(v.spirit?.total)}</b> свободно</span>${hasResists ? `<span class="resist-list">Сопротивления ${[['fire','Огонь'],['cold','Холод'],['lightning','Молния'],['chaos','Хаос']].map(([key,title]) => `<span class="resist ${key}" title="${title}"><span class="resist-dot" aria-hidden="true"></span>${percent(resists[key])}<span class="sr-only"> ${title}</span></span>`).join('')}</span>` : ''}</div>
      ${v.notes ? `<p class="profile-note">${esc(Array.isArray(v.notes) ? v.notes.join('\n') : v.notes)}</p>` : ''}</details>
      <div class="actions">${gameLink(v)}${link ? `<a class="button button-primary" href="${link}" download><span class="button-icon">${icons.download}</span>Скачать PoB XML</a>` : '<button type="button" class="button button-primary" data-local-xml>Скачать PoB XML</button>'}<button type="button" class="button" data-copy-code ${v.code ? '' : 'disabled'}><span class="button-icon">${icons.copy}</span>Скопировать код PoB</button><button type="button" class="button button-subtle" data-show-code ${v.code ? '' : 'disabled'}>Показать код</button></div><div id="manual-copy" hidden></div><div class="howto"><a href="https://github.com/Riannoni/poe2/blob/main/docs/GAME-v1.6.md" target="_blank" rel="noopener">Как включить подсказки в игре ↗</a>${v.game.manual.length?`<p>Вручную в игре · ${esc(v.game.manual.join(' / '))}</p>`:''}${v.id==='choir90'?`<p>В «Удар грома» с амулета вручную поставьте ${esc(v.skills.find(s=>shortSkill(s)==='Удар грома').supports.join(', '))}.</p>`:''}</div></div>
      <nav class="content-tabs" aria-label="Разделы гайда">${tabs.map(([id,label]) => `<button type="button" class="content-tab ${state.tab === id ? 'is-active' : ''}" data-content-tab="${id}" aria-pressed="${state.tab === id}">${label}</button>`).join('')}</nav><div id="content-panel" class="content-panel"></div>`;
    renderPanel();
  }

  function stageSection(title, items, ordered = false) {
    return arr(items).length ? `<div class="stage-section"><h4>${esc(title)}</h4>${list(items, ordered ? 'ol' : 'ul')}</div>` : '';
  }


  const stages = ['Старт','Акт 1','Акт 2','Акт 3','Акт 4','Акт 5','Акт 6','Карты','Уровень 90','Уровень 100'];
  const selectedStep = (b,v) => v.kind==='campaign' ? b.campaignProfiles.indexOf(v) : (Number(v.level)===90 ? 8 : 9);
  const targetAt = (b,i) => i<8 ? b.campaignProfiles[i] : presetVariant(b,i===8?'entry90':'ideal100');
  const shortSkill = s => s.name.split(' ·')[0].trim();
  function stagePicker(b,v) {
    const step=selectedStep(b,v);
    const group=b.variants.filter(p=>Number(p.level)===Number(v.level));
    const sets=[...new Set(group.map(p=>p.tier))];
    const variants=sets.map(t=>{
      const kits=group.filter(p=>p.tier===t);
      return `<details class="kits" ${t===v.tier?'open':''}><summary>${esc(t)} · ${kits.length}</summary><div class="profile-tabs" role="group" aria-label="${esc(t)}">${kits.map(p=>`<button type="button" class="profile-tab ${p===v?'is-active':''}" data-profile="${esc(p.id)}" aria-pressed="${p===v}">${esc(p.choice||p.label)}<small>${fmt(p.buttons)} кноп. · ${fmt(p.spirit.unreserved)} Духа</small></button>`).join('')}</div></details>`;
    }).join('');
    const stats=`Ур. ${fmt(v.level)} · ${fmt(v.points)} очк. · ${fmt(v.buttons)} кноп.`;
    return `<div class="profile-label"><strong>Этап развития</strong><span class="profile-level">${stats}</span></div>
      <div class="step-bar" role="group" aria-label="Этап развития">${stages.map((s,i)=>`<button type="button" class="step ${marked(b,i)?'done':''} ${i===step?'is-active':''}" data-profile="${esc(targetAt(b,i).id)}" aria-pressed="${i===step}"><span>${marked(b,i)?'✓ ':''}${s}</span><small>${i<8?'ур. '+fmt(targetAt(b,i).level):'Комплекты'}</small></button>`).join('')}</div>
      ${group.length>1?`<div class="picks"><span>${step===8?'Быстрый выбор':'Цель'}</span>${(step===8?(dagger(b)?[['entry90','Старт'],['swap90','Пара с рунами'],[b.id==='MM-01B'?'solo-better18':'focus90','Фокус и аура'],['focus90',b.id==='MM-01B'?'Повтор':'Быстрые атаки']]:[['entry90','Старт'],['swap-rapid90','Карты'],['swap-rage90','Боссы'],[b.id==='MM-07B'?'focus-rapid90':'solo-lightAura','Фокус и аура'],['focus-rage90','Фокус на босса']]):[['ideal100','Урон'],['campaign100','До экспедиции'],['recovery100','Защита']]).filter(([id],i,a)=>a.findIndex(k=>k[0]===id)===i&&group.some(g=>g.id===id)).map(([id,t])=>`<button data-profile="${id}" class="quick ${v.id===id?'active':''}">${t}</button>`).join('')}</div>${step===8?discovery(b,v):''}<details class="wardrobe"><summary>Все комплекты · ${group.length} <span>${esc(v.choice)}</span></summary>${variants}</details>`:''}

      ${v.kind!=='campaign'&&b.variants.some(p=>p.id===v.id+'-manual')?`<p class="cost">На долгий бой с боссом рекомендуем <button class="small-action" data-profile="${esc(v.id)}-manual">ручное «Отчаяние»</button>. Для игры без дополнительной кнопки выберите ауру и проверьте потери защиты.</p>`:''}`;
  }
  function review(b) {
    const a=b.review;
    return `<div class="cost"><strong>Лидеры poe.ninja · 15 декабря</strong><p>${esc(b.meta14)}</p><a class="source-link" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v1.4/meta">Открыть расчёты и ограничения ↗</a></div><div class="panel-intro"><div><h3>${esc(a.author)}</h3><p>${esc(a.match)}</p></div></div>
      <div class="review-grid">${[['Почему я выбрал бы этот гайд',a.edge],['Что меняем у нас',a.fix],['Где остаётся разрыв',a.limit]].map(([k,t])=>`<article><h4>${k}</h4><p>${esc(t)}</p></article>`).join('')}</div>
      <p class="transition">${esc(b.check)}</p><div class="actions">${a.links.map(([n,l])=>`<a class="source-link" href="${url(l)}" target="_blank" rel="noopener noreferrer">${esc(n)}</a>`).join('')}<a class="source-link" href="https://github.com/Riannoni/poe2/blob/main/docs/COMPARISON-v1.3.md">Все пять сравнений</a></div>`;
  }
  function discovery(b,v) {
    const choices={
      'MM-07B':[['guard-rage90','Слабость + скорость'],['stormfast2090','Гроза'],['arcfast90','Цепь молний'],['cascade90','Двойной запуск']],
      'MM-06B':[['auto-practical90-aura','Защитная аура'],['triple90','Три заклинания'],['conduit90','Два заклинания']],
      'MM-01B':[['strong90','Стойкие тени'],['fast90','Двойной удар'],['choir90','Хор бури']],
      'MM-02A':[['strong90','Стойкие тени'],['explode90','Взрывы теней']],
    }[b.id];
    if(!choices) return '';
    return `<div class="picks research-picks"><span>Автоматика · 1.6</span>${choices.map(([id,label])=>
      `<button class="quick ${v.id===id?'active':''}" data-profile="${id}" aria-pressed="${v.id===id}">${label}</button>`
    ).join('')}<button class="small-action" data-jump="tests">Сравнить варианты →</button></div>`;
  }
  function researchIndex(b) {
    const group=b.variants.filter(p=>p.research);
    const guide='<a class="source-link" href="https://github.com/Riannoni/poe2/blob/main/docs/AUTOMATION-v1.6.md" target="_blank" rel="noopener">Условия перехода и расчёты ↗</a>';
    if(!group.length)return `<div class="cost"><strong>Хрономант · уровень 90</strong><p>Оставьте два меча. На дорогом комплекте «Цепь молний» даёт дефицит 10,3 маны/с. С защитной аурой остаётся +22,6 маны/с.</p><button class="small-action" data-route="${b.id}" data-to="auto-practical90-aura">Посмотреть вариант с аурой →</button> ${guide}</div>`;
    return `<div class="panel-intro"><div><span class="eyebrow">УРОВЕНЬ 90 · ВЕРСИЯ 1.6</span><h3>Как выбрать автоматику</h3>
      <p>Числа ниже получены в модели. Для сравнения смотрите, сколько длилась серия, попадали ли дополнительные удары и что теряет герой при замене.</p></div>${guide}</div>
      ${[...new Set(group.map(p=>p.tier))].map(t=>`<section class="study"><h4>${esc(t.replace('1.6 · ',''))}</h4>
        ${group.filter(p=>p.tier===t).map(p=>`<article><div><span class="eyebrow">${esc(p.research.kind)}</span>
        <button class="study-choice" data-route="${b.id}" data-to="${p.id}">${esc(p.choice)} →</button></div>
        <p>${esc(p.research.result)}</p><p>${esc(p.research.price)}</p></article>`).join('')}</section>`).join('')}`;
  }
  function studyPanel(b,v){
    const r=v.research;
    const back=b.variants.find(p=>p.id===r.baseId);
    return `<div class="cost research"><strong>${esc(r.kind)} · модель боя</strong>
      <p>${esc(r.price)}</p>
      ${r.section==='hybrid'?'<p>Отрезки по 4 секунды атак и 1 секунде на отход. Серия без чар рассчитана с той же пятой поддержкой. Сравнение камней и вещей ниже начинается с исходного комплекта на четырёх поддержках.</p>':''}
      <div class="tools">
      <button class="small-action" data-route="${b.id}" data-to="${back.id}">Открыть исходный комплект · ${esc(back.choice)}</button>
      ${r.section==='hybrid'?'<button class="small-action" data-route="MM-07B" data-to="guard-rage90">Вернуть ауру и быстрые атаки</button>':''}
      <a class="source-link" target="_blank" rel="noopener" href="${url(r.url)}">Условия и результаты ↗</a></div>
      </div>`;
  }
  function tests(b) {
    return `${researchIndex(b)}<div class="cost"><strong>Проверки версии 1.5</strong><div class="tools">${["swords","cycle","gear"].map((x,i)=>`<a class="source-link" target="_blank" rel="noopener" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v1.5/${x}">${["Мечи · набор свирепости","Кинжалы · вторая волна теней","Цена рун и качества"][i]} ↗</a>`).join("")}</div></div><div class="panel-intro"><div><h3>Условия срабатывания</h3><a class="source-link" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v1.4/auto">Сравнить шок, критические удары и ауру ↗</a><a class="source-link" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v1.4/solo">Открыть проверки второй руки ↗</a><h4>Опыты версии 1.3</h4><p>Для этих проверок нужны дополнительные условия. Указанные эффекты не прибавлены к обычным комплектам.</p></div></div>${b.experiments.map(x=>`<article class="cost"><h4>${esc(x.title)}</h4><p>${esc(x.verdict)}</p><p>${esc(x.detail)}</p><a class="source-link" href="https://github.com/Riannoni/poe2/blob/main/lab/results/v1.3/experiments/${encodeURIComponent(x.xml)}">Экспериментальный XML</a></article>`).join('')||`<p>Для этого билда доступны обычные варианты с проклятием. Срабатывание от критов исследовано только у Лича теневых клинков.</p>`}<div class="actions"><a class="source-link" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v1.3/experiments/">Результаты четырёх экспериментов</a></div>`;
  }
  function deltaPanel(v){
    const d=v.delta;
    if(!d)return '';
    const labels={dps:'Основная атака',es:'Энерг. щит',physMaxHit:'Физ. удар',netMana:'Мана/с',spirit:'Свободно духа'};
    return `<details class="calc delta-panel" open><summary>Изменения относительно «${esc(d.label)}»</summary><div class="delta-row">${Object.entries(d.values).map(([k,x])=>`<span>${labels[k]} <b class="${x>0?'positive':x<0?'negative':''}">${signed(x)}${k==='dps'?'%':''}</b></span>`).join('')}</div>
    ${d.gems.length?list(d.gems):'<p>Состав связок прежний. Проверьте уровни и качество камней.</p>'}
    <p>${d.items.length?'Сверьте вещи · '+d.items.map(esc).join(', '):'Вещи те же.'}</p>
    <button class="small-action" data-advance="${esc(d.id)}">Посмотреть исходный комплект</button></details>`;
  }
  function verdict(b,v) {
    if(v.research)return studyPanel(b,v);
    const d=v.duel;
    if(d){
      const other=b.variants.find(p=>p.id===v.id.replace(d.mode,d.mode==='rapid'?'rage':'rapid')).duel;
      const a=d.mode==='rapid'?d:other,r=d.mode==='rage'?d:other;
      return `<div class="cost"><strong>Скорость или свирепость</strong>${v.id.startsWith('focus-')?'<p>На боссе с фокусом 12% модель даёт 15 348 урона/с со «Свирепостью III». На паре мечей с той же бронёй — 11 688. С фокусом 8% остаётся 12 951 урона/с при тех же остальных свойствах. Под «Слабостью» оценка порога физического удара повышается с 4 364 до 4 904 только с поправкой к PoB.</p><a class="source-link" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v1.5/swords/focus" target="_blank" rel="noopener">Условия сравнения ↗</a>':''}<p>За первые 2 с «Быстрые атаки II» дают ${fmt(a.map2Damage)} урона, «Свирепость III» — ${fmt(r.map2Damage)}. Набор 30 свирепости займёт около ${fmt(r.timeToMaxRage,1)} с непрерывных попаданий.</p><p>В модели на 30 с с отходами на 20% времени «Свирепость III» даёт ${fmt(r.boss30)} урона/с, «Быстрые атаки II» — ${fmt(a.boss30)}, «Эффективность II» — ${fmt(r.boss30Control)}. На старте нет готового шока или свирепости. Это расчёт серии, отдельно от цифры PoB выше.</p></div>`;
    }
    if(v.level===90){
      return `<div class="cost"><strong>${dagger(b)?'Два кинжала или фокус':'Как улучшить пару за 20 сфер'}</strong>
      <p>${dagger(b)?(b.id==='MM-01B'?'Начните с пары. С фокусом по подвижной цели оставьте «Быстрые атаки II». «Крещендо II» выгодно, когда второй рывок тоже попадает.':'После покупки кинжалов меняйте «Эффективность II» на «Быстрые атаки II», если хватает маны. Для автоматического «Отчаяния» потребуется фокус и нагрудник на 52 духа.'):'Мессер и оплавленный короткий меч с двумя большими рунами шторма. В шлем и нагрудник по большой руне вдохновения. На карты ставьте «Быстрые атаки II», на затяжного босса — «Свирепость III». Если не хватает маны, верните «Эффективность II».'}</p>
      <p>Пара с рунами и гнёздами стоит около 20 сфер возвышения по ценам 15 декабря. Камни умений и остальная экипировка покупаются отдельно.</p></div>`;
    }
    return '';
  }
  function renderRoadmap(b){
    const v=selectedVariant(b), step=selectedStep(b,v), s=v.plan;
    const more=step<9?targetAt(b,step+1):null;
    return `<div class="panel-intro"><div><span class="eyebrow">ШАГ ${step+1} ИЗ 10 · ${stages[step]}</span><h3>Что делать сейчас</h3></div><div class="step-nav"><label><input type="checkbox" data-mark="${step}" ${marked(b,step)?'checked':''}> Пройдено</label>${more?`<button class="button" data-advance="${esc(more.id)}">Далее · ${stages[step+1]} →</button>`:''}</div></div>
    <p class="gate">${esc(v.unlock)}</p>
    ${v.kind!=='campaign'?`<p class="kit-notes">${esc(v.notes)}</p>`:''}
    ${verdict(b,v)}
    <div class="plan-grid"><article>${stageSection('Порядок действий',s.steps,true)}<button class="small-action" data-jump="skills">Посмотреть связки →</button></article>
    <article>${stageSection('Приоритет вещей',s.gear)}
    <button class="small-action" data-jump="items">Показать комплект →</button></article>
    <article>${stageSection('Дерево и характеристики',s.passives)}<button class="small-action" data-jump="passives">Открыть дерево →</button></article></div>
    <div class="turns"><strong>На панели · ${fmt(v.buttons)}</strong><p>${v.actions.map(esc).join(' · ')}</p><strong>Работает автоматически</strong><p>${esc(v.automatic)}</p><button class="small-action" data-jump="rotation">Как играть на картах и боссах →</button></div>
    ${deltaPanel(v)}
    <p class="transition"><strong>${step===9?'Проверка комплекта.':'Условие перехода.'}</strong> ${esc(s.transition)}</p>
    <details class="calc"><summary>Кому подойдёт этот билд</summary><p>${esc(b.description)}</p>












    <div class="strengths-grid"><div class="strength-card"><h3>Сильные стороны</h3>${list(b.pros)}</div><div class="strength-card"><h3>Что нужно учитывать</h3>${list(b.cons)}</div></div></details>
    <details class="stage"><summary>Как получены оценки</summary><div class="stage-body">${categories.map(([key,title])=>`<div class="stage-section"><h4>${esc(title)} · ${fmt(b.rankings[key].rank)} место</h4><p>${esc(b.rankings[key].reason)}</p></div>`).join('')}</div></details>`;
  }
  function renderSkills(v) {
    const skills = [...arr(v.skills)].sort((a,b)=>Number(shortSkill(b)===v.mainSkill)-Number(shortSkill(a)===v.mainSkill));
    return `<div class="panel-intro"><div><h3>Навыки и поддержки</h3><p>Ставьте камни слева направо. Для метакамня указаны и чары, и их поддержки. Встроенные умения даёт экипировка или дерево.</p></div></div>${skills.length ? `<div class="skill-grid">${skills.map((skill) => `<article class="skill-card ${skill.enabled === false ? 'is-disabled' : ''}"><div class="skill-top"><h4 class="skill-title"><span class="skill-icon" aria-hidden="true"></span>${esc(skill.name)}</h4><span class="skill-status">${!skill.enabled?'Отключено':skill.granted?'Встроено':shortSkill(skill)===v.mainSkill?'Основное':v.actions.includes(shortSkill(skill))?'На панели':shortSkill(skill).startsWith('Сотворение чар')?'Метакамень':'Постоянное'}</span></div>${arr(skill.supports).length ? `<div class="support-list">${skill.supports.map((support,i) => `<span class="support-chip"><b>${i+1}</b> ${esc(support)}</span>`).join('')}</div>` : '<span class="no-supports">Без поддержек</span>'}</article>`).join('')}</div>` : empty('Список навыков отсутствует в этом профиле.')}`;
  }

  function renderRotation(b) {
    const v=selectedVariant(b), rotation=v.flow, buttons={regular:v.buttons};
    const campaignNotice = `${v.kind==='campaign'?'':'<p class="cost"><strong>Основные действия на геймпаде. </strong>'+esc(b.everyday)+'</p>'}<div class="turns"><strong>На панели</strong><p>${v.actions.map(esc).join(' · ')}</p><strong>Работает автоматически</strong><p>${esc(v.automatic)}</p></div>`;
    const counts = (buttons.regular !== undefined || buttons.max !== undefined) ? `<span class="button-count">Кнопки: <b>${esc(buttons.regular ?? '—')}</b> на панели${buttons.max !== undefined ? ` · до <b>${esc(buttons.max)}</b>` : ''}</span>` : '';
    return `<div class="panel-intro"><div><h3>Как играть</h3><p>Последовательность действий и условия, при которых работают основные усиления.</p></div>${counts}</div>${campaignNotice}<div class="rotation-grid">${[['clear','01 / КАРТЫ','Зачистка'],['boss','02 / ОДНА ЦЕЛЬ','Бой с боссом'],['safety','03 / КОНТРОЛЬ','Ресурсы и защита']].map(([key,kicker,title]) => `<article class="rotation-card"><span class="eyebrow">${kicker}</span><h3>${title}</h3>${arr(rotation[key]).length ? list(rotation[key],'ol','rotation-list') : '<p class="no-supports">Описание не включено в данные.</p>'}</article>`).join('')}</div>`;
  }

  function renderItems(v) {
    const items = arr(v.items);
    return `${v.level>=75?`<details class="calc market"><summary>Искать вещи на торговой площадке</summary><p>Фильтры стартового снаряжения в лиге «Завоеватели Рэкласта». В — сфера возвышения. Проверьте цену, характеристики и лигу перед обменом.</p><div class="tools">${selectedBuild().market.map(x=>`<a class="source-link" target="_blank" rel="noopener" href="${url(x.url)}">${esc(x.title)} ↗</a>`).join("")}</div></details>`:""}<div class="panel-intro"><div><h3>Экипировка профиля</h3><p>Откройте предмет, чтобы посмотреть его характеристики. Это расчётный комплект, а не список подтверждённых предложений на рынке.</p></div></div>${items.length ? `<div class="equipment-list">${items.map((item) => `<details class="equipment"><summary><span class="equipment-heading"><span class="equipment-slot">${esc(item.slot || '')}</span><span class="equipment-name">${esc(item.name || 'Предмет')}</span></span><span class="chevron" aria-hidden="true">⌄</span></summary><pre>${esc(item.raw || 'Исходные характеристики не включены в данные.')}</pre></details>`).join('')}</div>` : empty('Предметы отсутствуют в этом профиле.')}`;
  }

  function treeMarkup(tree) {
    const gained=new Set(arr(selectedVariant(selectedBuild()).treeDelta?.gain).map(x=>x.split(' · ').pop()));
    const allNodes = arr(tree?.nodes).filter((node) => number(node.x) !== null && number(node.y) !== null);
    if (!allNodes.length) { treeView = null; return ''; }
    const groups = { main: allNodes.filter((node) => !node.ascendancy), ascendancy: allNodes.filter((node) => node.ascendancy), all: allNodes };
    if (!groups[state.treeMode]?.length) state.treeMode = groups.main.length ? 'main' : 'all';
    const nodes = groups[state.treeMode];
    const nodeMap = new Map(nodes.map((node) => [String(node.id), node]));
    const xs = nodes.map((node) => Number(node.x)), ys = nodes.map((node) => Number(node.y));
    const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
    const radius = Math.max(12, Math.min(42, Math.max(maxX-minX,maxY-minY)/90));
    const padding = Math.max(140,radius*6);
    const bounds = { x:minX-padding, y:minY-padding, w:Math.max(500,maxX-minX+padding*2), h:Math.max(500,maxY-minY+padding*2) };
    treeView = { bounds, view:{...bounds}, nodes:nodeMap, radius, selected:null, pointer:null };
    const paths = arr(tree.edges).filter((edge) => Array.isArray(edge) && nodeMap.has(String(edge[0])) && nodeMap.has(String(edge[1]))).map(([a,b]) => {
      const start=nodeMap.get(String(a)), end=nodeMap.get(String(b));
      return `M${Number(start.x)},${Number(start.y)} L${Number(end.x)},${Number(end.y)}`;
    }).join(' ');
    return `<section class="tree-viewer" aria-label="Дерево выбранного профиля"><div class="tree-toolbar"><div class="tree-mode-tabs" role="group" aria-label="Часть дерева">${[['main','Основное дерево'],['ascendancy','Восхождение'],['all','Всё']].map(([mode,label]) => `<button type="button" data-tree-mode="${mode}" class="${state.treeMode===mode?'is-active':''}" aria-pressed="${state.treeMode===mode}" ${groups[mode].length?'':'disabled'}>${label}</button>`).join('')}</div><span class="tree-caption">${fmt(nodes.length)} взятых узлов</span><div class="tree-controls"><button type="button" data-tree-zoom="out" aria-label="Уменьшить дерево">−</button><span id="tree-zoom-label">100%</span><button type="button" data-tree-zoom="in" aria-label="Увеличить дерево">+</button><button type="button" data-tree-fit class="tree-fit">Показать целиком</button></div></div><div class="tree-layout"><div class="tree-canvas"><svg id="passive-tree" viewBox="${bounds.x} ${bounds.y} ${bounds.w} ${bounds.h}" role="group" aria-label="Интерактивное дерево пассивных умений. Выберите узел для просмотра свойств." tabindex="0"><path class="tree-edges" d="${paths}" fill="none" stroke-width="${Math.max(8,radius*.25)}"/>${nodes.map((node) => {
      const kind=String(node.type || '').toLowerCase();
      const big=/notable|keystone|start|socket/.test(kind);
      const r=radius*(/keystone/.test(kind)?1.65:big?1.35:1);
      return `<g class="tree-node ${gained.has(String(node.id))?'gained':''} ${node.ascendancy?'ascendancy-node':''} ${big?'notable-node':''}" data-tree-node="${esc(node.id)}" role="button" aria-label="${esc(node.name || 'Узел дерева')}" aria-pressed="false" tabindex="0" transform="translate(${Number(node.x)} ${Number(node.y)})"><title>${esc(node.name || 'Узел дерева')}${arr(node.stats).length ? ` — ${esc(node.stats.join('; '))}`:''}</title><circle class="node-hit" r="${r*2}"/><circle class="node-ring" r="${r}" stroke-width="${Math.max(6,radius*.2)}"/><circle class="node-core" r="${r*.35}"/></g>`;
    }).join('')}</svg><p class="tree-hint">Перетаскивайте дерево · выберите узел для просмотра</p></div><aside id="tree-inspector" class="tree-inspector"><span class="eyebrow">ПАССИВНОЕ УМЕНИЕ</span><h4>Выберите узел</h4><p>Здесь появятся его название и свойства.</p><div class="tree-legend"><span><i></i> Основное дерево</span><span><i class="ascendancy-key"></i> Восхождение</span></div></aside></div></section>`;
  }

  function renderPassives(v) {
    const passives = arr(v.passives);
    const tree = treeMarkup(v.tree);
    const d=v.treeDelta;
    const diff=`<details class="stage campaign-order"><summary>Изменения относительно «${esc(d.source)}» · вернуть ${d.refund.length}, заменить ${d.swap.length}, добавить ${d.gain.length}</summary><div class="stage-body">${stageSection('Вернуть',d.refund)}${stageSection('Заменить характеристику',d.swap)}${stageSection('Добавить, по номеру узла',d.gain)}${!d.refund.length&&!d.swap.length&&!d.gain.length?'Дерево совпадает.':''}</div></details>`;
    const order = v.kind === 'campaign' && arr(v.passiveOrder).length ? `<details class="passive-list-details campaign-order"><summary>Порядок взятия узлов на этом этапе <span class="chevron" aria-hidden="true">⌄</span></summary><ol class="passive-order-list">${v.passiveOrder.map((node) => `<li><span class="passive-order-point">${esc(node.point ?? '—')}</span><span>${esc(node.name || 'Узел дерева')}</span>${node.id !== undefined ? `<span class="passive-order-id">ID ${esc(node.id)}</span>` : ''}</li>`).join('')}</ol></details>` : '';
    const passiveCards = passives.length ? `<div class="passive-grid">${passives.map((passive) => `<article class="passive-card"><h4>${esc(passive.name || 'Узел дерева')}</h4>${arr(passive.stats).map((s) => `<p>${esc(s)}</p>`).join('')}${passive.id !== undefined ? `<span class="passive-id">ID ${esc(passive.id)}</span>` : ''}</article>`).join('')}</div>` : '';
    return `<div class="panel-intro"><div><h3>Выбранные пассивные умения</h3><p>Бирюзовым выделены новые узлы относительно указанного ниже этапа. Полное дерево можно открыть в PoB.</p></div></div>${diff}${order}${tree}${tree && passiveCards ? `<details class="passive-list-details"><summary>Все узлы списком <span class="chevron" aria-hidden="true">⌄</span></summary>${passiveCards}</details>` : passiveCards || (tree?'':empty('Список пассивных умений отсутствует в этом профиле.'))}`;
  }

  function renderPanel() {
    const b = selectedBuild(), v = selectedVariant(b);
    treeView = null;
    const renderers = { review: () => review(b), tests: () => tests(b), roadmap: () => renderRoadmap(b), skills: () => renderSkills(v), rotation: () => renderRotation(b), items: () => renderItems(v), passives: () => renderPassives(v) };
    $('#content-panel').innerHTML = (renderers[state.tab] || renderers.roadmap)();
    document.querySelectorAll('[data-content-tab]').forEach((button) => {
      const active = button.dataset.contentTab === state.tab;
      button.classList.toggle('is-active', active); button.setAttribute('aria-pressed', String(active));
    });
  }

  function applyTreeView() {
    const svg = $('#passive-tree');
    if (!treeView || !svg) return;
    const box = treeView.view;
    svg.setAttribute('viewBox', `${box.x} ${box.y} ${box.w} ${box.h}`);
    $('#tree-zoom-label').textContent = `${fmt(treeView.bounds.w/box.w*100)}%`;
  }

  function zoomTree(direction) {
    if (!treeView) return;
    const view=treeView.view, bounds=treeView.bounds;
    const factor=direction==='in'?.72:1/.72;
    const nextWidth=Math.min(bounds.w*1.6,Math.max(bounds.w/16,view.w*factor));
    const nextHeight=view.h*nextWidth/view.w;
    treeView.view={x:view.x+(view.w-nextWidth)/2,y:view.y+(view.h-nextHeight)/2,w:nextWidth,h:nextHeight};
    applyTreeView();
  }

  function selectTreeNode(id) {
    if (!treeView) return;
    const node=treeView.nodes.get(String(id));
    if (!node) return;
    treeView.selected=String(id);
    document.querySelectorAll('[data-tree-node]').forEach((el) => {
      const selected=el.dataset.treeNode===String(id);
      el.classList.toggle('is-selected',selected); el.setAttribute('aria-pressed',String(selected));
    });
    $('#tree-inspector').innerHTML=`<span class="eyebrow">${node.ascendancy?'ВОСХОЖДЕНИЕ':'ПАССИВНОЕ УМЕНИЕ'}</span><h4>${esc(node.name || 'Узел дерева')}</h4>${arr(node.stats).map((text) => `<p>${esc(text)}</p>`).join('') || '<p>Дополнительные свойства не указаны.</p>'}<span class="passive-id">ID ${esc(node.id)}</span>`;
  }

  let toastTimer;
  function toast(message) {
    clearTimeout(toastTimer); $('#toast').textContent = message; $('#toast').hidden = false;
    toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 3500);
  }

  function showCode(code, message = 'Код выделен — нажмите Ctrl+C или ⌘C, затем импортируйте его в Path of Building 2.') {
    const target = $('#manual-copy');
    if (!target || !code) return;
    target.hidden = false;
    target.className = 'manual-copy';
    target.innerHTML = `<p>${esc(message)}</p><textarea aria-label="Код импорта Path of Building" readonly></textarea>`;
    const textarea = target.querySelector('textarea');
    textarea.value = String(code); textarea.focus({ preventScroll: true }); textarea.select();
  }

  async function copyCode() {
    const buildId = state.buildId, variant = selectedVariant(selectedBuild()), code = variant.code;
    if (!code) return;
    let timeout;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await Promise.race([
        navigator.clipboard.writeText(String(code)),
        new Promise((_, reject) => { timeout = setTimeout(() => reject(new Error('Clipboard timed out')), 1500); }),
      ]);
      toast(`Код профиля «${variant.label || variant.id}» скопирован`);
    } catch {
      if (state.buildId === buildId && selectedVariant(selectedBuild()).id === variant.id) {
        showCode(code, 'Автоматическое копирование не завершилось. Код выделен — нажмите Ctrl+C или ⌘C.');
      }
    } finally {
      clearTimeout(timeout);
    }
  }

  document.addEventListener('change',event=>{
    if(!event.target.matches('[data-mark]'))return;
    const b=selectedBuild(),s=Number(event.target.dataset.mark);
    saved[b.id+'-'+s]=event.target.checked;
    const button=document.querySelectorAll('.step')[s];
    button.classList.toggle('done',event.target.checked);
    button.firstElementChild.textContent=(event.target.checked?'✓ ':'')+stages[s];
    try{localStorage.setItem(storeKey,JSON.stringify(saved));toast('Отметка сохранена в этом браузере')}catch{toast('Отметка сохранится до закрытия страницы')}
  });
  document.addEventListener('click', (event) => {
    if(event.target.closest('[data-game]')){
      const g=selectedVariant(selectedBuild()).game;
      try{
        const stream=new Blob([Uint8Array.from(atob(g.code),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate'));
        new Response(stream).blob().then(blob=>{
          const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=g.file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
        }).catch(()=>toast('Используйте архив .build на GitHub'));
      }catch{toast('Используйте архив .build на GitHub')}
      return;
    }
    const treeMode=event.target.closest('[data-tree-mode]');
    if (treeMode && state.data) { state.treeMode=treeMode.dataset.treeMode; renderPanel(); return; }
    const route=event.target.closest('[data-route]');
    if(route&&state.data){
      state.buildId=route.dataset.route;
      const b=selectedBuild();
      state.variants[b.id]=allProfiles(b).find(v=>v.id===(route.dataset.to||'campaign-start'))?.id||defaultVariant(b).id;
      state.tab='roadmap';state.treeMode='main';
      renderSelector();renderBuild();renderComparison();updateHash();
      $('#build-detail').scrollIntoView({block:'start'});return;
    }
    const preset=event.target.closest('[data-comparison-preset]');
    if (preset && state.data) {
      state.data.builds.forEach((b) => { state.variants[b.id]=presetVariant(b,preset.dataset.comparisonPreset)?.id; });
      renderComparison(); renderBuild(); updateHash(); return;
    }
    const treeNode=event.target.closest('[data-tree-node]');
    if (treeNode) { selectTreeNode(treeNode.dataset.treeNode); return; }
    const treeZoom=event.target.closest('[data-tree-zoom]');
    if (treeZoom) { zoomTree(treeZoom.dataset.treeZoom); return; }
    if (event.target.closest('[data-tree-fit]') && treeView) { treeView.view={...treeView.bounds}; applyTreeView(); return; }
    const mode = event.target.closest('[data-compare-mode]');
    if (mode && state.data) { state.mode = mode.dataset.compareMode; renderComparison(); return; }
    const build = event.target.closest('[data-select-build]');
    if (build && state.data) {
      const fromTable = build.classList.contains('table-build');
      state.buildId = build.dataset.selectBuild;
      state.treeMode = 'main';
      renderSelector(); renderBuild(); renderComparison(); updateHash();
      if (fromTable) $('#build-detail').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
      return;
    }

    const advance=event.target.closest('[data-advance]');
    if(advance){state.variants[state.buildId]=advance.dataset.advance; state.treeMode='main'; renderBuild();renderComparison();updateHash();$('.step-bar .is-active')?.focus({preventScroll:true});$('#build-detail').scrollIntoView({block:'start'}); return;}
    const jump=event.target.closest('[data-jump]');
    if(jump){state.tab=jump.dataset.jump;renderPanel();updateHash();$('.content-tab.is-active')?.focus({preventScroll:true});$('.content-tabs').scrollIntoView({block:'start'});return;}
    if(event.target.closest('[data-local-xml]')){
      const v=selectedVariant(selectedBuild());
      try{
        const raw=atob(v.code.replace(/-/g,'+').replace(/_/g,'/'));
        const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));
        const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
        new Response(stream).blob().then(blob=>{
          const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=v.download.split('/').slice(-2).join('-');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
        }).catch(()=>showCode(v.code));
      }catch{showCode(v.code)}
      return;
    }
    const profile = event.target.closest('[data-profile]');
    if (profile && state.data) {
      state.variants[state.buildId] = profile.dataset.profile; state.treeMode='main';
      const wardrobe=profile.closest('.wardrobe');renderBuild();renderComparison();updateHash();if(wardrobe&&$('.wardrobe'))$('.wardrobe').open=true;
      const current = [...document.querySelectorAll('[data-profile]')].find((button) => (!wardrobe||button.closest(".wardrobe")) && button.dataset.profile === state.variants[state.buildId]);
      current?.focus({preventScroll:true});if(wardrobe){$('.wardrobe').open=false;$('.wardrobe summary').focus({preventScroll:true});$('.picks').scrollIntoView({block:'start'});}return;
    }
    const tab = event.target.closest('[data-content-tab]');
    if (tab && state.data) { state.tab = tab.dataset.contentTab; renderPanel(); updateHash(); if($('#content-panel').getBoundingClientRect().top>innerHeight*.62)$('.content-tabs').scrollIntoView({block:'start'}); return; }
    if (event.target.closest('[data-copy-code]') && state.data) { void copyCode(); return; }
    if (event.target.closest('[data-show-code]') && state.data) { showCode(selectedVariant(selectedBuild()).code); return; }
  });

  document.addEventListener('focusin',(event) => {
    const node=event.target.closest('[data-tree-node]');
    if (node) selectTreeNode(node.dataset.treeNode);
  });
  document.addEventListener('keydown',(event) => {
    const node=event.target.closest('[data-tree-node]');
    if (node && ['Enter',' '].includes(event.key)) { event.preventDefault(); selectTreeNode(node.dataset.treeNode); }
    if (event.target.id==='passive-tree' && treeView) {
      const distance=treeView.view.w*.08;
      if (event.key==='ArrowLeft') treeView.view.x-=distance;
      else if (event.key==='ArrowRight') treeView.view.x+=distance;
      else if (event.key==='ArrowUp') treeView.view.y-=distance;
      else if (event.key==='ArrowDown') treeView.view.y+=distance;
      else return;
      event.preventDefault(); applyTreeView();
    }
  });
  document.addEventListener('pointerdown',(event) => {
    const svg=event.target.closest('#passive-tree');
    if (!svg || !treeView || event.target.closest('[data-tree-node]') || event.button!==0) return;
    const rect=svg.getBoundingClientRect();
    const scale=Math.min(rect.width/treeView.view.w,rect.height/treeView.view.h);
    treeView.pointer={id:event.pointerId,x:event.clientX,y:event.clientY,startX:treeView.view.x,startY:treeView.view.y,scale};
    svg.setPointerCapture(event.pointerId); svg.classList.add('is-panning');
  });
  document.addEventListener('pointermove',(event) => {
    const drag=treeView?.pointer;
    if (!drag || drag.id!==event.pointerId) return;
    treeView.view.x=drag.startX-(event.clientX-drag.x)/drag.scale;
    treeView.view.y=drag.startY-(event.clientY-drag.y)/drag.scale;
    applyTreeView();
  });
  function endPan(event) {
    if (treeView?.pointer?.id!==event.pointerId) return;
    treeView.pointer=null; $('#passive-tree')?.classList.remove('is-panning');
  }
  document.addEventListener('pointerup',endPan);
  document.addEventListener('pointercancel',endPan);

  async function init() {
    try {
      const response = window.OFFLINE ? {ok:true,json:()=>window.OFFLINE} : await fetch('./data.json?v=16', { cache: 'no-cache' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (!data || !Array.isArray(data.builds) || !data.builds.length) throw new Error('В файле нет профилей билдов');
      state.data = data;
      data.builds.forEach(b=>{state.variants[b.id]='campaign-start'});
      const hash = new URLSearchParams(location.hash.slice(1));
      state.buildId = data.builds.some((b) => b.id === hash.get('build')) ? hash.get('build') : data.builds[0].id;
      if (allProfiles(selectedBuild()).some((v) => String(v.id) === hash.get('profile'))) state.variants[state.buildId] = hash.get('profile');
      if (tabs.some(([id]) => id === hash.get('tab'))) state.tab = hash.get('tab');
      renderMetadata(); renderComparison(); renderSelector(); renderBuild();
      $('#load-state').hidden = true; $('#app-content').hidden = false;
      if(hash.has('build')) $(state.tab==='roadmap'?'#build-detail':'.content-tabs').scrollIntoView({behavior:'instant'});
    } catch (error) {
      const target = $('#load-state');
      target.className = 'load-state error';
      target.innerHTML = `<div><h2>Не удалось загрузить данные</h2><p>Файл исследования сейчас недоступен. Обновите страницу или откройте материалы в репозитории. Расчётные показатели появятся после успешной загрузки.</p><a class="button" href="https://github.com/Riannoni/poe2" target="_blank" rel="noopener noreferrer">Открыть GitHub</a></div>`;
      console.error('Melee Mages data load:', error);
    }
  }

  void init();
})();
