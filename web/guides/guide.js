'use strict';
const byId=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const shapes={
  download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  share:'M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l2-2',
  external:'M6 18 18 6M7 6h11v11',next:'m9 6 6 6-6 6',down:'m6 9 6 6 6-6',close:'m6 6 12 12M6 18 18 6',
  sword:'M3 3l5 1 11 11-4 4L4 8ZM12 20l8-8M17 17l4 4M3 21l4-4M4 12l8 8M15 7l3-3 3-1-1 4-3 3M7 17l3-3',
  gem:'m3 9 5-6h8l5 6-9 12ZM3 9h18M12 21 8 9l4-6 4 6-4 12',
  shield:'m12 2 8 3v6q0 7-8 11-8-4-8-11V5Zm0 1v18',
  tree:'M12 8v3l-6 4m6-4 6 4M9 5a3 3 0 1 1 6 0 3 3 0 1 1-6 0M3 18a3 3 0 1 1 6 0 3 3 0 1 1-6 0m12 0a3 3 0 1 1 6 0 3 3 0 1 1-6 0',
  asc:'m3 6 5 4 4-7 4 7 5-4-2 11H5ZM6 21h12',
  star:'m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5Z',
  expand:'M3 9V3h6M3 15v6h6M15 3h6v6m-6 12h6v-6',
  help:'M2 12a10 10 0 1 1 20 0 10 10 0 1 1-20 0M9 9a3 3 0 1 1 5 2q-2 1-2 3m0 3h.01',
  book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14'
};
const icon=n=>'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="'+shapes[n]+'"/></svg>';
const sprite=n=>'./v2/art/'+n+'.webp';
const pics=['ChargedSlash','BladeOfNight','TemporalRift','HeraldOfThunder','ShadowAssault','EssenceRupture','Eviscerate','Perforate','InfernalStep','ShockAndAwe'];
const names=['Акт I','Акт II','Акт III','Акт IV','Акт V','Акт VI','Карты','Эндгейм'];
const levels=['1–15','16–31','32–45','46–53','54–60','61–64','65–75','76–100'];
const starts=[0,18,38,56,68,79,88,98];
const targets=[18,38,56,68,79,88,98,110];
const slots=['Правая рука','Левая рука','Нагрудник','Шлем','Перчатки','Сапоги','Пояс','Амулет','Кольцо','Кольцо'];
const heroes=['01','02','03','04','05','06','07','08','09','10'];
const read=k=>{try{return localStorage.getItem('riannoni.poe2.'+k)}catch{return null}};
const save=(k,v)=>{try{localStorage.setItem('riannoni.poe2.'+k,v)}catch{}};
const clamp=(n,max,min=0)=>Math.min(max,Math.max(min,Math.trunc(Number(n))||0));
const active=flag=>flag?' aria-current="true"':'';
const btn=(act,desc,symbol)=>'<button data-op="'+act+'" class="square" title="'+desc+'" aria-label="'+desc+'">'+icon(symbol)+'</button>';
function mark(text){
 return esc(text).replace(/(?<![A-Za-zА-Яа-яЁё])(?:LT\+(?:RB|LB|Y|X)|RB|LB|L1|L2|R1|R2|A|X|Y|B)(?![A-Za-zА-Яа-яЁё])/g,key=>'<kbd class="k'+key+'">'+key+'</kbd>');
}
function toast(text){
 const msg=byId('message');msg.textContent=text;msg.classList.add('visible');
 clearTimeout(tipTimer);tipTimer=setTimeout(()=>msg.classList.remove('visible'),2600);
}
function showDialog(d,title,body){
 d.innerHTML='<div class="pophead"><h2>'+title+'</h2>'+btn('close','Закрыть','close')+'</div>'+body;
 d.setAttribute('aria-label',title);
 if(!d.open)d.showModal();
 d.scrollTop=0;
}
names.push('Максимум'); levels.push('100'); starts.push(0); targets.push(123);
const pane=byId('popup'),endgame=7,repo='https://github.com/Riannoni/poe2';
let tipTimer,index,hero,chapter,code,nodes,edges,points,stage,selected,dagger,peak,maps,kit,budget;
let requestId=0,current='overview',zoom=1,slot=0,sections=[];
const cache=new Map();
const pointsKey=()=>code==='10'?'10.40.'+chapter+'.points':code+(code==='07'&&peak?'.max37':code==='07'&&budget?'.budget37':peak?'.max26':budget?'.budget27':maps?'.maps':code==='06'?'.pair':'')+'.points';
const planFile=()=>code==='10'?stage.file:peak?hero.peak.file:budget?budget.file:maps?hero.respec:hero.file;
const solo=id=>id==='08'||id==='09';
const route=(anchor='',n=chapter,id=code)=>'#'+id+'/'+(solo(id)?8:n+1)+(anchor?'/'+anchor:'')+(maps&&id===code&&n===7?'&route=maps':'');
const img=(file,alt='')=>'<img loading="lazy" src="'+sprite(file)+'" alt="'+esc(alt)+'">';
const ext=(url,title)=>'<a class="link" href="'+url+'" rel="noopener" target="_blank">'+esc(title)+' '+icon('external')+'</a>';
const stageTarget=()=>code==='10'?nodes.length:hero.standalone?110:hero.budget&&chapter===6?110:targets[chapter];
const stageNames=()=>code==='10'?hero.stages.map(s=>s.label):hero.standalone?['Эндгейм']:names.slice(0,hero.stages.length);
const pic=id=>'SkillGem'+pics[heroes.indexOf(id)];
const art=()=>({'Лич':'lich','Хрономант':'chrono','Ткач бурь':'storm','Маг крови':'bloodmage','Инферналистка':'infernalist'})[hero.ascName];
function ascFrom(index){
 const [name,from]=nodes[index-1];
 const previous=from?'От '+from+' · '+nodes[from-1][0]:'От старта класса';
 return `<span class="rank">${index}</span><span><b>${esc(name)}</b><small>${esc(previous)}</small></span>`;
}
function graph(at,expanded=false){
 const end=nodes.length;
 const max=expanded?end:Math.min(end,Math.max(28,stageTarget()+5,at+6));
 const visible=nodes.slice(0,max);
 const xs=visible.map(a=>a[2]),ys=visible.map(a=>a[3]);
 const w=expanded?900:540,h=expanded?560:260;
 const left=Math.min(...xs),top=Math.min(...ys),width=Math.max(...xs)-left,height=Math.max(...ys)-top;
 const z=Math.min((w-45)/width,(h-40)/height);
 const xy=visible.map(([,,x,y])=>[((x-left-width/2)*z+w/2).toFixed(2),((y-top-height/2)*z+h/2).toFixed(2)]);
 const parts=['<svg class="graph" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" aria-hidden="true">'];
 const scale=expanded?1.55:1;
 const goal=chapter>=endgame?end:stageTarget();
 const color=n=>n<=points?'done':n<=goal?'future':'later';
 const highlight=at-1;
 const parent=nodes[highlight][1];
 for(const [a,b] of edges){
   if(a>max||b>max)continue;
   const [x,y]=xy[a-1], [xx,yy]=xy[b-1];
   const state=(a===at&&b===parent||b===at&&a===parent)?'lead':color(Math.max(a,b));
   parts.push(`<path d="M${x} ${y}L${xx} ${yy}" class="${state}"/>`);
 }
 xy.forEach(([x,y],i)=>{
  const socket=visible[i][0]==='Гнездо для самоцвета';
  const major=visible[i][4],r=(major?4.7:2.9)*scale;
  parts.push(`<g class="${color(i+1)}${socket?' socket':''}" data-node="${i+1}"><title>${i+1}. ${esc(visible[i][0])}</title><circle cx="${x}" cy="${y}" r="${r}"/>${major?'<circle cx="'+x+'" cy="'+y+'" r="'+(r/2)+'" class="core"/>':''}</g>`);
 });
 const [x,y]=xy[highlight];
 parts.push(`<g class="selected" transform="translate(${x} ${y}) scale(${scale})"><circle r="9"/><circle class="pin" r="4"/></g></svg>`);
 return parts.join('');
}
function comparePaths(a,b,n,from,to){
 const both=Math.min(n,a.length,b.length);
 const list=arr=>new Map(arr.slice(0,both).map(([name,,,,,id],index)=>[id,{name,num:index+1}]));
 const old=list(a),next=list(b);
 const subtract=(x,y)=>[...x].filter(([id])=>!y.has(id)).map(([,s])=>s);
 const remove=subtract(old,next).reverse(),take=subtract(next,old);
 const changes=[...old].filter(([id,s])=>next.has(id)&&s.name!==next.get(id).name);
 const lines=(label,items)=>items.length?'<p><b>'+esc(label)+'</b></p><ol class="delta">'+items.map(s=>'<li><span>'+s.num+'</span>'+esc(s.name)+'</li>').join('')+'</ol>':'';
 let msg='<p class="diffstat">'+esc(from)+' → '+esc(to)+' · '+both+' очк. · совпадает '+(both-remove.length)+' из '+both+'</p>';
 if(n>both)msg+='<p>У второго плана расписаны первые '+both+' очков. Сравнение ограничено ими.</p>';
 if(!remove.length&&!changes.length)return msg+'<p>Все выбранные узлы совпадают.</p>';
 msg+='<p>Сверь номера по каждому плану. Сначала проверь требования к характеристикам у мечей и камней. Возвращай очки с концов веток.</p>';
 msg+=lines('Снять по плану «'+from+'» · '+remove.length,remove);
 if(changes.length)msg+=lines('Изменить характеристику в исходном плане',changes.map(([id,s])=>({num:s.num,name:s.name+' → '+next.get(id).name})));
 return msg+lines('Взять по плану «'+to+'» · '+take.length,take);
}
function openTree(){
 selected=Math.min(points+1,nodes.length);
 zoom=1;const target=chapter>=endgame?nodes.length:stageTarget();
 showDialog(pane,'Путь по дереву',`<p class="hint">${stageNames()[chapter]} · ориентир к концу этапа — ${target} обычных очков. У героя другого уровня число очков может отличаться. Иди с первого пропущенного шага. Очки Восхождения считаются отдельно.</p>
 <div class="fulltree"><div><div class="visual" id="map"></div><div class="zoom"><button data-op="out" aria-label="Отдалить">−</button><button data-op="reset">Вся ветка</button><button data-op="in" aria-label="Приблизить">+</button></div><div id="peek" class="step" aria-live="polite"></div><button class="download" data-op="set">Отметить до этого шага</button></div>
 <div id="routeList">${nodes.map((_,i)=>'<button data-idx="'+(i+1)+'" class="step">'+ascFrom(i+1)+'</button>').join('')}</div></div>`);
 showNode(selected,true);
}
function showNode(n,center){
 selected=clamp(n,nodes.length,1);
 byId('map').innerHTML=graph(selected,true); scaleMap();
 byId('peek').innerHTML=ascFrom(selected);
 const list=byId('routeList'), b=list.children[selected-1];
 list.querySelector('[aria-current]')?.removeAttribute('aria-current');
 b.setAttribute('aria-current','true');
 if(center)list.scrollTop=b.offsetTop-list.clientHeight*.3;
}
function calculate(){
 const values=[...byId('numbers').querySelectorAll('input')].map(e=>e.value.trim());
 const rate=values.pop().replace(',','.');
 const speed=/^\d{1,2}(\.\d{1,4})?$/.test(rate)?Number(rate):NaN;
 const [phys,...ele]=values.map(s=>{
   if(!s||/^[-–—]$/.test(s))return 0;
   const m=s.match(/^(\d{1,5})\s*[-–—]\s*(\d{1,5})$/);
   return m&&+m[1]<=+m[2]?((+m[1]+ +m[2])/2)*speed:NaN;
 });
 const rawChaos=kit?ele.pop():0;
 const sum=ele.reduce((a,b)=>a+b,0),fmt=n=>n.toLocaleString('ru-RU',{maximumFractionDigits:2});
 byId('result').textContent=phys+sum+rawChaos>0?'Физический '+fmt(phys)+' · Стихии '+fmt(sum)+(kit?' · Хаос '+fmt(rawChaos):'')+' · Всего '+fmt(phys+sum+rawChaos)+' урона/с':'Укажи диапазон от меньшего к большему и скорость больше нуля.';
}
function install(){
 showDialog(pane,'Как установить билд',`<ol><li>Скачай план <b>${planFile()}</b> в формате .build.</li><li>Помести файл в папку <b>BuildPlanner</b> своей установки.<p>Windows</p><code>%USERPROFILE%\\Documents\\My Games\\Path of Exile 2\\BuildPlanner</code><p>SteamOS и Bazzite</p><code>steamapps/compatdata/2694490/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/BuildPlanner</code></li><li>Открой в игре «План билда», выбери «${esc(hero.name)}» и назначь умения на кнопки вручную. ${kit&&chapter>=6?'Собери «Богохульство» вручную. Вложи «Отчаяние»'+(budget||(code==='07'&&peak)?' и «Возвышенное проклятие»':'')+'. Включи ауру.':''}</li></ol><p>В общем архиве 17 файлов. Распакуй их в BuildPlanner. ${code==='08'?'Вложи «Беззащитность» и «Возвышенное проклятие» в «Богохульство» вручную.':''}</p><a class="download" href="./plans/${planFile()}" download>${icon('download')}Скачать .build</a>`);
}

function calculator(){
 return `<details id="calculator"><summary>Калькулятор урона ${dagger?'кинжала':'меча'}</summary>
 <p>Введи числа из верхних строк одного оружия. Качество уже учтено. Если стихии нет, оставь её поле пустым.</p>
 <div id="numbers">${['Физический','Молния','Огонь','Холод',...(kit?['Хаос']:[]),'Атак в сек.'].map((l,i)=>'<label>'+l+'<input maxlength="20" value="'+(code==='10'?['97–131','3–158','','','1,81']:highMaps()?['84–155','7–159','','79–111','','1.81']:kit?(chapter>=4?['40–54','','','','115–319','1,45']:['45–75','1–20','','','','1,60']):['45–75','1–20','','','1,60'])[i]+'" placeholder="—"></label>').join('')}</div>
 <output id="result"></output><small>Сумма до применения навыка, критов и общих бонусов. ${kit?'Учитывается добавленный хаос. Впиши характеристики одной руки без повторного добавления свойств.':'Урон хаосом сюда не входит.'}</small></details>`;
}

function section(id,heading,content,right=''){
 sections.push([id,heading]);
 return `<section class="card" id="${id}"><header><h2>${heading}</h2>${right}</header><div class="pad">${content}</div></section>`;
}
function header(){
 const file=planFile(), title=file.replace('.build','');
 document.title=hero.name+' · '+stageNames()[chapter]+' · PoE 2';
 byId('choose').innerHTML=img(pic(code))+'<span>'+esc(hero.name)+'</span>'+icon('down');
 byId('hero').innerHTML=`
  <img class="hero-art ${art()}" fetchpriority="high" src="${sprite(art())}" alt="">
  <div class="hero-text">
    <div class="kicker">${hero.origin} ${icon('next')} ${hero.ascName} <i></i> ${code==='09'?'Меч и щит':dagger?'Два кинжала':'Два меча'}</div>
    <h1>${hero.name}</h1>
    <p>${esc(hero.intro)}</p>
    <div class="actions">
     <a class="download" href="./plans/${file}" download>${icon('download')}Скачать ${hero.peak||hero.standalone?title:'.build'}</a>
     ${canShop()?jump('shopping','Покупки по уровням'):''}
     <a class="compare-link" href="./compare/${['01','06','07','08','09','10'].includes(code)?'#b'+code:''}">Сравнить шесть сборок ↗</a>
     ${btn('install','Как установить план','help')}${btn('share','Скопировать ссылку с прогрессом','share')}
    </div>
  </div>`;
 byId('chapters').innerHTML='<div class="tabs">'+stageNames().map((n,i)=>`<button data-stage="${i}"${active(i===chapter)}>${n}</button>`).join('')+
  '</div><div class="dock"><button data-op="builds" aria-label="Выбрать билд">'+img(pic(code))+icon('down')+'</button><button data-op="stages">'+stageNames()[chapter]+icon('down')+'</button><button data-op="contents"><span id="part">Обзор</span>'+icon('down')+'</button></div>';
}
const levelLabel=i=>code==='10'?hero.stages[i].level:code==='07'&&i===5?'61–66':code==='07'&&i===6?'66–89':hero.standalone?'90':hero.budget&&i===7?'90–99':hero.budget&&i===6?'65–89':levels[i];
const canShop=()=>hero.budget?.trade&&chapter>=5&&chapter<=7;
const tradeUrl=k=>'https://www.pathofexile.com/trade2/search/poe2/Conquerors%20of%20Wraeclast/'+hero.budget.trade[k];
const tradeSlots=['bladePlus','benehi','chest90','helm90','howa','boots90','belt90','am3','rcha','ringtop'];
function shopping(){
 if(!canShop())return '';
 const ev=code==='07';
 const row=(id,what,price,why)=>`<div class="buy"><div>${id?ext(tradeUrl(id),what):'<b>'+esc(what)+'</b>'}<small>${esc(price)}</small></div><p>${mark(why)}</p></div>`;
 const offer=key=>{
  const item=hero.budget.market.find(o=>o.slot===key);
  return `<div class="buy"><div>${ext(item.url,item.name)}<small>${esc(item.price)}</small></div><p>${esc(item.tip)}</p></div>`;
 };
 const offers=(...keys)=>keys.map(offer).join('');
 return `<details id="shopping"><summary>Что покупать по уровням · до 200 div</summary>
 <p>Conquerors of Wraeclast · 22 декабря 2026. Поиски открывают похожие вещи на официальной торговле. Цены и имена лотов зафиксированы в 00:35–00:49 НСК, шлем обновлён в 01:17 НСК. Руны и качество в сумму не входят. Проверь требуемый уровень, характеристики и цену за один предмет.</p>
 ${ev?`<div class="callout"><strong>48 div + 123 хаоса + 15 экзальтов</strong> за 14 предметов. <a class="link" href="./v2/budget/07-act6.xml" download>Скачать PoB на 64-й уровень</a></div>
 <details><summary>Как проверялся комплект на 64-м</summary>
 <p>Первые 80 очков 07, четыре очка Восхождения и два изумруда. Взяты «Бездушная форма» и «Проводник некромантии».</p>
 <p>На 64-м уровне в PoB 1 971 здоровья, 2 965 щита и 1 061 маны. Из 148 духа свободно 3. На I доступно 83 силы, 104 ловкости и 199 интеллекта. До ограничения огонь 73%, холод 88%, молния 103%, хаос 77%. До 75% огня не хватает двух пунктов.</p>
 <p>На RB камень 14 с амулетом +2, на X камень 15/20 с мечом +4 и амулетом +2. Выпад стоит 29 маны. На 64-м серия стоит 78, на 65-м с Иш — 93, а с 66-го с «Эффективностью II» — 79. Не опускайся ниже 35% маны. На цели 64-го уровня в 2 м с помазанием «Острый клинок», ядром Визомы и «Точностью I» шанс попадания RB достигает 100%.</p>
 <p>В модели выбраны 25% регенерации маны из третьего акта и +5 к каждому атрибуту из четвёртого. Конверсия «Благослонности» задана вручную. Перед покупкой проверь свои награды и число очков.</p></details>`:''}
 <h3>64 · Сначала оружие и перчатки</h3>
 ${ev?offer('tuskspeed'):''}
 ${offers('bene64','blade64','howaplus')}
 ${ev?row('','Шок и трепет','66-й · LB','Камень 16, для пробы подойдёт 13. Поддержки — «Продление II», «Славная резня», «Тяжёлые снаряды II». Качество поднимай после проверки на обеих парах.')+row('','Вестник грома','30 духа','Возьми камень 14 при 103 ловкости. Добавь «Власть молний», «Живую молнию II» и «Увеличенную область II». Пятое гнездо X не требуется.'):''}
 ${ev?row('','Сияние Иш','65-й уровень','Четвёртая поддержка «Потрошения». Если гнёзд три, сохрани первые три камня. Второй экземпляр не нужен.'):''}
 ${ev?row('','Потрошение','обычное качество 20%','Сначала подними качество до четырёх ударов за заряд. Камень 15 требует 62 силы и 62 ловкости. С +4 на мече и +2 на амулете базовая цена X растёт с 57 до 92 маны до поддержек. С 66-го третьей ставь «Эффективность II» вместо I.'):''}
 <h3>64 · Защита и мана</h3>
 <p>Шесть вещей ниже и амулет Spirit Charm вместе дают 123% огня, 138% холода, 153% молнии и 77% хаоса до штрафов, дерева и квестов. Проверь оба комплекта в игре. Если меняешь лот, пересчитай остаток.</p>
 ${offers('helm64','boots64','belt64','ring2_64','ring64','chest64')}
 <h3>64 · Самоцветы и амулет</h3>
 <p>Ставь изумруды в открытые гнёзда на шагах 49 и 65. Сначала проверь расход маны с новым мечом. ${ev?'На II работает бонус амулета. Камень «Наступление» 13 с +3 или 14 с +2 даёт уровень 16. На основной меч при этом не рассчитывай.':''}</p>
 ${offers('amu2_64','jewel4_64')}
 <div class="callout">За все выбранные вещи с нагрудником ${ev?'48 div + 123 хаоса + 15 экзальтов':'48 div + 122 хаоса'}. Включены два изумруда за 26 div и амулет за 7 div. С простыми изумрудами сэкономишь 22 div. Сохрани остаток на карты, камни и гнёзда.</div>
 <details><summary>Запасной меч, простые изумруды и дорогой амулет</summary>${offers('blade3_64','jewel64','amu64')}</details>
 <h3>65–66 · Начало карт</h3>
 <p>Если текущий нагрудник держит удар, дождись 65-го. Для нечестивого облачения проверь 121 интеллекта. Хорошее кольцо и амулет можно оставить.</p>
 ${offers('chest65','ring65','amu66')}
 ${row('','Богохульство и Отчаяние',ev?'15 → 16':'камни 16-го уровня',ev?'С 64-го используй оба камня 15-го уровня. На 66-м повысь до 16 при 116 интеллекта. Вложи «Отчаяние» вручную.':'С 66-го при 116 интеллекта. Выключи оба танца, вложи «Отчаяние» вручную. Вместе с «Часом нужды» без поддержек нужно 90 духа.')}
 ${ev?'<h3>76 · Несколько редких врагов</h3><p>Сначала проверь связки и ветку хаоса. Для клича не требуется менять мечи, кольца или самоцветы. Покупки ниже можно отложить.</p>':''}
 <h3>75–89 · Ориентиры для следующих улучшений</h3>
 <p>Ниже — ориентиры из расчёта на 21 декабря. Покупки на 64-м частично заменяют эти вещи. Сверяй только недостающие слоты.</p>
 ${row('boots90','Сандалии хранителя песков','21 div','С 75-го при 101 интеллекта. Скорость 30%, щит 322, три сопротивления стихиям. Можно оставить временные.')}
 ${row('bladePlus','Оплавленный короткий меч','25 div','С 79-го при 82 силы и 102 ловкости. Справа на I. +4 к ближнему бою, скорость, добавленный урон и руна агонии Фенумы. Сначала проверь расход маны.')}
 <p>На 78-м повысь камни проклятия до 18 при 137 интеллекта, на 84-м доступны камни 19. Сохрани два гнезда дерева прокачки до перехода.</p>
 <h3>90 · Когда готово новое дерево</h3>
 ${row('rare4','Два изумруда','14 и 20 div','На 07-200 шаги 49 и 110, на 06RJ — 61 и 106. Четвёртое свойство усиливает удары по редким и уникальным целям. Хорошие старые изумруды можно перенести.')}
 ${row('heart','Сердце Колодца','9 div','В 07-200 шаг 65, в 06RJ шаг 101. Ищи именно дополнительный урон хаосом и щит от нагрудника. В расчёте 13% и 45%.')}
 ${ev?row('','Измор','30 духа','Оставь для боссов. С 66-го на зачистке замени его «Вестником грома» за те же 30 духа.'):row('','Сияние Иш','около 18 div','Доступно с 65-го, в плане стоит пятым на A. Покупай при готовом гнезде. Затем доведи основные камни до 20/20.')}
 <div class="callout">Прежняя оценка 173–175 div за комплект на 90-й включала амулет за 20 div. При цене 50 div итог уже может превысить 200 div. Оставь нынешний меч или возьми более простые изумруды, если не хватает на защиту.</div>
 <p><a class="link" data-jump="gear" href="#${code}/8/gear">Комплект на 90-й</a> · <a class="link" data-jump="transition" href="#${code}/8/transition">Сравнить деревья</a> · <a class="link" data-jump="links" href="#${code}/8/links">Профили</a></p>
 </details>`;
}
function budgetOverview(){
 if(code==='01')return `<div class="stats"><div>A · урон/с<b>93 268</b></div><div>LB · урон/с<b>108 379</b></div><div>Щит<b>4 673</b></div></div>
 <div class="callout">На шагах 58, 97 и 99 выбери интеллект. На шаге 76 поставь «Сердце Колодца», на 80 и 110 — изумруды. Сначала ${jump('transition','сравни деревья')}.</div>
 <details><summary>Что проверено в Path of Building</summary><p>Босс 82-го уровня в 2 м без заранее наложенного шока. В профиле 2 412 здоровья, 1 201 маны, 114 силы, 103 ловкости и 200 интеллекта. Доступно 35 из 145 духа. При удержании LB и клинке по перезарядке остаётся около 86 маны/с. Сравнивай A и LB отдельно.</p></details>`;

 const ev=code==='07';
 return `<div class="stats"><div>${mark(ev?'X · удар одной рукой':'LB · урон/с')}<b>${ev?'37 024':'130 554'}</b></div><div>Щит<b>4 962</b></div><div>Мана/с на ${mark(ev?'X':'LB')}<b>${ev?'+65':'+224'}</b></div></div>
 <div class="callout">${ev?'В расчёте 07-200 на шагах 103–105 стоят характеристики. Для защиты на Т12–Т13 продолжай основной план 07 с «Крепким барьером». Гнёзда на шагах 49, 65 и 110.':'На шагах 91–93 выбери ловкость.'} Вложи «Отчаяние»${ev?', «Возвышенное проклятие» и «Увеличенную область II»':' и «Возвышенное проклятие»'} в «Богохульство» вручную. Перед сбросом ${jump('transition','сравни деревья')} и проверь ${jump('links','профиль PoB')}.</div>
 <details><summary>Что проверено в Path of Building</summary>
 <p>90-й уровень, ${ev?'2 441':'2 412'} здоровья, ${ev?'1 197':'1 169'} маны, все четыре сопротивления по 75%. В комплекте I ${ev?'127 силы, 131 ловкости и 213 интеллекта.':'114 силы, 103 ловкости и 200 интеллекта. Запас ловкости всего одно очко.'} При 145 духа остаётся ${budget.spirit}.</p>
 <p>Босс 82-го уровня в 2 м, 0% сопротивления хаосу до «Отчаяния», −20% после. Без шока и запаса свирепости. Конверсия «Благослонности» задана вручную в PoB 2 v0.26.0.</p>
 <p>${mark(ev?'Удар X одной рукой в начале боя — 34 116, с поправкой на Иш — 37 024. A и X вместе стоят 163 маны. Дополнительный урон хаосом от Иш учтён отдельно от штатного расчёта PoB. Для проверки маны взято непрерывное применение X без других умений.':'A даёт 91 941 урона/с, непрерывное LB даёт 130 554. При исходных 50% сопротивления у цели LB даёт 76 156. В баланс маны включён «Проводящий клинок» по перезарядке.')}</p>
 </details>`;
}
function reaverIntro(){
 if(code==='10'){
   const stats=stage.stats, fmt=n=>n.toLocaleString('ru-RU');
   return `<div class="stats"><div>Удар X · одна рука<b>${fmt(stats.AverageDamage)}</b></div><div>Щит<b>${fmt(stats.EnergyShield)}</b></div><div>Мана на A → X<b>${52+stats.ManaCost}</b></div></div>
   <div class="callout"><strong>10 · 4.1 · Переход с 07</strong>
   <p>Оставь 07 для возврата. В игре выбери «10 · Грозовой потрошитель · 4.1 · Финал» и иди по числу доступных очков. На всех трёх этапах один порядок шагов.</p>
   <ol><li>${jump('transition','Сравни деревья')} и проверь ${jump('asc','8 очков Лича')}. Убери «Вечную жизнь» и предшествующий узел здоровья.</li>
   <li>В комплект I поставь оба редких меча. Проверь 88 силы, 102 ловкости и 137 интеллекта, затем ${jump('storm-runes','вставки и амулет')} и ${jump('jewels','четыре самоцвета')}.</li>
   <li>Собери ${jump('skills','связки камней')}. Выставь ${jump('play','наборы оружия')}. После A нажми X и проверь возврат на I.</li></ol></div>
   <details><summary>Расчёт в PoB и запас характеристик</summary>
   <p>В этом профиле ${fmt(stats.Life)} здоровья, 88 силы, 102 ловкости и 173 интеллекта. На I нет запаса ловкости. В обеих парах проверь сопротивления по 75% и 1 свободный дух из 169. Барьер от ковки в расчёт не входит.</p>
   <p>Босс 82-го уровня в 2 м, без шока и запаса свирепости. Один удар одной рукой после расхода заряда, с поправкой на «Волю Вириди», недавним критом и средней фазой «Слияния стихий». Вестник и повторные удары серии считаются отдельно.</p>
   <p><a class="link" href="#07/7/tree">Исходное дерево 07</a> · ${jump('links','Скачать профиль PoB')}</p></details>`;
 }
 if(code!=='07'||chapter<5)return '';
 const early=chapter<7;
 return `<div class="callout">${early?'В игре выбирай «07 · Гибридный потрошитель · 3.9». Это гибрид с Иш. '+(jump('atlas','Переход с 3.7')):
 'Сохрани «Шок и трепет» и «Вестник грома». «Измор» пригодится вместо вестника на одиночной цели.'}</div>
 <details><summary>Когда переходить на грозового потрошителя</summary>
 <p>Переходи на этапе Т15 с 8 очками Восхождения, двумя редкими мечами +4 и четырьмя самоцветами. Понадобятся 168 духа на обеих парах и 102 ловкости на I. «Разрыв души» остаётся, для лечения под щитом убираем «Вечную жизнь».</p>
 <p>План 10 версии 4.1 рассчитан на 105–115 очков. Уровни, зачарование, экипировка и условия расчёта отличаются от профиля 07-200.</p>
 <a class="link" href="#10/${early?1:2}/overview">Грозовой потрошитель →</a></details>`;
}
const onMaps07=()=>code==='07'&&chapter===6;
const highMaps=()=>onMaps07()&&stage===hero.stages[6].t12;
function mapSwitch(){
 if(!onMaps07()) return '';
 return `<div class="map-choice" role="group" aria-label="Экипировка и умения на картах">
  <button data-op="maplevel" data-level="76" aria-pressed="${!highMaps()}">Старт карт · 66–82</button>
  <button data-op="maplevel" data-level="83" aria-pressed="${highMaps()}">Т12–Т13 · 83+</button>
 </div>`;
}
function mapOverview(){
 return `<div class="stats"><div>Потрошение · УВС<b>58 508</b></div><div>Энергощит<b>4 342</b></div><div>Рунический барьер<b>379</b></div></div>
 <div class="callout">${mark('После A нажми X. В подсказке X должен стоять только I. С бивнями у Потрошения 9 666 УВС, с основной парой — 58 508.')} ${jump('play','Как закрепить комплект')}</div>
 <p class="hint">Показатели в убежище на 83-м уровне. Это сравнение двух комплектов на одном персонаже. Реальный урон по боссу зависит от цели и зарядов.</p>
 <details><summary>Защита, мана и требования к вещам</summary>
 <p>2 180 здоровья, 4 342 энергощита, 379 барьера. Восстановление щита 542,8/с после задержки 3,57 с. Восстановление барьера 19/с. Броня даёт 6% ожидаемого снижения физического урона, уклонение 1%, блок 0%.</p>
 <p>Огонь, холод, молния и хаос закрыты по 75%. До ограничения — 91%, 75%, 84% и 76%. При замене вещей особенно береги холод и хаос.</p>
 <p>86 силы, 129 ловкости, 244 интеллекта. При 86 силы не меняй ещё пять на интеллект, меч требует 82. После замены вещей проверь требования на обеих парах.</p>
 <p>1 016 маны, восстановление 472,2/с. На A → X нужно 215 маны, с кличем — 308. Если в серии мана падает ниже 35%, попробуй «Эффективность II» в третьем гнезде X.</p></details>
 <details><summary>Что доделать перед следующей картой</summary>
 <ol><li>Получи последние два очка Восхождения. Возьми «Область действия проклятий», затем «Разрыв души».</li>
 <li>Доведи качество «Оздоровления» до 20%. На 17-м без качества откат с поддержкой составляет 21,43 с. Применяй при неполном щите.</li>
 <li>Положи «Предзнаменование возрождения» в инвентарь и активируй. При малом количестве здоровья оно восстанавливает здоровье, ману и щит. При потере одного щита оно не сработает.</li></ol></details>
 <p>${jump('tree','Шаги 103–110')} · ${jump('skills','Связки камней')} · ${jump('gear','Экипировка на 83-м')}</p>`;
}
function shieldRoute(){
 if(!onMaps07())return '';
 return `<div class="callout"><strong>07 · 3.9 · Сначала энергощит</strong>
 <p>До шага 102 путь совпадает с 3.8. Если защита уже взята, продолжай с первого свободного узла ветки 106–110. В счётчик вводи только обычные очки.</p>
 <ol class="map-route">
 <li><b>103</b> · От шага 82 возьми ещё 15% к максимуму энергощита. В 3.8 это был шаг 112.</li>
 <li><b>104 → 105</b> · От шага 83 возьми ещё 15% щита (бывший 113), затем «Крепкий барьер». Он добавляет 40% щита, 5% урона проходит мимо. Вместе с «Бездушной формой» в защите видно 15% обхода. «Вечная жизнь» удерживает здоровье, пока есть щит.</li>
 <li><b>106 → 110</b> · Вернись к шагу 32. Иди влево через три малых узла перезарядки щита к «Моргане» на 109 и третьему гнезду на 110.</li></ol>
 <div class="line files">${[103,104,105,106,107,108,109,110].map(n=>`<button class="link" data-step="${n}">Шаг ${n}</button>`).join('')}</div></div>
 <details><summary>Перенос очков из 3.8 и путь после 110</summary>
 <p>Если в 3.8 от узла 102 ты ушёл вверх к характеристикам, сначала проверь требования экипировки и камней. Возвращай только лишние конечные узлы в порядке 105 → 104 → 103. Узлы щита, взятые раньше под номерами 112 и 113, оставь. При 86 силы не меняй ещё один узел на интеллект.</p>
 <p>Если продолжаешь основной 07 с «Острым клинком» на амулете, возьми «Разбивающую волну» на 111, интеллект и ветку «Неистовства» на 112–115. Шаги 116–119 ведут к «Освящённой короне», 120–123 дают ману и регенерацию. Не дублируй зачарование амулета.</p>
 <p>07-200 и 07-max — отдельные расчётные комплекты. В 07-200 на шагах 103–105 заложены характеристики для другой экипировки. Перед сменой <a class="link" href="#07/8/transition">сравни деревья</a>.</p></details>`;
}
function activeSkills(cards){
 return section('skills','Умения и поддержки',`${mapSwitch()}
  <div class="line"><small>Поддержки по порядку установки</small><button class="link" data-op="tips">Все подсказки</button></div>
  <p>${esc(stage.spiritOrder)}</p>
  <div class="cards">${cards}</div>
  <details><summary>Что поменять после 76-го уровня</summary>
  <p>Подними «Потрошение» и «Отчаяние» до 18/20. В третьем гнезде X замени «Эффективность II» на «Разъярение II». Перчатки дают свирепость при попадании в ближнем бою. Оставь «Сияние Иш» четвёртой и «Возвышенные заряды» пятыми.</p>
  <p>В «Шок и трепет» и «Вестник грома» вставь по отдельному «Губительному прикосновению» в четвёртые гнёзда. Удары этих умений получают шанс наложить истощение. Замени «Час нужды» на «Оздоровление» и привяжи его к L1.</p></details>
  <details><summary>Как использовать поджог и рунический барьер</summary>
  <p>«Прорыв сквозь реальность» даёт уникальный меч. Вручную вставь поддержки в это умение. «Очищающее пламя» усиливает поджог на 50% и добавляет расход барьера. При 379 барьера один рывок стоит 12. Оставляй его готовым для выхода из опасной зоны.</p>
  <p>В расширенном описании рывка на 83-м верхняя оценка поджога одной рукой — 27 787 урона в секунду. Это условная оценка для наложенного поджога. Не складывай её с УВС «Потрошения» или показателем другой руки.</p></details>
  <details><summary>Как двигаться быстрее</summary><p>«Быстрые атаки II» ускоряют сам выпад, «Ускорение перезарядки II» сокращает откат до 2,86 с. В опасной группе оставь Y для отхода и нажми L1, когда щит начнёт падать.</p></details>`, '<span class="tag">Дух 142 / 148</span>');
}

function atlasHint(){
 if(code==='10')return `<p class="callout">${esc(stage.treeHint)}</p>
 <p>На 105 и 110 очках с основного 07 возвращаются по 32 обычных очка. Если уже менял характеристики, сверяй итоговые значения на обеих парах.</p>
 <div class="line files">${[43,53,78,83,92,93,96,99,102,105,107,110,113,115].filter(n=>n<=nodes.length).map(n=>`<button class="link" data-step="${n}">${n} · ${esc(nodes[n-1][0])}</button>`).join('')}</div>`;
 if(code!=='07'||chapter<5||chapter>6)return '';
 return `<details id="atlas"><summary>Переход с 3.7 · четыре очка на 76-м уровне</summary>
 <p><b>Для старого 07 версии 3.7 с 99 обычными очками.</b> Переключись на I и II, проверь требования вещей. Номера для снятия относятся только к старому плану.</p>
 <ol><li>Сними «Естественную силу» (старый 33), затем два «Урона от стихий» (32 и 31).</li>
 <li>От шага 80 возьми «Горизонт событий» (86) и два «Урона хаосом» (87 и 88). Старые характеристики 86–88 переместились на 31–33. Они уже взяты.</li>
 <li>Сними старый 98 «Сила» в конце ветки от 97. В продолжение ветки хаоса сразу возьми новый 98 «Спагеттификация». Если три узла выше уже заменены, достаточно этого шага.</li></ol>
 <p>При прокачке с нуля просто следуй новому порядку. Гнёзда остаются на 49, 65 и 110. На 76-м с 6 очками Восхождения оставь «Вечную жизнь». Следующие два очка дадут «Разрыв души» для взрывов проклятых врагов.</p>
 <div class="line files">${[80,86,87,88,98,99].map(n=>`<button class="link" data-step="${n}">Шаг ${n}</button>`).join('')}</div>
 <p>В этом комплекте 2 239 здоровья и 4 104 щита. Сопротивление хаосу до ограничения падает с 80% до 73%. Потеря от предела составляет 2 п. п. Повторно проверь обе пары оружия.</p>
 <p><a class="link" href="./v2/budget/07-76.xml" download>PoB · 76-й уровень и 99 очков</a> · <a class="link" href="./v2/budget/07-Atlas-66.xml" download>PoB · старт карт</a></p>
 <details><summary>Если остался старый 07 версии 3.5</summary><p>Дополнительно сними «Молниеносный» и четыре узла скорости умений молнии (60–56 в 3.5). В 3.9 возьми шаги 58, 60, 61, 79 и 80.</p></details></details>`;
}
function overview(){
 let body=mapSwitch()+`<p class="goal">${mark(stage.goal)}</p>`;
 body+=highMaps()?mapOverview():reaverIntro();
 if(onMaps07()&&!highMaps())body+=`<div class="callout">${mark('На 76-м уровне в толпе — RB → LT+X → X. На одну серию с кличем нужно 187 маны. Обычно хватает RB → X за 132.') } ${jump('atlas','Как поменять четыре очка')}</div>`;
 if(budget)body+=budgetOverview();
 if(hero.standalone)body+=`<div class="stats"><div>Жизнь + щит<b>${esc(stage.pool)}</b></div><div>${esc(stage.metric)}<b>${esc(stage.hit)}</b></div><div>Дерево + восхождение<b>110 + 8</b></div></div>
 <div class="callout">Готовый план на 90-й уровень. Для перехода с Лича потребуется другое восхождение. ${jump('tree','Открыть дерево')} · <a class="link" href="./compare/#b${code}">Сравнить урон</a></div>
 <details><summary>Расчёты и стоимость</summary><p>${mark(stage.price)}</p><p>${mark(stage.note)}</p><p>Срез рынка от 21 декабря 2026 года. В PoB указан один удар, без суммы повторов за серию.</p></details>`;
 if(peak){
  const [amount,unit,shield,balance]=hero.peak.stats;
  body+=`<div class="stats"><div>${mark(unit)}<b>${amount}</b></div><div>Щит<b>${shield}</b></div><div>Мана/с на ${mark(code==='07'?'X':kit?'LB':'A')}<b>${balance}</b></div></div>
  <div class="callout">Для перехода нужны 123 обычных очка, 8 очков Восхождения и готовые самоцветы. ${kit?'«Истощающее присутствие» работает вблизи. Вручную вложи в «Богохульство» камень «Отчаяние»'+(code==='07'?', «Возвышенное проклятие» и «Увеличенную область II»':'')+'. ':''}Перед сбросом ${jump('transition','сверь дерево')}.</div>
  <details><summary>Как считали в Path of Building</summary>
   <p>Уровень 100, босс 82-го уровня на расстоянии 2 м, исходное сопротивление хаосу 0%. В модели ${code==='07'?'2 859':'2 831'} здоровья и все сопротивления по 75%. Без заданного шока и запаса свирепости.</p>
   <p>${kit?'Слева результат без истощения, справа результат при пяти наложениях примерно через 7,1 с рядом с целью. «Истощающее расщепление» отключает постепенный урон. «Горизонт событий» отнимает 3% жизни и щита при использовании умения хаоса. Конверсия урона мечом сама по себе этот тег не даёт. ':''}${code==='07'?'При 150 духа свободно 8. На X показан удар одной руки без разгона «Измора». Баланс маны рассчитан для непрерывного X без других действий. На A и X нужно 170 маны. Показаны значения PoB. С поправкой на Иш получаем 71 276 → 88 870. ':''}Это расчёт для выбранных предметов. Время на уклонение и движение босса в него не входит.</p>
  </details>`;
 }
 if(hero.budget&&chapter===6)body+='<p><a class="link" data-jump="gear" href="#'+code+'/8/gear">Какие вещи оставить для 90-го уровня</a></p>';
 if(highMaps())body+='<p class="hint">В подборке покупок ниже собраны более ранние примеры для прокачки и другого комплекта на 90-м. Сверяй их с текущими предметами перед заменой.</p>';
 body+=shopping();
 body+=`<div class="pros"><div><b>Сильная сторона</b>${mark(hero.traits[0])}</div><div><b>Слабое место</b>${mark(hero.traits[1])}</div></div>`;
 return section('overview','Обзор',body,`<span class="tag">${stageNames()[chapter]} · ур. ${levelLabel(chapter)}</span>`);
}
function pairSetup(){
 if(code==='10')return `<details><summary>Как закрепить наборы на геймпаде</summary><p>В меню привязки удерживай A на назначенной кнопке. Открой настройки умения и проверь «Используется с набором оружия». План только подсказывает назначения.</p>
 <p>${mark('Только II · A Наступление. Только I · X Потрошение, Y Разрывающий рывок, L2 Проводящий клинок, R2 Шок и трепет. На Xbox L2 и R2 соответствуют LT и RT.')}</p>
 <p>При смене оружия все четыре постоянных эффекта должны оставаться включёнными. Проверь меткость «Наступления» на II.</p></details>`;
 if(highMaps()||(code==='07'&&chapter>=7))return `<div class="callout"><strong>Оружие и кнопки</strong>
 <p>${mark('II · A — Наступление на двух бивнях. Не отмечай I.')}</p>
 <p>${mark('I · X — Потрошение, Y — Прорыв сквозь реальность, L2 — Проводящий клинок, R1 — Шёпот проклятых, R2 — Шок и трепет. Сними II у каждого из пяти умений.')}</p>
 <p>${highMaps()?mark('Оба · Вестник грома, Богохульство и Оздоровление. Для восстановления щита нажми L1.'):esc(stage.spiritOrder)}</p>
 <details><summary>Как проверить привязки на геймпаде</summary>
 <p>Открой «Умения», выдели камень и удерживай A для расширенного описания. Нажми X для перехода в меню привязки. На нужной кнопке удерживай A, чтобы открыть настройки умения. В разделе «Используется с набором оружия» проверь I и II. Выйди и сверь подсказки кнопок на панели.</p>
 <p>Файл .build показывает рекомендации. Реальные назначения кнопок и выбор оружия сохраняются в игре отдельно. На геймпаде Xbox обозначения L1, L2, R1, R2 соответствуют LB, LT, RB, RT.</p></details></div>`;
 if(code!=='07'||chapter<2)return '';
 return `<details><summary>Как закрепить умения за оружием на геймпаде</summary>
 <p>Удерживай View (две рамки). В круговом меню открой привязку кнопок. Выдели назначенное умение, удерживай A и открой «Настройки умения». Отметь нужные комплекты для каждой кнопки.</p>
 <p>${mark('Только II — RB для «Наступления». '+(stage.granted?'Только I — X, Y от меча и LT+RB.':'Только I — A, X, Y, LB и LT+RB.'))} Постоянные эффекты включи на I и II.${code==='07'&&chapter>=5?' С 66-го закрепи LB только за I. Проверь значок усиления после смены оружия.':''}</p>
 ${chapter>=6?'<p>Назначь «Шёпот проклятых» на LT+X только на I. После попадания RB клич или X вернут основную пару.</p>':''}
 <p>План подсказывает кнопки. Назначь их вручную. После RB должны появиться два бивня, после X — основная пара.</p>
 </details>`;
}
function play(){
 const note=(highMaps()||(code==='07'&&chapter>=7))?'':code==='10'?`<div class="callout swap">${img('ItemGreentusk')}<span>${mark('Только II · A. Только I · X, Y, L2 и R2. Постоянные умения на обеих парах. У X сними галочку II.')}</span></div>`:code==='07'&&chapter>=2?`<div class="callout swap">${img('ItemGreentusk')}<span><b>Два бивня на II</b> · ${mark(stage.granted?'Только RB переключает на бивни. X и Y возвращают на I. Выбери наборы вручную один раз.':'С 41-го закрепи RB за II. Остальные атаки оставь на I.')}</span></div>`:'';
 return section('play','Как играть',`<div class="fights"><div><h3>Зачистка</h3><p>${mark(stage.clear)}</p></div><div><h3>Босс</h3><p>${mark(stage.boss)}</p></div></div>${note}${pairSetup()}`, '<span class="tag">Геймпад</span>');
}
function jewelSection(){
 const steps=nodes.flatMap((n,i)=>n[0].includes('Гнездо')?[i+1]:[]);
 let rows=stage.gems;
 if(!rows.length&&steps.length){
   rows=steps.filter(s=>s<=(chapter>=7?nodes.length:stageTarget())).map(()=>['Изумруд','ItemEmerald','Скорость атак, урон атак и бонус критического урона.']);
 }
 if(!steps.length&&!rows.length)return '';
 const sub=rows.length?rows.map(([name,p,hint],i)=>`
  <div class="jewel">${img(p)}<div><small>Шаг ${steps[i]}</small><h3>${esc(name)}</h3><p>${esc(hint)}</p></div></div>`).join(''):'';
 return section('jewels','Самоцветы',sub+(steps.length>rows.length?`<p class="hint">Следующее гнездо на шаге ${steps[rows.length]}. ${rows.length?'':'Подготовь изумруд с уроном и скоростью атак.'}</p>`:'')+
 (peak?'<p class="hint">Для четырёх изумрудов нужны «Голоса» с четырьмя гнёздами. Это один самоцвет в дереве.</p>':''));
}
function equipment(){
 const priority=code==='10'?[0,1,7,4,5,2,3,6,8,9]:code==='09'?[0,1,4,7,2,5,3,6,8,9]:code==='08'?[0,1,3,4,2,7,5,6,8,9]:budget?[1,4,8,6,3,2,9,7,5,0]:kit&&chapter>=4?[1,0,7,2,8,9,5,4,3,6]:chapter>=5?[0,1,4,2,7,8,9,5,3,6]:[0,1,5,2,8,9,7,6,3,4];
 const buttons=stage.gear.map(([name,p,,unique],i)=>`
  <button type="button" class="slot s${i}${unique?' unique':''}" data-slot="${i}" title="${slots[i]} · ${esc(name)}" aria-label="${slots[i]} · ${esc(name)}">
   ${img(p)}<span>${priority.indexOf(i)+1}</span>
  </button>`).join('');
 const rings=kit&&chapter>=4?`<details id="rings"><summary>Зачем мечу «Благослонность» редкие кольца</summary>
  <p>Меч уже переводит весь урон атак в хаос. Два редких кольца помогают удержать здоровье, сопротивления и восстановление маны. ${(chapter>=6||code==='07'&&chapter===5)?'«Отчаяние» может опустить сопротивление врага ниже нуля.':''}</p>
  <p>«Первородный грех» фиксирует сопротивление ближайших врагов на нуле. На ${code==='06'?'06RJ при пяти наложениях истощения он обгоняет редкое кольцо на LB примерно с 23% исходного сопротивления.':'07 при пяти наложениях истощения он обгоняет редкое кольцо по удару X примерно с 27% исходного сопротивления.'} Это порог для комплекта «Максимум». С этим кольцом уместны «Путы времени».</p>
  ${code==='06'?'<p>«Сердце Мина» с 40% дополнительного хаоса даёт 14,6% к урону при нулевом сопротивлении цели. Потеряешь 633 здоровья и 498 щита. С двумя уникальными кольцами на серии LB не хватает 40 маны в секунду.</p>':''}
  <p>${ext(repo+'/tree/main/lab/results/v2.6/rings','Проверка колец в PoB')}</p></details>`:'';
 return section('gear','Экипировка',`
  <div class="inventory">
   <div class="doll">${buttons}</div>
   <div class="item-info"><div id="item" aria-live="polite"></div>
   <div class="prio"><h3>Порядок улучшений</h3>${priority.map((i,n)=>`<button data-slot="${i}" aria-label="${slots[i]} ${n+1}">${img(stage.gear[i][1])}</button>`).join('')}</div>
   </div>
  </div>

  <details><summary>Характеристики всех предметов</summary>${priority.map(i=>`<div class="allgear">${img(stage.gear[i][1])}<div><small>${slots[i]}</small><h3>${esc(stage.gear[i][0])}</h3><p>${esc(stage.gear[i][2])}</p></div></div>`).join('')}</details>
  ${stage.flasks?`<details><summary>Флаконы и обереги</summary>${stage.flasks.map(t=>'<p>'+esc(t)+'</p>').join('')}</details>`:''}
  ${sockets()}${rings}${calculator()}`, '<span class="tag">Выбери предмет</span>');
}
function selectSlot(n){
 slot=n;
 const [name,p,stats,unique]=stage.gear[n];
 const [main,swap]=stats.split(' · Набор II · ');
 const parts=main.split(' · ');
 const extra=swap?'<details><summary>Комплект II</summary><p>'+esc(swap)+'</p></details>':'';
 byId('item').innerHTML=`<small>${slots[n]} · ${unique?'Уникальный предмет':'Редкий предмет'}</small><h3 class="${unique?'orange':''}">${esc(name)}</h3><ul>${parts.map(v=>'<li>'+esc(v)+'</li>').join('')}</ul>${extra}${budget?.trade?ext(tradeUrl(tradeSlots[n]),'Найти на торговле'):''}`;
 document.querySelectorAll('[data-slot]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.slot===n)));
}
function sockets(){
 if(code==='10')return `<details open id="storm-runes"><summary>Руны, идол и помазание</summary>
 ${stage.runes.map(([title,text])=>'<p><b>'+esc(title)+'</b><br>'+esc(text)+'</p>').join('')}</details>`;
 if(highMaps())return `<details><summary>Руны, поджог и рунический барьер</summary>
 <p>Оставь уникальный меч с конверсией и редкий короткий меч с +4 к ближнему бою. На обоих 20% качества. В редком мече стоит руна агонии Фенумы. Дополнительное кольцо конверсии этой паре не требуется.</p>
 <p>На шлеме 160 барьера, на перчатках 80, на сапогах 139. После перековки с помощью везириума проверь итог на предмете и во вкладке защиты. Замена ради одного только барьера может снизить щит и сопротивления.</p></details>`;
 if(code!=='07'||![5,6].includes(chapter))return '';
 return `<details><summary>Руны и качество на старте карт и в акте VI</summary>
 <div class="allgear">${img('ItemCommanderSword')}<div><h3>Комплект I · урон</h3>
 <p>Справа в Honour Stinger замени руну железа на руну агонии Фенумы. Слева в «Благослонность» вставь руну охоты Фаррул. Доведи оба меча точильными камнями до 20% качества.</p></div></div>
 <div class="allgear">${img('ItemGreentusk')}<div><h3>Комплект II · попадание</h3>
 <p>${esc(stage.gear[0][2].split(' · Набор II · ')[1])} ${esc(stage.gear[1][2].split(' · Набор II · ')[1])} Проверь шанс попадания именно на II.</p></div></div>
 <div class="allgear">${img('ItemMagusTiara')}<div><h3>Броня · качество 20%</h3>
 <p>В Oblivion Keep поставь безупречную руну тела, в перчатки — идол кабана. ${chapter===6?'В Tempest Cloak оставь идол кролика и безупречную руну железа. В Apocalypse Stride нужна руна на +18% холода. Для амулета используй катализаторы на защиту до 20%.':'В Chimeric Suit оставь две большие руны железа, в Eagle Dash — руну погони Фаррул.'} Для качества используй детали доспеха.</p></div></div>
 <p>Для нового гнезда проверь лимит предмета и используй сферу астромантии. При замене теряется старая вставка. Не разбирай вещь ради руны.</p>
 </details>`;
}
function skills(){
 const late=code==='07'&&chapter===6?`<details><summary>Когда менять камни на картах</summary>
   <p>66–75 · Для X достаточно первых четырёх поддержек, для RB — первых трёх. На 66-м нужны «Богохульство» и «Отчаяние» 16 при 116 интеллекта. До клича играй по схеме RB → X.</p>
   <p>С 76-го подними X и оба камня проклятия до 17. В «Богохульство» после «Отчаяния» и «Увеличенной области II» вставь «Возвышенное проклятие». В X пятыми поставь «Возвышенные заряды». На 78-м при 137 интеллекта камни проклятия можно поднять до 18.</p>
   <p>С 83-го открой «Т12–Т13» выше для смены раскладки, поддержек и защиты. В отдельном варианте 07-200 на 90-м включи вестника на обеих парах, а R2 оставь на I. Держи 142 духа для постоянных эффектов. В X с 66-го стоит «Эффективность II», в «Наступлении» оставь «Эффективность I». На 90-м сохрани Иш четвёртой и «Возвышенные заряды» пятыми.</p></details>`:hero.budget?.trade&&chapter===6?`<details><summary>Что добавить с 76-го уровня</summary>
   <p>Поставь «Эффективность II» в «Проводящий клинок» и «Ускорение перезарядки II» в «Час нужды», если хватает духа.</p>
   <p>На второй панели добавь «Оздоровление» с ускорением перезарядки II, продлением II и эффективностью II. В «Песчаном очищении» замени «Эффективность I» на «Эффективность II». В свободные гнёзда добавь «Свирепость II» и «Добивание II».</p>
   <p>С 78-го используй «Отчаяние» и «Богохульство» 18-го уровня при 137 интеллекта.</p>
   </details>`:'';
 const sorted=(highMaps()||(code==='07'&&chapter>=7))?[...stage.skills.slice(0,2),stage.granted,...stage.skills.slice(2)]:stage.granted?[...stage.skills.filter(s=>s.key==='RB'||s.key==='X'),stage.granted,...stage.skills.filter(s=>s.key!=='RB'&&s.key!=='X')]:stage.skills;
 const cards=sorted.map((s,i)=>`
  <article class="skill"><h3>${img(s.id)}<span>${esc(s.name)}${code==='10'?'<small> · '+esc(s.tip.split('.')[0].replace('Камень ',''))+'</small>':''}</span>${mark(s.key)}</h3>
   ${s===stage.granted?'<small>От меча «Благослонность» · без отдельного камня</small>':''}
   <ol>${s.supports.map(n=>`<li>${img(index.groups[n])}<span>${esc(n)}${code==='07'&&n==='Сияние Иш'&&chapter===5?'<small> · с 65-го</small>':''}</span></li>`).join('')||'<li class="hint">Без поддержек</li>'}</ol>
   ${s.socketNote?`<p class="hint"><strong>${esc(s.socketNote)}</strong></p>`:''}
   ${s.tip?`<details><summary>Как использовать</summary><p>${mark(s.tip)}</p></details>`:''}
  </article>`).join('');
 if(highMaps())return activeSkills(cards);
 if(code==='10')return section('skills','Умения и поддержки',`
   <div class="line"><small>Поддержки по порядку установки</small><button class="link" data-op="tips">Все подсказки</button></div>
   <p class="callout">${esc(stage.spiritOrder)}</p>
   <p>${mark('Перенеси «Ясность ума I» из «Часа нужды» в «Слияние стихий». Для R2 и «Вестника грома» нужны две копии «Концентрации стихий». Оставь X без неё, чтобы накладывать шок.')}</p>
   <details><summary>Переход с гибрида 07</summary>
   <p>Убери из X «Сияние Иш» и поддержки хаоса. Сними «Оздоровление» и «Шёпот проклятых». В «Богохульство» вручную вложи «Уязвимость к стихиям» вместо «Отчаяния», затем обе поддержки из карточки.</p></details>
   <div class="cards">${cards}</div>`,`<span class="tag">Дух ${esc(stage.spirit)}</span>`);
 if(code==='07'&&chapter>=7)return section('skills','Умения и поддержки',`
   <div class="line"><small>Камни расчётного профиля ${planFile().replace('.build','')}</small><button class="link" data-op="tips">Все подсказки</button></div>
   <p>${esc(stage.spiritOrder)}</p><div class="cards">${cards}</div>
   <details><summary>Как двигаться быстрее</summary><p>Быстрые атаки II ускоряют выпад, а Ускорение перезарядки II сокращает откат Y. Если нужен поджог от рывка, смотри <a class="link" href="#07/7/skills">комплект Т12–Т13</a>.</p></details>
   <details><summary>Чем отличается основной вариант</summary><p>Это расчёт для другого комплекта предметов. Для игры с «Оздоровлением», «Разъярением II» и усиленным поджогом продолжай обычный 07. Назначение оружия сохраняется. Профили PoB отражают старые настройки клича и «Шока и трепета», поэтому проверь их привязку к I в клиенте.</p></details>`, '<span class="tag">Дух · свободно '+(budget||hero.peak).spirit+'</span>');
 const spirit=code==='10'?'Дух '+stage.spirit:code==='07'&&chapter===6?'Дух 147 / 148':peak||budget||hero.standalone?('Свободно '+(budget||hero.peak||hero).spirit+' духа'):stage.spiritOrder?'Дух 145 / 148':'';
 const charge=(code==='07'&&chapter>=2)?`
   <details><summary>Как получить заряды для «Потрошения»</summary>
   <p>${mark('На II левый бивень накладывает «Парирован» при попадании RB. Правый позволяет удару засчитать поглощение этого эффекта. Парировать вручную не нужно. Проверь итоговый уровень «Наступления» в комплекте II. С 16-го успешное попадание даёт три заряда.')}</p>
   <p>${mark('Во время X новые заряды не появляются. Не прерывай серию через RB. Убил врага «Разрывающим рывком» до начала серии и видишь заряды — можно сразу нажать X. При промахе подойди ближе и повтори RB.')}</p>
   <p>Можно испытать «Пронзание» на II с «Яростным парированием», «Быстрыми атаками II» и «Эффективностью I». Оно требует цель, но не имеет отката. На 64-м выпад с камнем 7 стоит 28 маны. В PoB поддержки работают, получение трёх зарядов одним выпадом в игре не подтверждено. На боссе оставь «Наступление».</p>
   <p>«Боевое бешенство» стоит 30 духа и требует заморозки, электризации или пригвождения. Обычный шок от земли его не запускает. «Постоянный заряд» даёт 25% шанса сохранить заряд, но увеличивает расход маны.</p>
   </details>`:'';
 const travel=stage.granted?`
   <details><summary>Как двигаться быстрее и получать заряды рывком</summary>
   <p>${mark('Для одного рывка оставь Y на I. «Ускорение перезарядки II» даёт откат 2,87 с. «Быстрые атаки II» ускоряют сам выпад. Стойка песка не нужна. Применяй Y перед RB или после серии.')}</p>
   <p>${mark('Если хочется больше движения, на свободное сочетание кнопок поставь «Разрывающий рывок» на I. Добавь «Ускорение перезарядки II», «Быстрые атаки II» и «Эффективность I». Это запасная кнопка, в основной серии её нет.')}</p>
   <p>${mark('На 64-м уровне в модели Y стоит 38 маны, запасной рывок с камнем 15 — 75 маны с откатом 2,94 с. Чередуй по готовности. Если именно запасной рывок убил врага, проверь заряды и нажми X. На одиночном боссе используй RB.')}</p>
   <p>«Второе дыхание III» даёт два применения подряд, но затем одно восстанавливается 4,79 с. Для длинного коридора удобнее спринт. Перед боем отпусти его.</p>
   <p>Менять экипировку ради отката не требуется. При следующей покупке кольца можно искать 8–12% общей скорости перезарядки вместо части регенерации маны. В примере на 64-м откат Y снижается до 2,64–2,71 с. Сначала проверь восстановление маны.</p>
   <p>${ext(repo+'/tree/main/lab/results/v3.3','Сравнение откатов и источников зарядов')}</p>
   </details>`:'';
 const bolt=code==='07'&&chapter>=5?`
  <details><summary>Наведение клинка на геймпаде</summary>
   <p>LT+RB нужен по желанию перед первым ударом по боссу. С «Астральной проекцией» укажи врага правым стиком. Проверь, где появился центр круга. Если он под ногами, выдели привязку LT+RB в управлении умениями, удерживай A и проверь, доступно ли переключение цели с себя на противника.</p>
   <p>Если играешь вплотную, проекцию можно заменить на «Эффективность I». На 66-м клинок подешевеет со 129 до 91 маны. Иш остаётся в X и позволяет накладывать шок без клинка. Для зачистки достаточно RB → X.</p>
  </details>
  <details><summary>Что поставить в третьи гнёзда</summary>
   <p><b>Шок и трепет.</b> С «Тяжёлыми снарядами II» урон одного заряженного снаряда в PoB на 66-м уровне вырос с 2 252 до 2 590 по обычной цели без сопротивления. Скорость полёта падает на 30%. Если по быстрым целям неудобно, поставь ещё одну «Власть хаоса» (2 562). Первый экземпляр оставь в X.</p>
   <p><b>Вестник грома.</b> Поставь отдельную «Увеличенную область II». Радиус разряда вырастет с 1 до 1,2 м. Резерв вестника останется 30 духа, на 66-м занято 145 из 148, на 76-м — 147 из 148. Урон самого X от этих двух поддержек не меняется.</p>
  </details>
  <details><summary>Как проверить разряды и когда вернуть «Измор»</summary>
   <p><b>С 66-го для первых карт хватит четырёх поддержек X.</b> Иш позволяет накладывать шок хаосом. После убийства атакой врага под шоком продолжай бить следующую группу. Разряды вызывает вестник. Если шок не успевает появиться, проверь на более живучих целях.</p>
   <p><b>LB — «Шок и трепет».</b> Закрепи только за I. Усиление выпускает цепные снаряды от попаданий в ближнем бою. На 66-м в профиле 16/20 с «Продлением II» PoB даёт 20,7 с за 52 маны. На 76-м LB стоит 45 маны, на 90-м и 100-м — 48 маны. Для проверки нажми LB, затем RB → X и посмотри, сохраняется ли значок при смене пары. Пока усиление действует, Слава не накапливается.</p>
   <p>Если на боссе нет других врагов, замени вестника «Измором» за те же 30 духа. В 07-200 и 07-max по умолчанию включён вестник.</p>
   <p>На гибриде оставь «Живую молнию II» в вестнике. В грозовом плане 4.1 используется «Власть молний». Вклад разрядов в скорость зачистки в игре отдельно не замерялся.</p>
  </details>`:'';
 const extra=stage.skills.some(s=>s.id==='SkillGemSkewer')?'<details><summary>Что означают отметки «Пронзания»</summary><p>С двумя мечами ты отмечаешь два участка по 8% здоровья, при тяжёлом оглушении по 16%. Внутри отметки урон повышен на 20%. Новые отметки можно поставить после следующего тяжёлого оглушения.</p></details>':'';
 return section('skills','Умения и поддержки',`
  ${mapSwitch()}<div class="line"><small>${(peak||budget||hero.standalone)?'Связки из PoB.':'К концу этапа.'} Ставь поддержки сверху вниз по числу гнёзд.</small><button class="link" data-op="tips">Все подсказки</button></div>
  ${code==='07'&&chapter>=6?`<div class="callout">${mark('Несколько редких рядом — RB → LT+X → X. Клич даёт общую связь всем врагам в 6 м. Удар хаосом по одной связанной цели снимает здоровье у остальных. Обычная зачистка — RB → X.')}</div>
   <details><summary>Как добавить клич и четвёртую поддержку RB</summary>
   <p>Поставь «Шёпот проклятых» 17/20 со «Свирепым кличем» на I. Применяй в центре группы, затем сразу X. Связь длится 9,7 с. Другие связанные враги теряют здоровье от части урона хаосом по цели. Базовая доля 25% уменьшается на 10% за каждую связанную цель, максимум наполовину. Пока враги связаны, повторяй обычную серию. У появившихся позже врагов связи ещё нет.</p>
   <p>Оставь 55 маны на клич. С «Горизонтом событий» применение умения хаоса забирает 3% щита. На 76-м это около 123. Если щит просел, отойди через Y.</p>
   <p>Большой сферой златокузнеца открой четвёртое гнездо «Наступления». «Поиск уязвимости» накладывает критическую уязвимость только на врагов, в которых RB попал при полном здоровье. Если камень один, перенеси его из клинка.</p></details>`:''}
  ${stage.spiritOrder?`<details><summary>В каком порядке включать ауры</summary><p>${esc(stage.spiritOrder)}</p></details>`:''}
  <div class="cards">${cards}</div>${late}${charge}${bolt}${travel}${extra}`,`<span class="tag">${spirit}</span>`);
}


function tree(){
 const hasDiff=code==='10'||!!hero.peak||maps||hero.standalone;
 const swapLink=hero.maps&&chapter===7?'<p><a class="link" href="#'+code+'/8/tree'+(maps?'':'&route=maps')+'">'+(maps?'Вернуться к дереву прокачки':'Показать дерево с самоцветами для карт')+'</a></p>':'';
 const planned=chapter>=7?nodes.length:stageTarget();
 return section('tree','Дерево пассивок',`
 ${shieldRoute()}${atlasHint()}
 <div class="pointbar"><label for="points"></label><div><button data-op="minus" aria-label="На одно очко меньше">−</button>
 <input id="points" type="number" inputmode="numeric" min="0" max="${nodes.length}" value="${points}"><span>/ ${nodes.length}</span>
 <button data-op="plus" aria-label="На одно очко больше">+</button></div></div>
 <button class="visual" data-op="expand" aria-label="Открыть маршрут по шагам" id="preview"></button>
 <div class="line"><small><span class="dot">●</span> Вложено　<span class="dot future">●</span> До ${planned} очков　<span class="dot socket">●</span> Гнездо</small><button class="link" data-op="expand">Все шаги ${icon("expand")}</button></div>
 <div id="next" aria-live="polite"></div>
 ${hasDiff?`<details id="transition"><summary>${code==='10'?'Что снять и взять после основного 07':peak||budget||maps?'Что поменять в дереве прокачки':code==='01'?'Переход со старого плана 01':'Как перейти с Грозового лича'}</summary>
 <p>Укажи число обычных очков, которое хочешь сравнить. Отметки в гайде сохраняются отдельно.</p>
 <label class="diff-label">Сравнить до шага <input type="number" inputmode="numeric" id="compareCount" min="1" max="${nodes.length}" value="${peak||budget||maps?nodes.length:points||planned}"></label>
 <div id="delta"></div></details>`:''}${swapLink}`,btn('expand','Открыть всё дерево','expand'));
}
async function differences(){
 const target=byId('delta');
 if(!target||!byId('transition').open)return;
 const count=clamp(byId('compareCount').value,nodes.length,1);
 target.textContent='Сверяю узлы…';
 const source=code==='10'?await getHero('07'):
   peak||budget||maps?hero:code==='01'?{nodes:hero.previous,file:'01.build'}:await getHero('01');
 if(!target.isConnected)return;
 const later=nodes.slice(source.nodes.length,count);
 target.innerHTML=comparePaths(source.nodes,nodes,count,source.file.replace('.build',''),planFile().replace('.build',''))+
 (later.length?`<p><b>Дальше по новому плану</b></p><ol class="delta">${later.map((n,i)=>`<li><span>${source.nodes.length+i+1}</span>${esc(n[0])}</li>`).join('')}</ol>`:'');
}
function paintTree(){
 document.querySelector('label[for=points]').textContent=read(pointsKey())===null?'Пример для этапа':'Вложено очков';
 byId('preview').innerHTML=graph(Math.min(nodes.length,points+1));
 byId('next').innerHTML='<div class="micro">'+(points===nodes.length?'Все очки распределены':'Следующие шаги')+'</div>'+
 nodes.slice(points,points+3).map((_,i)=>`<button class="step" data-step="${points+i+1}">${ascFrom(points+i+1)}</button>`).join('');
 document.querySelector('[data-op=minus]').disabled=points===0;
 document.querySelector('[data-op=plus]').disabled=points===nodes.length;
}
function setPoint(n,editing=false){
 points=clamp(n,nodes.length);save(pointsKey(),points);
 if(!editing||Number(byId('points').value)!==points)byId('points').value=points;
 if(!peak&&!budget&&!maps&&!hero.standalone&&byId('compareCount')){byId('compareCount').value=points||1;differences()}
 paintTree();
 history.replaceState(null,'',route('tree'));
}
function scaleMap(){
 const area=byId('map');
 area.firstElementChild.style.width=(100*zoom)+'%';
 const focus=area.querySelector('.selected').getBoundingClientRect(),box=area.getBoundingClientRect();
 area.scrollLeft+=focus.x+focus.width/2-box.x-box.width/2;
 area.scrollTop+=focus.y+focus.height/2-box.y-box.height/2;
}
function ascendancy(){
 const rows=hero.asc.map((desc,i)=>`
  <details class="trial"><summary><span>${i*2+2}</span>${esc(hero.trials[i*2+1])}</summary>
   <small>${esc(hero.trials[i*2])} → ${esc(hero.trials[i*2+1])}</small><p>${esc(desc)}</p></details>`);
 return section('asc','Восхождение','<p class="hint">За каждое испытание получаешь два очка. С четырьмя очками возьми первые два узла вместе с переходами.</p>'+rows.join('')+'<p class="callout">'+esc(highMaps()?'С шестью очками сохрани «Вечную жизнь». Седьмое очко вложи в «Область действия проклятий», восьмое — в «Разрыв души».':hero.defense)+'</p>',`<span class="tag">${esc(hero.ascName)}</span>`);
}
function rewards(){
 const items=index.rewards.map((rows,i)=>`
  <details class="quests" ${!hero.standalone&&code!=='10'&&chapter===i?'open':''}>
   <summary>${names[i]}<small></small></summary>
   ${rows.map(([place,reward],j)=>{
     const k='quest26.'+i+'.'+j;
     return `<label><input type="checkbox" data-quest="${k}" ${read(k)==='1'?'checked':''}><span>${esc(place)}<b>${esc(reward)}</b></span></label>`;
   }).join('')}
  </details>`);
 return section('rewards','Награды актов','<small>Выбор для героя и постоянные бонусы. Отметки общие для гайдов в этом браузере.</small>'+items.join(''),'<span id="counter" class="tag"></span>');
}
function counts(){
 for(const area of document.querySelectorAll('.quests,#rewards')){
  const counter=area.id?byId('counter'):area.querySelector('small');
  counter.textContent=area.querySelectorAll('input:checked').length+' / '+area.querySelectorAll('input').length;
 }
}
function links(){
 return section('links','Файлы и обновления',`
 <div class="line files"><a class="link" href="./plans/${planFile()}" download>${icon('download')} ${planFile()}</a>
 ${hero.standalone?`<a class="link" download href="./compare/${code}.xml">${icon('download')} Профиль PoB</a>`:''}
 ${peak?`<a class="link" download href="./v2/maximum/${hero.peak.profile}.xml">${icon('download')} Профиль PoB</a>`:''}
 ${budget?`<a class="link" download href="./v2/budget/${budget.profile}.xml">${icon('download')} Профиль PoB</a>`:''}
 ${code==='10'?`<a class="link" download href="./v2/budget/${stage.profile}">${icon('download')} Профиль PoB</a>`:''}
 <button class="link" data-op="install">Установка</button></div>
 ${['06','07','10'].includes(code)?`<p><a class="link" href="./plans/liches.zip" download>${icon('download')} Лич хаоса и оба потрошителя · 9 планов · ZIP</a></p>`:''}
 <p><a class="link" href="./plans/current.zip"  download>${icon('download')} Все 20 планов для игры · ZIP</a></p>
 ${code==='07'&&chapter===5?'<p><a class="link" href="./v2/budget/07-act6.xml" download>Акт VI · PoB на 64-й уровень</a></p>':''}
 ${code==='07'&&(chapter===5||chapter===6)?'<p>Иш в X · <a class="link" href="./v2/budget/07-65.xml" download>PoB 65</a> · <a class="link" href="./v2/budget/07-66.xml" download>PoB 66 · Шок и трепет + Вестник грома</a></p>':''}
 ${code==='07'&&chapter===6?'<p><a class="link" href="./v2/budget/07-76.xml" download>PoB 76 · Шёпот проклятых</a> · '+ext(repo+'/tree/main/lab/results/v3.8','Расчёты и проверка')+'</p>':''}
 ${code==='10'?`<p>${ext(repo+'/tree/main/lab/results/v4.1','Расчёты и профили 4.1')}</p>`:''}
 <details><summary>Что изменилось · ${code==='07'?'25':code==='10'?'26':'22'} декабря 2026</summary>
 ${code==='07'?'<p>07 · Версия 3.9. Карты Т12–Т13, раскладка оружия, восстановление щита, поджог от рывка и ветка защиты на шагах 103–105. Профили PoB на 76, 90 и 100 сохранены для сравнения.</p>':''}
 ${code==='10'?'<p>10 · Версия 4.1. Обновлены пять связок на всех этапах. «Знамение Утреда» усиливает «Час нужды», «Ясность ума I» теперь в «Слиянии стихий». Дерево и раскладка оружия прежние.</p>':''}
 ${kit?'<p>С шестого акта доступны новые поиски торговли для уровней 64–66 с ценами комплектов и проверкой требований.</p>':''}
 ${code==='08'?'<p>В «Перфорации» стоят «Точечные критические удары». Второй изумруд можно перенести с Лича. Профиль и план на 90-й обновлены.</p>':''}
 ${hero.budget?'<p>С 90-го уровня в «Эндгейме» есть комплект с отдельным деревом, файлом для игры и профилем PoB. Перед покупкой сверь цены.</p>':''}
 ${hero.standalone?'<p>Профиль на 90-й уровень включает дерево с тремя гнёздами, порядок восхождения и экипировку.</p>':''}
 <p>${hero.peak?'Для каждого направления оставлен один путь от первого акта до «Максимума». Последний этап открывает итоговое дерево и профиль PoB. ':''}Экипировку можно изучать по слотам. У каждого камня есть иконка, у наград за задания — отметки.</p>
 <p>${ext(repo,'История и расчёты на GitHub')} · ${ext('https://poe2db.tw/ru/Quest','Задания PoE 2')}</p></details>`);
}
function render(){
 sections=[]; header();
 byId('sections').innerHTML=overview()+play()+equipment()+skills()+tree()+jewelSection()+ascendancy()+rewards()+links();
 byId('toc').innerHTML='<h2>Содержание</h2>'+tocRows()+'<button data-op="builds" class="other">'+icon('book')+'Все билды</button>';
 selectSlot(slot);paintTree();counts();calculate();
 byId('numbers').addEventListener('input',calculate);
 byId('points').oninput=e=>{if(e.target.value!=='')setPoint(e.target.value,true)};
 byId('points').onchange=e=>setPoint(e.target.value||points);
 if(byId('transition')){
   byId('transition').ontoggle=differences;
   byId('compareCount').oninput=differences;
 }
}


function jump(id,title){return `<a href="${route(id)}" data-jump="${id}" class="link">${title}</a>`}
function tocRows(){
 return sections.map(([id,n],i)=>`<a href="${route(id)}" data-jump="${id}"${active(id===current)}><span>${i+1}.</span>${n}</a>`).join('');
}
function scrollspy(){
 if(!sections.length)return;
 if(byId("page").hidden)return;
 const onScreen=sections.filter(([id])=>byId(id).getBoundingClientRect().top<=112);
 let pos=onScreen.at(-1)||sections[0];
 if(window.innerHeight+scrollY>=document.documentElement.scrollHeight-3)pos=sections.at(-1);
 current=pos[0];
 byId('part').textContent=pos[1];
 for(const a of document.querySelectorAll('#toc [data-jump]')){
   if(a.dataset.jump===current)a.setAttribute('aria-current','true');
   else a.removeAttribute('aria-current');
 }
}
function target(id){
 const element=byId(id);
 if(!id||!element){scrollTo(0,0); scrollspy();return}
 if(element.tagName==='DETAILS')element.open=true;
 element.scrollIntoView({block:'start'});scrollspy();
}
async function navigate(hash,replace=false){
 if(hash!==location.hash)history[replace?'replaceState':'pushState'](null,'',hash);
 await resolve();
}
async function fetchJSON(url){
 const r=await fetch(url);
 if(!r.ok)throw Error('HTTP '+r.status);
 return r.json();
}
async function getHero(id){
 if(!cache.has(id)){
  const file='./v2/guide-'+id+'.json?'+index.builds[id][2];
  cache.set(id,fetchJSON(file).catch(e=>{cache.delete(id);throw e}));
 }
 return cache.get(id);
}
function parseLink(){
 const [path,...opts]=location.hash.slice(1).split('&');
 const params=new URLSearchParams(opts.join('&'));
 let [id,num,anchor]=path.split('/');
 if(path.startsWith('build=')){
   const old=new URLSearchParams(location.hash.slice(1));
   const slug=old.get('build')||'';
   id=({'MM-01B':'02','MM-02A':'05','MM-03B':'03','MM-06B':'04','MM-07B':'01','MM-08B':'06','MM-08R':'06'})[slug]||slug;
   num=({start:1,A1:1,A2:2,A3:3,A4:4,A5:5,A6:6,M75:7})[(old.get('profile')||'').replace('campaign-','')]||8;
   anchor=old.get('tab');
 }
 const normalize=k=>String(k||'').slice(0,2);
 id=normalize(id);
 if(!heroes.includes(id))id=normalize(read('build'));
 if(!heroes.includes(id))id='01';
 const saved=Number(read(id==='10'?'stormChapter':'chapter'))||1;
 num=Number(num)||(!read('sixActs')&&saved>=6?saved+1:saved);
 if(params.get('route')==='maps'&&num>=7){
   num=['01','06','07'].includes(id)?9:8;
 }
 if(anchor==='maximum'){num=9;anchor='overview'}
 anchor=({migration:'transition',compare:'transition',upgrade:'gear'})[anchor]||anchor;
 return {id,num,anchor,params};
}
async function resolve(){
 const token=++requestId;
 try{
  const {id,num,anchor,params}=parseLink();
  const next=await getHero(id);
  if(token!==requestId)return;
  const n=clamp(num,next.stages.length,1)-1;
  const alt=n===endgame&&!!next.maps&&params.get('route')==='maps';
  const reset=code!==id||n!==chapter||alt!==maps||params.has('points');
  if(reset){
   code=id;hero=next;chapter=n;stage=hero.stages[n];maps=alt;peak=n===8;budget=n===7&&hero.budget;
   if(onMaps07()&&read('07.mapLevel39')!=='76')stage=stage.t12;
   dagger=['02','05'].includes(id);kit=['06','07'].includes(id);
   slot=kit&&chapter>=4?1:0;
   ({nodes,edges}=code==='10'?stage:peak?hero.peak:maps?hero.maps:budget||hero);
   if(params.has('points'))save(pointsKey(),clamp(params.get('points'),nodes.length));
   points=clamp(read(pointsKey())??(code==='10'?nodes.length:onMaps07()?(highMaps()?106:99):budget?0:starts[chapter]),nodes.length);
   save('build',code);if(!hero.standalone)save(code==='10'?'stormChapter':'chapter',chapter+1);save('sixActs',1);
   document.body.dataset.build=code;
   byId('page').hidden=false;byId('loading').hidden=true;
   render();
  }
  const dest=[...sections.map(x=>x[0]),'rings','transition','calculator','shopping','atlas','storm-runes'].includes(anchor)&&byId(anchor)?anchor:'';
  history.replaceState(null,'',route(dest));
  target(dest);
 }catch(e){fail(e)}
}
function fail(e){
 console.error(e);
 byId('page').hidden=true;byId('loading').hidden=false;
 byId('loading').innerHTML='Не удалось загрузить гайд. <button data-op="reload">Попробовать снова</button>';
}
async function share(){
 const url=new URL(location.href);
 url.hash=route(current)+'&points='+points;
 try{await navigator.clipboard.writeText(url.href);toast('Ссылка скопирована')}
 catch{showDialog(pane,'Ссылка на гайд','<input id="shareurl" readonly value="'+esc(url.href)+'">');byId('shareurl').select()}
}
function changeStage(i){
 const dest=byId('chapters').getBoundingClientRect().top<=5?current:'';
 navigate(route(dest,i));
}
const actions={
 maplevel:b=>{
  if(!onMaps07())return;
  const sectionId=b.closest('section').id;
  save('07.mapLevel39',b.dataset.level);
  const base=hero.stages[6];
  stage=b.dataset.level==='83'?base.t12:base;
  if(read(pointsKey())===null)points=highMaps()?106:99;
  render();
  byId(sectionId).scrollIntoView({block:'start'});
 },
 skip:()=>byId('content').focus(),
 reload:()=>location.reload(),
 share, install,
 close:()=>pane.close(),
 top:()=>navigate(route()),
 builds:()=>showDialog(pane,'Выбери билд','<div class="picker-tools"><a class="compare-link" href="./compare/">Сравнить шесть сборок ↗</a><a class="compare-link" href="./plans/current.zip" download>Все планы · ZIP</a></div><div class="choices">'+Object.entries(index.builds).sort(([a],[b])=>index.order.indexOf(a)-index.order.indexOf(b)).map(([id,[name,style]])=>`
 <button data-hero="${id}"${active(code===id)}>${img(pic(id))}<span><b>${id} · ${esc(name)}</b><small>${esc(style)}</small></span></button>`).join('')+'</div>'),
 stages:()=>showDialog(pane,'Этап развития','<div class="mobile-stages">'+stageNames().map((name,i)=>`<button data-stage="${i}"${active(chapter===i)}>${name}<small>ур. ${levelLabel(i)}</small></button>`).join('')+'</div>'),
 contents:()=>showDialog(pane,'Содержание','<nav class="mini-toc">'+tocRows()+'</nav>'),
 tips:b=>{
   const all=[...document.querySelectorAll('.skill details')],open=all.some(d=>!d.open);
   all.forEach(d=>d.open=open);b.textContent=open?'Скрыть все':'Все подсказки';
 },
 expand:openTree,
 set:()=>{setPoint(selected);pane.close();toast('Отмечено шагов · '+points)},
 plus:()=>setPoint(points+1),minus:()=>setPoint(points-1),
 in:()=>{zoom=Math.min(4,zoom+.5);scaleMap()},
 out:()=>{zoom=Math.max(1,zoom-.5);scaleMap()},
 reset:()=>{zoom=1;scaleMap()}
};
document.addEventListener('click',e=>{
 const b=e.target.closest('button,[data-node],[data-jump],[data-op]');
 if(!b||e.ctrlKey||e.metaKey||e.shiftKey)return;
 const d=b.dataset;
 if(d.node&&b.closest('#map'))return showNode(+d.node,true);
 if(d.node&&b.closest('#preview')){openTree();return showNode(+d.node,true)}
 if(d.idx)return showNode(+d.idx,false);
 if(d.step){openTree();return showNode(+d.step,true)}
 if(d.slot!==undefined)return selectSlot(+d.slot);
 if(d.jump||d.hero||d.stage!==undefined){
   e.preventDefault();
   if(pane.open)pane.close();
   if(d.jump)return navigate(b.hash);
   if(d.hero){
     const n=d.hero==='10'?(code==='10'?chapter:chapter>=7?1:0):
       code==='10'&&d.hero==='07'?6:hero.standalone||code==='10'?(Number(read('chapter'))||1)-1:chapter;
     return navigate(route('',n,d.hero));
   }
   return changeStage(+d.stage);
 }
 if(d.op){e.preventDefault();actions[d.op]?.(b)}
});
document.addEventListener('change',e=>{
 if(e.target.dataset.quest){save(e.target.dataset.quest,e.target.checked?'1':'0'); counts()}
});
pane.addEventListener('click',e=>{
 if(e.target!==pane)return;
 const r=pane.getBoundingClientRect();
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)pane.close();
});
history.scrollRestoration='manual';
fetchJSON(document.querySelector('link[as=fetch]').href).then(data=>{
 index=data;
 window.addEventListener('hashchange',resolve);
 window.addEventListener('scroll',scrollspy,{passive:true});
 window.addEventListener('resize',scrollspy);
 resolve();
}).catch(fail);
