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
    ['early', 'Акты 1–3'], ['late', 'Акты 4–6'], ['boss', 'Боссы · основной DPS'],
    ['clear', 'Зачистка'], ['defence', 'Защита'], ['comfort', 'Удобство'],
  ];
  const tabs = [['roadmap', 'Прокачка'], ['skills', 'Навыки'], ['rotation', 'Ротация'], ['items', 'Экипировка'], ['passives', 'Пассивки']];
  const icons = {
    download: '<svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    copy: '<svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><rect x="6" y="6" width="10" height="11" rx="2" stroke="currentColor" stroke-width="1.4"/><path d="M13 6V3H3v11h3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };
  let treeView = null;

  function selectedBuild() { return state.data.builds.find((b) => b.id === state.buildId) || state.data.builds[0]; }
  function allProfiles(build) { return [...arr(build.variants), ...arr(build.campaignProfiles)]; }
  function selectedVariant(build) { return allProfiles(build).find((v) => v.id === state.variants[build.id]) || arr(build.variants)[0] || {}; }
  function manaScope(profile) { return profile.manaScope === 'wholepanel' ? 'Вся активная панель' : profile.manaScope || (profile.kind === 'campaign' ? 'Основная атака; без utility и флакона' : ''); }
  function color(build) { return colors[state.data.builds.indexOf(build) % colors.length]; }
  function accent(build) { return `style="--accent:${color(build)}"`; }
  function defaultVariant(build) {
    return arr(build.variants).find((v) => /practical.?90/i.test(`${v.id} ${v.label}`)) || arr(build.variants).find((v) => /practical|практич/i.test(`${v.id} ${v.label}`)) || arr(build.variants)[0];
  }
  function presetVariant(build, preset) {
    const find = (name) => arr(build.variants).find((v) => `${v.id} ${v.label}`.toLowerCase().replace(/[-_\s]/g, '').includes(name));
    return find(preset) || (preset === 'recovery100' ? find('ideal100') : null) || (preset === 'practical90' ? arr(build.variants).find((v) => number(v.level) === 90) : null) || defaultVariant(build);
  }
  function comparisonPresets() {
    return `<div class="comparison-presets"><span>Профили всех пяти билдов</span><div class="preset-buttons">${[['practical90','Уровень 90'],['ideal100','Урон 100'],['recovery100','Защита 100']].map(([id,label]) => {
      const active=state.data.builds.every((b) => selectedVariant(b).id === presetVariant(b,id)?.id);
      return `<button type="button" class="profile-tab ${active?'is-active':''}" data-comparison-preset="${id}" aria-pressed="${active}">${label}</button>`;
    }).join('')}</div></div>`;
  }
  function updateHash() {
    const params = new URLSearchParams({ build: state.buildId, profile: String(state.variants[state.buildId] || ''), tab: state.tab });
    history.replaceState(null, '', `#${params.toString()}`);
  }

  function renderMetadata() {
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
      $('#comparison-caption').textContent = 'Места внутри выбранной пятёрки: 1 — наиболее предпочтительный по параметру; равные места допустимы. Оценки не являются замером времени убийства. Выберите строку, чтобы открыть подробный гайд и пояснения.';
      $('#comparison-content').innerHTML = `<div class="table-shell" tabindex="0" role="region" aria-label="Сравнение пяти билдов по этапам и стилю игры"><table class="compare-table"><thead><tr><th scope="col">Билд</th>${categories.map(([, title]) => `<th scope="col">${title}</th>`).join('')}</tr></thead><tbody>${builds.map((b) => `<tr class="${b.id === state.buildId ? 'selected' : ''}"><td>${buildCell(b)}</td>${categories.map(([key]) => `<td>${rankCell(b.rankings?.[key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="scroll-hint">Таблица прокручивается по горизонтали</p>`;
    } else {
      $('#comparison-caption').textContent = 'Числа для выбранного профиля каждого билда. Уровень и комплект вещей влияют на результат — сравнивайте сопоставимые этапы развития. Основной DPS не включает автоматически всю ротацию.';
      const maxima = Object.fromEntries(['dps', 'es', 'physMaxHit', 'eleMaxHit'].map((key) => [key, Math.max(0, ...builds.map((b) => number(selectedVariant(b)[key]) || 0))]));
      $('#comparison-content').innerHTML = `${comparisonPresets()}<div class="table-shell" tabindex="0" role="region" aria-label="Сравнение расчётных показателей Path of Building"><table class="compare-table"><thead><tr><th scope="col">Билд / профиль</th><th scope="col">Уровень</th><th scope="col">Основной DPS</th><th scope="col">Энерг. щит</th><th scope="col">Физ. макс. удар</th><th scope="col">Стих. макс. удар</th><th scope="col">Баланс маны/с</th></tr></thead><tbody>${builds.map((b) => { const v = selectedVariant(b); return `<tr class="${b.id === state.buildId ? 'selected' : ''}"><td>${buildCell(b, true)}</td><td><span class="compare-number">${fmt(v.level)}</span></td>${['dps', 'es', 'physMaxHit', 'eleMaxHit'].map((key) => `<td>${metricCell(b, key, maxima[key])}</td>`).join('')}<td><span class="compare-number ${number(v.netMana) < 0 ? 'negative' : number(v.netMana) > 0 ? 'positive' : ''}">${signed(v.netMana)}</span>${v.kind === 'campaign' ? '<small class="compare-scope">Только основная атака</small>' : ''}</td></tr>`; }).join('')}</tbody></table></div>${builds.some((build) => selectedVariant(build).kind === 'campaign') ? '<p class="metric-footnote campaign-mana-notice">В профилях кампании баланс маны рассчитан только для основной атаки, без utility-навыков и флакона. Он не описывает расход всей активной панели.</p>' : ''}<p class="metric-footnote">«Защита 100» выбирает профиль восстановления, если он предусмотрен; иначе остаётся основной профиль 100-го уровня. Профиль каждого билда также можно изменить отдельно. Полосы нормированы внутри каждого столбца.</p><p class="scroll-hint">Таблица прокручивается по горизонтали</p>`;
    }
  }

  function renderSelector() {
    $('#build-selector').innerHTML = state.data.builds.map((b) => `<button type="button" class="build-choice ${b.id === state.buildId ? 'is-active' : ''}" data-select-build="${esc(b.id)}" aria-pressed="${b.id === state.buildId}" ${accent(b)}><span class="choice-top"><span>${esc(b.ascendancy || b.className || '')}</span><span class="choice-marker" aria-hidden="true"></span></span><span class="choice-name">${esc(b.shortName || b.name)}</span><span class="choice-weapon">${esc(b.weapon || '')}</span></button>`).join('');
  }

  function stat(label, value, detail = '', className = '') {
    return `<div class="stat"><span class="stat-label">${esc(label)}</span><span class="stat-value ${className}">${value}</span>${detail ? `<span class="stat-detail">${esc(detail)}</span>` : ''}</div>`;
  }

  function renderBuild() {
    const b = selectedBuild(), v = selectedVariant(b);
    const link = url(v.download), guide = url(b.guideUrl);
    const manaClass = number(v.netMana) < 0 ? 'negative' : number(v.netMana) > 0 ? 'positive' : '';
    const resists = v.resists || {};
    const hasResists = ['fire', 'cold', 'lightning', 'chaos'].some((key) => number(resists[key]) !== null);
    $('#build-detail').style.setProperty('--accent', color(b));
    $('#build-detail').innerHTML = `
      <header class="detail-header"><div class="detail-heading"><div class="detail-kicker"><span>${esc(b.className || '')}</span><span class="separator">/</span><span>${esc(b.ascendancy || '')}</span>${b.theme ? `<span class="separator">·</span><span>${esc(b.theme)}</span>` : ''}</div><h2>${esc(b.name)}</h2>${b.description ? `<p class="detail-description">${esc(b.description)}</p>` : ''}</div>${b.role ? `<span class="role-tag">${esc(b.role)}</span>` : ''}</header>
      <div class="detail-body"><div class="profile-label"><span>Профиль персонажа</span><span class="profile-level">${number(v.level) !== null ? `Уровень ${fmt(v.level)}` : ''}${number(v.points) !== null ? ` · ${fmt(v.points)} очков` : ''}</span></div>
      <div class="profile-tabs" role="group" aria-label="Профиль персонажа">${arr(b.variants).map((variant) => `<button type="button" class="profile-tab ${variant.id === v.id ? 'is-active' : ''}" data-profile="${esc(variant.id)}" aria-pressed="${variant.id === v.id}">${esc(variant.label || variant.id)}</button>`).join('')}</div>
      ${arr(b.campaignProfiles).length ? `<div class="campaign-profile-picker"><label for="campaign-profile">Этап прокачки</label><select id="campaign-profile" data-campaign-profile><option value="" disabled ${arr(b.campaignProfiles).some((profile) => profile.id===v.id)?'':'selected'}>Выбрать этап кампании</option>${b.campaignProfiles.map((profile) => `<option value="${esc(profile.id)}" ${profile.id===v.id?'selected':''}>${esc(profile.label || profile.id)}</option>`).join('')}</select><span>Навыки, вещи и дерево для этого этапа</span></div>` : ''}
      <div class="stats-grid">${stat('Основной DPS', fmt(v.dps), 'Расчёт Path of Building')}${stat('Энергетический щит', fmt(v.es), `Жизнь: ${fmt(v.life)}`)}${stat('Физ. макс. удар', fmt(v.physMaxHit), 'При условиях профиля')}${stat('Стих. макс. удар', fmt(v.eleMaxHit), 'При условиях профиля')}${stat('Баланс маны / с', signed(v.netMana), `${manaScope(v) ? manaScope(v) + '. ' : ''}Запас: ${fmt(v.mana)}`, manaClass)}</div>
      <div class="secondary-stats"><span>Шанс попадания <b>${percent(v.hitChance)}</b></span><span>Дух <b>${fmt(v.spirit?.unreserved)} / ${fmt(v.spirit?.total)}</b> свободно</span>${hasResists ? `<span class="resist-list">Сопротивления ${[['fire','Огонь'],['cold','Холод'],['lightning','Молния'],['chaos','Хаос']].map(([key,title]) => `<span class="resist ${key}" title="${title}"><span class="resist-dot" aria-hidden="true"></span>${percent(resists[key])}<span class="sr-only"> ${title}</span></span>`).join('')}</span>` : ''}</div>
      ${v.notes ? `<p class="profile-note">${esc(Array.isArray(v.notes) ? v.notes.join('\n') : v.notes)}</p>` : ''}
      <div class="actions">${link ? `<a class="button button-primary" href="${link}" download><span class="button-icon">${icons.download}</span>Скачать PoB XML</a>` : '<button type="button" class="button button-primary" disabled>XML недоступен</button>'}<button type="button" class="button" data-copy-code ${v.code ? '' : 'disabled'}><span class="button-icon">${icons.copy}</span>Скопировать код PoB</button><button type="button" class="button button-subtle" data-show-code ${v.code ? '' : 'disabled'}>Показать код</button>${guide ? `<a class="button button-subtle" href="${guide}" target="_blank" rel="noopener noreferrer">Полный гайд</a>` : ''}<span class="export-hint">Импорт выбранного профиля в Path of Building 2</span></div><div id="manual-copy" hidden></div></div>
      <nav class="content-tabs" aria-label="Разделы гайда">${tabs.map(([id,label]) => `<button type="button" class="content-tab ${state.tab === id ? 'is-active' : ''}" data-content-tab="${id}" aria-pressed="${state.tab === id}">${label}</button>`).join('')}</nav><div id="content-panel" class="content-panel"></div>`;
    renderPanel();
  }

  function stageSection(title, items, ordered = false) {
    return arr(items).length ? `<div class="stage-section"><h4>${esc(title)}</h4>${list(items, ordered ? 'ol' : 'ul')}</div>` : '';
  }

  function renderRoadmap(b) {
    const strengths = (arr(b.pros).length || arr(b.cons).length) ? `<div class="strengths-grid"><div class="strength-card"><h3>Сильные стороны</h3>${list(b.pros)}</div><div class="strength-card"><h3>Что нужно учитывать</h3>${list(b.cons)}</div></div>` : '';
    const reasons = categories.filter(([key]) => b.rankings?.[key]?.reason);
    const assessments = reasons.length ? `<details class="stage" style="margin-bottom:24px"><summary><span class="stage-title"><strong>Почему билд получил такие оценки</strong><small>Пояснения к сравнительной таблице</small></span><span class="chevron" aria-hidden="true">⌄</span></summary><div class="stage-body" style="padding-left:22px">${reasons.map(([key,title]) => `<div class="stage-section"><h4>${title}${number(b.rankings[key].rank) !== null ? ` · место ${fmt(b.rankings[key].rank)}` : ''}</h4><p style="font-size:1rem;line-height:1.65">${esc(b.rankings[key].reason)}</p></div>`).join('')}</div></details>` : '';
    const stages = arr(b.roadmap);
    return `${strengths}${assessments}<div class="panel-intro"><div><h3>Маршрут развития</h3><p>Двигайтесь по этапам. Условия перехода важнее одного лишь уровня персонажа.</p></div>${stages.length ? '<div class="roadmap-tools"><button type="button" class="small-action" data-expand-stages>Развернуть всё</button></div>' : ''}</div>${stages.length ? `<div class="timeline">${stages.map((s,i) => `<details class="stage roadmap-stage" ${i === 0 ? 'open' : ''}><summary><span class="stage-index">${String(i+1).padStart(2,'0')}</span><span class="stage-title"><strong>${esc(s.title || s.stage)}</strong>${s.stage && s.title ? `<small>${esc(s.stage)}</small>` : ''}</span>${s.level !== undefined && s.level !== null ? `<span class="stage-level">${esc(s.level)}${typeof s.level === 'number' ? ' ур.' : ''}</span>` : ''}<span class="chevron" aria-hidden="true">⌄</span></summary><div class="stage-body">${stageSection('Что делать',s.steps,true)}${stageSection('Навыки',s.skills)}<div class="stage-bottom-grid">${stageSection('Экипировка',s.gear)}${stageSection('Дерево',s.passives)}</div>${s.transition ? `<p class="transition"><strong>Переход дальше.</strong> ${esc(s.transition)}</p>` : ''}</div></details>`).join('')}</div>` : empty('Маршрут прокачки для этого билда пока не включён в данные.')}`;
  }

  function renderSkills(v) {
    const skills = arr(v.skills);
    return `<div class="panel-intro"><div><h3>Навыки и поддержки</h3><p>Точный набор выбранного профиля. Отключённые группы показаны отдельно по статусу; они не считаются активной ротацией.</p></div></div>${skills.length ? `<div class="skill-grid">${skills.map((skill) => `<article class="skill-card ${skill.enabled === false ? 'is-disabled' : ''}"><div class="skill-top"><h4 class="skill-title"><span class="skill-icon" aria-hidden="true"></span>${esc(skill.name)}</h4><span class="skill-status">${skill.enabled === false ? 'Отключён' : 'Включён'}</span></div>${arr(skill.supports).length ? `<div class="support-list">${skill.supports.map((support) => `<span class="support-chip">${esc(support)}</span>`).join('')}</div>` : '<span class="no-supports">Без поддержек</span>'}</article>`).join('')}</div>` : empty('Список навыков отсутствует в этом профиле.')}`;
  }

  function renderRotation(b) {
    const rotation = b.rotation || {}, buttons = b.buttons || {};
    const campaignNotice = selectedVariant(b).kind === 'campaign' ? '<p class="profile-note campaign-rotation-note">Ниже — конечная ротация билда. Набор действий текущего этапа смотрите в разделах «Навыки» и «Прокачка».</p>' : '';
    const counts = (buttons.regular !== undefined || buttons.max !== undefined) ? `<span class="button-count">Кнопки: <b>${esc(buttons.regular ?? '—')}</b> обычно${buttons.max !== undefined ? ` · до <b>${esc(buttons.max)}</b>` : ''}</span>` : '';
    return `<div class="panel-intro"><div><h3>Как играть</h3><p>Последовательность действий и условия, при которых работают основные усиления.</p></div>${counts}</div>${campaignNotice}<div class="rotation-grid">${[['clear','01 / КАРТЫ','Зачистка'],['boss','02 / ОДНА ЦЕЛЬ','Бой с боссом'],['safety','03 / КОНТРОЛЬ','Ресурсы и защита']].map(([key,kicker,title]) => `<article class="rotation-card"><span class="eyebrow">${kicker}</span><h3>${title}</h3>${arr(rotation[key]).length ? list(rotation[key],'ol','rotation-list') : '<p class="no-supports">Описание не включено в данные.</p>'}</article>`).join('')}</div>`;
  }

  function renderItems(v) {
    const items = arr(v.items);
    return `<div class="panel-intro"><div><h3>Экипировка профиля</h3><p>Откройте предмет, чтобы посмотреть его исходные характеристики. Это расчётный комплект, а не список подтверждённых предложений на рынке.</p></div></div>${items.length ? `<div class="equipment-list">${items.map((item) => `<details class="equipment"><summary><span class="equipment-heading"><span class="equipment-slot">${esc(item.slot || '')}</span><span class="equipment-name">${esc(item.name || 'Предмет')}</span></span><span class="chevron" aria-hidden="true">⌄</span></summary><pre>${esc(item.raw || 'Исходные характеристики не включены в данные.')}</pre></details>`).join('')}</div>` : empty('Предметы отсутствуют в этом профиле.')}`;
  }

  function treeMarkup(tree) {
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
      return `<g class="tree-node ${node.ascendancy?'ascendancy-node':''} ${big?'notable-node':''}" data-tree-node="${esc(node.id)}" role="button" aria-label="${esc(node.name || 'Узел дерева')}" aria-pressed="false" tabindex="0" transform="translate(${Number(node.x)} ${Number(node.y)})"><title>${esc(node.name || 'Узел дерева')}${arr(node.stats).length ? ` — ${esc(node.stats.join('; '))}`:''}</title><circle class="node-hit" r="${r*2}"/><circle class="node-ring" r="${r}" stroke-width="${Math.max(6,radius*.2)}"/><circle class="node-core" r="${r*.35}"/></g>`;
    }).join('')}</svg><p class="tree-hint">Перетаскивайте дерево · выберите узел для просмотра</p></div><aside id="tree-inspector" class="tree-inspector"><span class="eyebrow">ПАССИВНОЕ УМЕНИЕ</span><h4>Выберите узел</h4><p>Здесь появятся его название и свойства.</p><div class="tree-legend"><span><i></i> Основное дерево</span><span><i class="ascendancy-key"></i> Восхождение</span></div></aside></div></section>`;
  }

  function renderPassives(v) {
    const passives = arr(v.passives);
    const tree = treeMarkup(v.tree);
    const order = v.kind === 'campaign' && arr(v.passiveOrder).length ? `<details class="passive-list-details campaign-order"><summary>Порядок взятия узлов на этом этапе <span class="chevron" aria-hidden="true">⌄</span></summary><ol class="passive-order-list">${v.passiveOrder.map((node) => `<li><span class="passive-order-point">${esc(node.point ?? '—')}</span><span>${esc(node.name || 'Узел дерева')}</span>${node.id !== undefined ? `<span class="passive-order-id">ID ${esc(node.id)}</span>` : ''}</li>`).join('')}</ol></details>` : '';
    const passiveCards = passives.length ? `<div class="passive-grid">${passives.map((passive) => `<article class="passive-card"><h4>${esc(passive.name || 'Узел дерева')}</h4>${arr(passive.stats).map((s) => `<p>${esc(s)}</p>`).join('')}${passive.id !== undefined ? `<span class="passive-id">ID ${esc(passive.id)}</span>` : ''}</article>`).join('')}</div>` : '';
    return `<div class="panel-intro"><div><h3>Выбранные пассивные умения</h3><p>Показаны взятые узлы выбранного профиля. Порядок развития описан в разделе «Прокачка»; полное дерево доступно в файле PoB.</p></div></div>${order}${tree}${tree && passiveCards ? `<details class="passive-list-details"><summary>Все узлы списком <span class="chevron" aria-hidden="true">⌄</span></summary>${passiveCards}</details>` : passiveCards || (tree?'':empty('Список пассивных умений отсутствует в этом профиле.'))}`;
  }

  function renderPanel() {
    const b = selectedBuild(), v = selectedVariant(b);
    treeView = null;
    const renderers = { roadmap: () => renderRoadmap(b), skills: () => renderSkills(v), rotation: () => renderRotation(b), items: () => renderItems(v), passives: () => renderPassives(v) };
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

  document.addEventListener('click', (event) => {
    const treeMode=event.target.closest('[data-tree-mode]');
    if (treeMode && state.data) { state.treeMode=treeMode.dataset.treeMode; renderPanel(); return; }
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
    const profile = event.target.closest('[data-profile]');
    if (profile && state.data) {
      state.variants[state.buildId] = profile.dataset.profile;
      renderBuild(); renderComparison(); updateHash();
      const current = [...document.querySelectorAll('[data-profile]')].find((button) => button.dataset.profile === state.variants[state.buildId]);
      current?.focus({ preventScroll: true }); return;
    }
    const tab = event.target.closest('[data-content-tab]');
    if (tab && state.data) { state.tab = tab.dataset.contentTab; renderPanel(); updateHash(); return; }
    if (event.target.closest('[data-copy-code]') && state.data) { void copyCode(); return; }
    if (event.target.closest('[data-show-code]') && state.data) { showCode(selectedVariant(selectedBuild()).code); return; }
    const expand = event.target.closest('[data-expand-stages]');
    if (expand) {
      const stages = [...document.querySelectorAll('.roadmap-stage')];
      const shouldOpen = stages.some((stage) => !stage.open);
      stages.forEach((stage) => { stage.open = shouldOpen; });
      expand.textContent = shouldOpen ? 'Свернуть всё' : 'Развернуть всё';
    }
  });

  document.addEventListener('focusin',(event) => {
    const node=event.target.closest('[data-tree-node]');
    if (node) selectTreeNode(node.dataset.treeNode);
  });
  document.addEventListener('change',(event) => {
    if (!event.target.matches('[data-campaign-profile]') || !state.data) return;
    const profile=arr(selectedBuild().campaignProfiles).find((item) => String(item.id)===event.target.value);
    if (!profile) return;
    state.variants[state.buildId]=profile.id;
    state.treeMode='main';
    renderBuild(); renderComparison(); updateHash();
    $('#campaign-profile')?.focus({ preventScroll:true });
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
      const response = await fetch('./data.json', { cache: 'no-cache' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (!data || !Array.isArray(data.builds) || !data.builds.length) throw new Error('В файле нет профилей билдов');
      state.data = data;
      data.builds.forEach((b) => { state.variants[b.id] = defaultVariant(b)?.id; });
      const hash = new URLSearchParams(location.hash.slice(1));
      state.buildId = data.builds.some((b) => b.id === hash.get('build')) ? hash.get('build') : data.builds[0].id;
      if (allProfiles(selectedBuild()).some((v) => String(v.id) === hash.get('profile'))) state.variants[state.buildId] = hash.get('profile');
      if (tabs.some(([id]) => id === hash.get('tab'))) state.tab = hash.get('tab');
      renderMetadata(); renderComparison(); renderSelector(); renderBuild();
      $('#load-state').hidden = true; $('#app-content').hidden = false;
    } catch (error) {
      const target = $('#load-state');
      target.className = 'load-state error';
      target.innerHTML = `<div><h2>Не удалось загрузить данные</h2><p>Файл исследования сейчас недоступен. Обновите страницу или откройте материалы в репозитории. Расчётные показатели появятся после успешной загрузки.</p><a class="button" href="https://github.com/Riannoni/poe2" target="_blank" rel="noopener noreferrer">Открыть GitHub</a></div>`;
      console.error('Melee Mages data load:', error);
    }
  }

  void init();
})();
