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
const pics=['ChargedSlash','BladeOfNight','TemporalRift','HeraldOfThunder','ShadowAssault','EssenceRupture','Eviscerate'];
const names=['Акт I','Акт II','Акт III','Акт IV','Акт V','Акт VI','Карты','Эндгейм'];
const levels=['1–15','16–31','32–45','46–53','54–60','61–64','65–75','76–100'];
const starts=[0,18,38,56,68,79,88,98];
const targets=[18,38,56,68,79,88,98,110];
const endgame=names.length-1;
function rewards(){
 if(chapter===4)return '<details class="rewards"><summary>Ориат · 4 очка, 40 духа и 5% здоровья</summary>'+
  '<p><b>Водохранилища.</b> Освободи водяное колесо и используй флакон из Укрытия, чтобы получить 5% увеличения максимума здоровья.</p>'+
  '<p><b>Великая арена.</b> После Тракса забери Веронику и заверши задание в Укрытии. Используй книгу на 2 очка.</p>'+
  '<p><b>Заражённая крипта.</b> Уничтожь Сердце Скверны, победи босса и используй череп. Награда даёт 40 духа.</p>'+
  '<p><b>Притон удовольствий.</b> Победи Армандо и используй книгу ещё на 2 очка.</p></details>';
 if(chapter===5)return '<details class="rewards"><summary>Сны и Зверь · последние 4 очка кампании</summary>'+
  '<p>Из Осквернённых просторов пройди сны Асалы, Дориани и Тавакаи. Затем открой Сон Орианы. За победу над Орианой полагается книга на 2 очка.</p>'+
  '<p>Пройди Территорию Зверя и победи Зверя в Средоточии кошмара. В Убежище в зиккурате поговори с Дориани и забери последние 2 очка перед картами.</p></details>';
 return '';
}
const slots=['Правая рука','Левая рука','Нагрудник','Шлем','Перчатки','Сапоги','Пояс','Амулет','Кольцо','Кольцо'];
const heroes=['01','02','03','04','05','06','07'];
const read=k=>{try{return localStorage.getItem('riannoni.poe2.'+k)}catch{return null}};
const save=(k,v)=>{try{localStorage.setItem('riannoni.poe2.'+k,v)}catch{}};
const clamp=(n,max,min=0)=>Math.min(max,Math.max(min,Math.trunc(Number(n))||0));
let data,hero,chapter,code,late,maps,pair=false,rare=false,nodes,edges,points,stage,dagger,chaos,art,tipTimer,selected;
const pane=byId('popup');
const mainKey=()=>code.slice(0,2);
const pointsKey=()=>rare?'01.points':mainKey()+(maps?(chaosMenu()?'.maps23':'.maps'):pair?'.pair':late?'.late':'')+'.points';
const active=flag=>flag?' aria-current="true"':'';
const btn=(act,desc,symbol)=>'<button data-op="'+act+'" class="square" title="'+desc+'" aria-label="'+desc+'">'+icon(symbol)+'</button>';
const heading=(symbol,title,extra='')=>'<div class="section-title"><h2>'+icon(symbol)+title+'</h2>'+extra+'</div>';
function mark(text){
 return esc(text).replace(/(?<![A-Za-zА-Яа-яЁё])(?:LT\+RB|RB|LB|A|X|Y|B)(?![A-Za-zА-Яа-яЁё])/g,key=>'<kbd class="k'+key+'">'+key+'</kbd>');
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
function pickList(){
 return heroes.map((id,i)=>`<button data-hero="${id}"${active(id===mainKey())}><img width="42" height="42" src="${sprite('SkillGem'+pics[i])}" alt=""><span><b>${data[id].name}</b><small>${data[id].origin} · ${[1,4].includes(i)?'Кинжалы':'Мечи'}</small></span></button>`).join('');
}
function route(anchor=''){
 let h=code+'/'+(chapter+1);
 if(anchor) h+='/'+anchor;
 if(anchor==='maximum')h+=maxTierQuery();
 if(read(pointsKey())!==null||anchor==='tree')h+='&points='+points;
 if(maps)h+='&route=maps';
 else if(rare)h+='&route=rare';
 else if(pair)h+='&route=pair';
 else if(late)h+='&route=late';
 return '#'+h;
}
function setHash(target,replace=false){
 try{history[replace?'replaceState':'pushState'](null,'',target)}catch{}
}
function initial(){
 const [path,...opts]=location.hash.slice(1).split('&');
 const params=new URLSearchParams(opts.join('&'));
 let [id,num,anchor]=path.split('/');
 if(path.startsWith('build=')){
   const old=new URLSearchParams(location.hash.slice(1));
   id=heroes.find(k=>data[k].file===old.get('build')+'.build')||'01';
   num=({start:1,A1:1,A2:2,A3:3,A4:4,A5:5,A6:6,M75:7})[(old.get('profile')||'').replace('campaign-','')]||8;
   anchor=({gear:'gear',tree:'tree',skills:'skills'})[old.get('tab')];
 }
 if(id==='01J')id='01';
 if(!Object.hasOwn(data,id))id=read('build');
 code=Object.hasOwn(data,id)?id:'01';
 // Preserve links to the old seventh-stage map trees and saved pre-six-act tabs.
 if(num==='7'&&params.get('route')==='maps')num='8';
 const saved=Number(read('chapter'))||1;
 const resolved=!read('sixActs')&&saved>=6?saved+1:saved;
 chapter=clamp(num||resolved,names.length,1)-1;
 maps=chapter===endgame&&!!data[code].respec&&params.get('route')==='maps';
 if(!maps)setMode(chaosMenu()&&params.get('route')!=='maps'?(params.get('route')||(!path?read('timing'):'base')):'base');
 else {rare=false;pair=false;late=false}
 load(params.get('points'));
 if(!['gear','tree','skills','play','asc','calculator','jewels','transition','migration','compare','upgrade','maximum'].includes(anchor)||!byId(anchor))anchor='';
 if(anchor==='maximum')applyMaxTier(params.get('tier')==='damage'?2:params.get('tier')==='90'?0:1);
 setHash(route(anchor),true);
 if(['calculator','jewels','transition','migration','compare','upgrade','maximum'].includes(anchor))byId(anchor).open=true;
 if(anchor)requestAnimationFrame(()=>byId(anchor).scrollIntoView());
}
function adaptPath(){
 const h=rare?data['01']:data[mainKey()];
 if(pair){nodes=h.pair.nodes;edges=h.pair.edges;return}
 if(maps){nodes=h.maps.nodes;edges=h.maps.edges;return}
 nodes=h.nodes;edges=h.edges;
 if(late){
   const remap=new Map(h.late.map(([old],i)=>[old,i+1]));
   nodes=h.late.map(([old,prev])=>{const [name,,x,y,major,id]=h.nodes[old-1];return [name,prev,x,y,major,id]});
   edges=h.edges.map(([a,b])=>[remap.get(a),remap.get(b)]);
 }
}
function load(manual=null){
 hero=data[rare?'01':code];stage=hero.stages[chapter];chaos=chaosMenu()&&!rare;
 if(late&&[4,5].includes(chapter)){
   const current=data['01'].stages[chapter];
   stage={...current,goal:'Пока два редких меча, используй молнию. Оставь выбранный поздний путь. На 66-м с «Благослонностью» смени связки и включи ауру.'};
 }
 dagger=['02','05'].includes(code);
 const campaign=!maps&&hero.campaign;
 art={'Лич':'lich','Хрономант':'chrono','Ткач бурь':'storm'}[hero.ascName];
 adaptPath();
 if(manual!==null)save(pointsKey(),clamp(manual,nodes.length));
 points=clamp(read(pointsKey())??(maps?110:starts[chapter]),nodes.length);
 save('build',code);save('chapter',chapter+1);save('sixActs',1);
 if(chaosMenu()){if(!maps)save('timing',rare?'rare':pair?'pair':late?'late':'main');save('chaos',code)}
 byId('page').hidden=false;byId('loading').hidden=true;
 document.title=currentTitle()+' · '+names[chapter]+' · PoE 2';
 document.body.dataset.build=mainKey();
 byId('builds').innerHTML=pickList();
 byId('mobile').innerHTML='<span>'+currentTitle()+'</span>'+icon('down');
 byId('hero').innerHTML=`<img class="hero-art ${art}" fetchpriority="high" src="${sprite(art)}" alt="">
  <div class="hero-text"><div class="kicker">${campaign?campaign+'<i></i>':''}${hero.origin} ${icon('next')} ${hero.ascName}<i></i>${dagger?'Два кинжала':'Два меча'}</div>
  <h1>${currentTitle()}</h1>
  <p>${esc(rare?'До смены оружия играй молниями по 01J. Выбранная ветка хаоса сохранена.':hero.intro)}</p>
  <div class="actions"><a class="download" href="./plans/${planFile()}" download>${icon('download')}${maps?'Скачать план':chaosMenu()?'Скачать '+routeCode():campaign?'Скачать '+campaign:'Скачать билд'}</a>${btn('help','Как установить билд','help')}${btn('share','Скопировать ссылку на этап','share')}</div></div>`;
 byId('chapters').innerHTML=names.map((n,i)=>'<button data-stage="'+i+'"'+active(chapter===i)+'>'+n+'</button>').join('');
 byId('focus').innerHTML=(chaosMenu()?strategy():hybrid()?chargePanel():'')+
  `<div class="aim"><strong>${[4,5].includes(chapter)?'Зоны':'Ур.'} ${levels[chapter]}</strong><span>${mark(stage.goal)}</span></div>`+rewards()+lichCompare()+maxPanel();
 byId('play').innerHTML=heading('sword','Как играть')+`<div class="fight"><div><h3>Зачистка</h3><p>${mark(stage.clear)}</p></div><div><h3>Босс</h3><p>${mark(stage.boss)}</p></div></div>`;
 skillList();buildTree();ascendancy();equipment();
 if(byId('maximum'))byId('jewels').insertAdjacentHTML('beforeend',maxLink());
}
function navigate(id,phase){
 if(byId('picker').open)byId('picker').close();
 const change=code!==id;
 const sameFamily=(chaosMenu()||hybrid())&&id.slice(0,2)===mainKey();
 const previousMaps=maps;
 code=id;chapter=clamp(phase,endgame);
 maps=maps&&chapter===endgame&&!!data[code].respec&&(!change||sameFamily);
 if(!maps&&((change&&!sameFamily)||previousMaps))restoreMode();
 const sticky=byId('chapters').getBoundingClientRect().top<=Math.max(1,byId('rail').getBoundingClientRect().height*(innerWidth<=900?1:0))+1;
 load();setHash(route());
 if(change&&!sameFamily)scrollTo(0,0);
 else if(sticky)byId('focus').scrollIntoView();
}
function skillList(){
 const rows=stage.skills.map(s=>`<div class="row gem">
  <img loading="lazy" src="${sprite(s.id)}" alt="" width="42" height="42">
  <div><h3>${esc(s.name)} ${s.key?'<kbd class="k'+s.key+'">'+s.key+'</kbd>':''}</h3>
  ${s.supports.length?'<p>'+s.supports.map(esc).join(' <i>›</i> ')+'</p>':''}
  ${s.tip?'<small>'+mark(s.tip)+'</small>':''}</div></div>`).join('');
 let note='';
 if(code==='04'&&chapter===endgame)note='<details><summary>Тройной залп на боссе</summary><p>При 200 духа и стабильном шоке выключи «Богохульство» и «Вестник грома». В «Сотворение чар при стихийном состоянии» 14-го уровня вложи «Проводник молнии» 13, «Морозную бомбу» 18, «Эффективность II», «Уязвимость к стихиям» 20 и «Возвышенное проклятие». При нехватке маны верни ауру.</p></details>';
 if(stage.skills.some(g=>g.id==='SkillGemSkewer'))note='<details><summary>Как «Пронзание» меняет полоску здоровья?</summary><p>«Пронзание» с двумя мечами отмечает два участка по 8% здоровья, при тяжёлом оглушении — по 16%. Пока здоровье в отмеченном участке, твой урон повышен на 20%. Новые участки можно создать после следующего тяжёлого оглушения.</p></details>';
 const when=hybrid()&&chapter===2?'С 41-го. До этого используй X → A по схеме акта II и с 32-го добавь третий камень.':late&&chapter===6?'С 66-го. На 65-м сохрани связки акта VI и два редких меча.':chaos&&chapter===1?'До 31-го на LB ставь «Власть молний» и «Эффективность I».':chapter===endgame?'Ориентир на 90-й уровень.':'К концу этапа.';
 byId('skills').innerHTML=heading('gem','Умения и поддержки')+'<p class="hint">'+when+' Ставь поддержки слева направо по числу гнёзд.</p>'+rows+(hybrid()?chargeNotes():chaos?chaosNotes():'')+note;
}
function ascendancy(){
 const html=hero.asc.map((desc,i)=>`<details class="trial" ${[1,2,6,7][i]===chapter?'open':''}><summary><span>${i+1}</span>${esc(hero.trials[i*2+1])}</summary><small>${esc(hero.trials[i*2])} → ${esc(hero.trials[i*2+1])}</small><p>${esc(desc)}</p></details>`).join('');
 byId('asc').innerHTML=heading('asc','Восхождение')+'<p class="hint">По два очка после каждого испытания.</p>'+html;
}
function ascFrom(index){
 const [name,from]=nodes[index-1];
 const previous=from?'От '+from+' · '+nodes[from-1][0]:'От старта класса';
 return `<span class="rank">${index}</span><span><b>${esc(name)}</b><small>${esc(previous)}</small></span>`;
}
function graph(at,expanded=false){
 const end=nodes.length;
 const max=expanded?end:Math.min(end,Math.max(28,targets[chapter]+5,at+6));
 const visible=nodes.slice(0,max);
 const xs=visible.map(a=>a[2]),ys=visible.map(a=>a[3]);
 const w=expanded?820:400,h=expanded?540:194;
 const left=Math.min(...xs),top=Math.min(...ys),width=Math.max(...xs)-left,height=Math.max(...ys)-top;
 const z=Math.min((w-45)/width,(h-40)/height);
 const xy=visible.map(([,,x,y])=>[((x-left-width/2)*z+w/2).toFixed(2),((y-top-height/2)*z+h/2).toFixed(2)]);
 const parts=['<svg class="graph" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" aria-hidden="true">'];
 const scale=expanded?1.55:1;
 const goal=chapter===endgame?end:targets[chapter];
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
  const major=visible[i][4],r=(major?4.7:2.9)*scale;
  parts.push(`<g class="${color(i+1)}" data-node="${i+1}"><title>${i+1}. ${esc(visible[i][0])}</title><circle cx="${x}" cy="${y}" r="${r}"/>${major?'<circle cx="'+x+'" cy="'+y+'" r="'+(r/2)+'" class="core"/>':''}</g>`);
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
function transition(){
 if(hybrid())return hybridTransfer();
 if(!chaosMenu()&&code!=='01')return '';
 if(maps)return '';
 const name=chaos?'Переход с 01J на этот путь':'Переход на Лича хаоса';
 return '<details id="transition"><summary>'+name+'</summary>'+
  '<p>Сначала найди «Благослонность» (Benevolence). Меч требует уровень 54, 44 силы и 62 ловкости. До него оставь молнию. С мечом поставь «Власть хаоса» в A и LB, потом в X. Клинок на RB оставь ради заряженной земли.</p>'+
  '<p>У 06 и 06R одинаковые обычные узлы. У 06 сохрани «Очерневшее сердце». У 06R в четвёртом испытании выбери «Разрыв души» для взрывов проклятых врагов. На одиночной цели без прислужников взрывы не сработают.</p>'+
  '<div id="delta"></div>'+
  (chaos?'':'<a class="all" href="#'+(chaosMenu()?code:'06R')+'/'+(chapter+1)+'/tree&route=pair">Посмотреть два гнезда '+icon('next')+'</a>')+'</details>';
}
function migration(){
 if(!hero.previous||maps||rare)return '';
 return '<details id="migration"><summary>Переход со старого 01 на 01J</summary>'+
  '<p>Счётчик хранит число вложенных очков. Сверь уже взятые узлы с 01J. Укажи выше число обычных очков, без восхождения.</p>'+
  '<p>Если ты ещё на старом 01, дождись ветки молнии. При 51 очке совпадают 37 пассивок. С изумрудом перенеси 14 очков, без него пока оставь узел 10 старого плана и перенеси 13.</p>'+
  '<a class="all" href="./01j/">Порядок замены на 51 очке '+icon('next')+'</a>'+
  '<div id="priorDelta"></div></details>';
}
function jewelRoutes(){
 if(hybrid())return hybridBar();
 if(chaos)return chaosBar();
 if(rare)return '<p class="hint">Маршрут 01J. Счётчик общий с Грозовым личом. До меча сохрани обе ветки молнии.</p>';
 if(!hero.respec||chapter!==endgame)return '';
 return '<div class="branch pathselect"><b>План дерева</b><div><button data-path="base"'+active(!maps)+'>'+(hero.campaign?'Основной · 01J':'Основной')+'</button><button data-path="maps"'+active(maps)+'>'+ (chaos||code==='01'?'3 гнезда':'2 гнезда')+'</button></div></div>'+
  (maps?'<p class="hint">Перестройка на 110 очках. У этого плана отдельная отметка прогресса. Скачать его можно и вверху страницы.</p>':'');
}
function stormJewels([first,second]){
 if(chapter===7&&!maps)return 'Для босса на 90-м «Мания величия» с «Острым клинком» и «Громоотводом» вместо первого изумруда повышает урон обычной A с 25 132 до 29 088 в секунду. Урон вращения падает с 14 975 до 14 770. Для зачистки сохрани два изумруда.';
 const before='На шагах '+first+' и '+second+' откроются гнёзда для самоцветов. Считай обычные очки отдельно от восхождения.';
 const act3='Первое гнездо на шаге '+first+' доступно от узла 47 рядом с «Чистой мощью». Начни с изумруда на урон от атак и скорость атаки. Затем возьми «Предел разрушения» и укрепи щит на шагах 52–55.';
 const act4='Второе гнездо на шаге '+second+' идёт после «Глубокого транса». Если второго камня нет, после шага 59 пройди 69–73 к «Молниеносному», затем вернись к 60–68.';
 if(chapter<2)return before+' При переходе со старого 01 можно подождать до третьего акта. На 15-м и 31-м уровнях обычная A в модели старого плана сильнее.';
 if(chapter===2)return act3+' Второй изумруд понадобится к шагу '+second+'.';
 if(chapter===3)return act4;
 return 'Проверь гнёзда на шагах '+first+' и '+second+'. Поставь два изумруда или замени один сапфиром на щит и урон от стихий. К 75-му уровню для комплекта из примера нужно 94 ловкости.';
}
function jewels(){
 if(hybrid())return hybridJewels();
 if(chaos)return chaosJewels();
 if(rare)return '<details id="jewels"><summary>Самоцветы · шаги 49, 68</summary><p>Два обычных изумруда на 8–12% урона от атак и 2–4% скорости атак. Для боссов ищи бонус против редких и уникальных целей. Если щит слаб, во второе гнездо поставь сапфир на щит и урон от стихий.</p></details>';
 const id=mainKey();
 const sword=id==='01',mage=['03','04'].includes(id);
 const path=nodes.map((v,i)=>v[0]==='Гнездо для самоцвета'?i+1:null).filter(Boolean);
 const where=path.length?(path.length===1?'шаг ':'шаги ')+path.join(', '):id==='02'?'от шага 81':'от шага 93';
 const entry=maps?'Номера над этим текстом относятся к перестроенному дереву. Сначала собери самоцветы и проверь запас маны.':
   sword?stormJewels(path):
   mage?'С готовым изумрудом гнездо можно взять сразу после шага 62 и пропустить на 97-м.':
   id==='02'?'При перестройке на картах вместо шага 11 открой гнездо рядом с 81-м. Второе возьми у шага 88 вместо шага 10. Начни с двух изумрудов.':
   'При готовом изумруде на картах замени шаг 11 гнездом у шага 93. Дальше выгоднее расширить его «Голосами».';
 const early=sword&&!maps&&chapter<4;
 const buy=early?'Если найдёшь «Манию величия» с «Острым клинком» и «Мастером на все руки», проверь её на боссе. Тот же узел на амулете второй раз не сработает.':sword?'На амулет подойдёт «Мастер на все руки». Для обычной A сравни «Призму убеждений» +3 к «Заряженному разрезу» и «Манию величия» с «Острым клинком» и «Порывом клинков».':
   mage?'В первое гнездо подойдут «Голоса» с двумя или тремя изумрудами. Во второе нужен сапфир с 15% максимума щита, уроном от стихий и бонусом критического урона.':
   id==='02'?'В два разных гнезда можно поставить «Голоса» с изумрудами и «Призму убеждений» с +3 к «Нападению из тени».':
   'Начни с «Голосов» на два или три изумруда. При стабильной мане переходи на четыре. С «Призмой» в долгой серии мана убывает.';
 const verdict=early?'Сравнение на 42-м уровне при 51 обычном очке и четырёх очках восхождения. Обычная A по боссу даёт 766 урона/с в старом 01, 1 010 в 01J с пустым гнездом и 1 093 с редким изумрудом. С «Голосами» на три и тремя такими изумрудами получается 1 271.':sword?'Для четырёх изумрудов начни с «Голосов» на три и ещё одного изумруда в дереве. С «Мастером на все руки» перестройка на три гнезда и «Голоса» на два дают ещё 5% урона обычной A, но запас восстановления маны снижается с 311 до 246 в секунду.':
   '';
 const sockets=hero.respec?(mage?2:3):0;
 const source=data[id];
 const diff=sockets?comparePaths(maps?source.nodes:nodes,source.maps.nodes,110,late?'поздний':sword?'01J':'основной',sockets+' гнезда'):'';
 return '<details id="jewels"'+(maps?' open':'')+'><summary>Самоцветы · '+where+'</summary>'+
   '<p>'+entry+'</p><p>На изумруде ищи 8–12% урона от атак и 2–4% скорости атаки. Для боссов добавь 12–18% урона от ударов по редким и уникальным врагам, затем 12–18% бонуса критического урона. Без камня пропусти гнездо.</p>'+
   (sword||chaos?'<p><b>Как получить четыре самоцвета</b></p><p>Одни «Голоса» занимают одно гнездо. Для четырёх изумрудов в одном гнезде нужны «Голоса» на четыре. С двумя гнёздами дерева хватит версии на три, с тремя — на два. Остальные гнёзда дерева заполни напрямую. Внутренние гнёзда появятся слева от портрета в центре дерева.</p>':'')+
   (early?'<p><b>Что даёт первое гнездо</b></p><p>'+verdict+'</p><small>Модель PoB с одинаковой экипировкой. Поддерживай ману выше 35% после второго испытания.</small><a class="all" href="./01j/#comparison">Сравнение самоцветов и профили PoB '+icon('next')+'</a>':verdict?'<p><b>Стоит ли сбрасывать очки?</b></p><p>'+verdict+'</p><small>Модель PoB на 110 очках с RB по готовности, без входящих ударов. Цены и наличие сочетаний на рынке не проверялись.</small>':'')+
   '<p>'+buy+' Уникальные самоцветы внутрь «Голосов» не ставятся.</p>'+
   (verdict&&!early?'<a class="all" href="https://github.com/Riannoni/poe2/tree/main/lab/results/v2.1" target="_blank" rel="noopener">Сравнение в PoB '+icon('external')+'</a>':'')+
   (sockets?'<details><summary>Что поменять на 110 очках</summary>'+diff+'<p>На боссе проверь меткость и расход маны без убийств.'+(sword||chaos?' Держи больше 35% маны.':'')+'</p></details>'+
   (!maps?'<a class="all" href="#'+code+'/8/tree&route=maps">Посмотреть дерево на '+sockets+' гнезда '+icon('next')+'</a>':'')+
   '<a class="download" href="./plans/'+hero.respec+'" download>'+icon('download')+'План на '+sockets+' гнезда</a>':'')+
   '</details>';
}

function buildTree(){
 byId('tree').innerHTML=heading('tree','Пассивные умения',btn('expand','Открыть всё дерево','expand'))+
 `${jewelRoutes()}<div class="pointbar"><label for="points">Вложено очков</label><div><button data-op="minus" aria-label="На одно очко меньше">−</button><input id="points" type="number" inputmode="numeric" min="0" max="${nodes.length}" value="${points}"><span>/ ${nodes.length}</span><button data-op="plus" aria-label="На одно очко больше">+</button></div></div>
 <button class="visual" data-op="expand" aria-label="Посмотреть маршрут по шагам" id="preview"></button>
 <div id="next" aria-live="polite"></div><button class="all" data-op="expand">Все шаги ${icon('next')}</button>
 ${jewels()}${migration()}${transition()}
 ${chaos&&!maps&&!pair?'<details><summary>Переход с 66-го уровня</summary><label class="late"><input id="timing" type="checkbox" '+(late?'checked':'')+'> Перейти после 65-го</label><p>Для нового героя, который получит меч к картам. Другой порядок с 28-го очка. До 66-го используй молнию. Для перехода с 01J открой сравнение выше.</p></details>':''}`;
 paintTree();
 byId('points').oninput=e=>{if(e.target.value!=='')setPoint(e.target.value,true)};
 byId('points').onchange=e=>setPoint(e.target.value||points);
 if(byId('timing'))byId('timing').onchange=e=>{late=e.target.checked;load();setHash(route('tree'),true);byId('tree').scrollIntoView()};
}
function paintTree(){
 const done=points===nodes.length;
 if(byId('priorDelta'))byId('priorDelta').innerHTML=comparePaths(hero.previous,nodes,points,'01','01J');
 if(byId('hybridDelta'))byId('hybridDelta').innerHTML=comparePaths(data['01'].nodes,nodes,points,'01J',code);
 if(byId('hybridMaps'))byId('hybridMaps').innerHTML=comparePaths(data['07'].nodes,data['07'].maps.nodes,points,code,'3 гнезда');
 if(byId('delta'))byId('delta').innerHTML=comparePaths(data['01'].nodes,chaos?nodes:data['06'].nodes,points,'01J',chaos?routeCode():'06 / 06R');
 if(byId('oldDelta'))byId('oldDelta').innerHTML=comparePaths(data['06'].oldMaps,nodes,points,'3 гнезда · прежний','3 гнезда · новый');
 if(byId('pairDelta')){
   const other=(pair||maps||late)?nodes:data['06'].pair.nodes;
   byId('pairDelta').innerHTML=comparePaths(data['06'].nodes,other,points,'Основной',maps?'3 гнезда':late?'Поздний':'2 гнезда');
 }
 for(const a of document.querySelectorAll('.choice nav a'))a.href=route(a.hash.split('&')[0].split('/')[2]);
 document.querySelector('label[for=points]').textContent=read(pointsKey())===null?'Пример для этапа':'Вложено очков';
 byId('preview').innerHTML=graph(Math.min(nodes.length,points+1));
 byId('next').innerHTML='<div class="micro">'+(done?'Все очки распределены':'Следующие шаги')+'</div>'+nodes.slice(points,points+3).map((_,i)=>'<div class="step">'+ascFrom(i+points+1)+'</div>').join('');
 document.querySelector('[data-op=minus]').disabled=points===0;
 document.querySelector('[data-op=plus]').disabled=done;
}
function setPoint(n,editing=false){
 points=clamp(n,nodes.length);save(pointsKey(),points);
 if(!editing||Number(byId('points').value)!==points)byId('points').value=points;
 paintTree();setHash(route('tree'),true);
}
function openTree(){
 selected=Math.min(points+1,nodes.length);
 const target=chapter===endgame?nodes.length:targets[chapter];
 showDialog(pane,'Путь по дереву',`<p class="hint">${names[chapter]} · ориентир к концу этапа — ${target} обычных очков. У героя другого уровня число очков может отличаться. Иди с первого пропущенного шага. Очки Восхождения считаются отдельно.</p>
 <div class="fulltree"><div><div class="visual" id="map"></div><div id="peek" class="step" aria-live="polite"></div><button class="download" data-op="set">Отметить до этого шага</button></div>
 <div id="routeList">${nodes.map((_,i)=>'<button data-idx="'+(i+1)+'" class="step">'+ascFrom(i+1)+'</button>').join('')}</div></div>`);
 showNode(selected,true);
}
function showNode(n,center){
 selected=clamp(n,nodes.length,1);
 byId('map').innerHTML=graph(selected,true);
 byId('peek').innerHTML=ascFrom(selected);
 const list=byId('routeList'), b=list.children[selected-1];
 list.querySelector('[aria-current]')?.removeAttribute('aria-current');
 b.setAttribute('aria-current','true');
 if(center)list.scrollTop=b.offsetTop-list.clientHeight*.3;
}
function equipment(){
 const item=stage.items;
 const kit=chaosMenu()||hybrid();

 const life=['20–35','30–50','40–70','60–80','65–90','65–90','70–100','80–120'][chapter];
 const res=['Закрывай холод перед финальным боссом.','Подними сопротивление молнии перед Джаманрой.','Набери 50–60% каждой стихии, затем доведи до 75%.','К концу четвёртого акта постарайся довести сопротивления стихиям до 75%.','После прибытия в Ориат проверь сопротивления всем трём стихиям. Цель — 75%.','Перед Зверем проверь сопротивления стихиям и подними сопротивление хаосу.','Цель — 75% каждой стихии и положительное сопротивление хаосу.','Сохраняй 75% каждой стихии и поднимай сопротивление хаосу.'][chapter];
 let weapon=hero.priority[0];
 if(chaos&&chapter<4)weapon=data['01'].priority[0];
 const labels=[dagger?'Кинжалы':'Мечи','Броня и пояс','Бижутерия'];
 let tips=[weapon,hero.priority[1],hero.priority[2]];
 if(chaos&&chapter<4)tips[2]=data['01'].priority[2];
 const rows=tips.map((t,i)=>'<div class="gear-row"><h3>'+labels[i]+'</h3><p>'+esc(t)+'</p></div>').join('');
 const examples=item.map((n,i)=>'<div><span>'+slots[i]+'</span><b>'+esc(n)+'</b></div>').join('');
 byId('gear').innerHTML=heading('shield','Снаряжение')+upgradePanel()+(kit?kitInfo():`<div class="gear-tips">${rows}</div>
 <p class="targets">${res} Ищи на броне +${life} здоровья, на сапогах — ${[10,15,20,25,25,25,30,30][chapter]}% скорости передвижения.</p><p class="hint">${esc(hero.defense)}</p>`)+`
 <details><summary>Примеры вещей ${chapter===endgame?'на 90-м уровне':'к концу этапа'}</summary><div class="slots">${examples}</div></details>
 <details id="calculator"><summary>Калькулятор урона ${dagger?'кинжала':'меча'}</summary>
 <p>Введи числа из верхних строк одного оружия. Качество уже учтено. Если стихии нет, оставь её поле пустым.</p>
 <div id="numbers">${['Физический','Молния','Огонь','Холод',...(kit?['Хаос']:[]),'Атак в сек.'].map((l,i)=>'<label>'+l+'<input maxlength="20" value="'+(kit?((chaos||hybrid())&&chapter>=(late?6:4)?['40–54','','','','115–319','1,45']:['45–75','1–20','','','','1,60']):['45–75','1–20','','','1,60'])[i]+'" placeholder="—"></label>').join('')}</div>
 <output id="result"></output><small>Сумма до применения навыка, критов и общих бонусов. ${kit?'Учитывается добавленный хаос. Впиши характеристики одной руки без повторного добавления свойств.':'Урон хаосом сюда не входит.'}</small></details>`;
 byId('numbers').addEventListener('input',calculate);calculate();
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
 const rawChaos=chaosMenu()||hybrid()?ele.pop():0;
 const sum=ele.reduce((a,b)=>a+b,0),fmt=n=>n.toLocaleString('ru-RU',{maximumFractionDigits:2});
 byId('result').textContent=phys+sum+rawChaos>0?'Физический '+fmt(phys)+' · Стихии '+fmt(sum)+(chaosMenu()||hybrid()?' · Хаос '+fmt(rawChaos):'')+' · Всего '+fmt(phys+sum+rawChaos)+' урона/с':'Укажи диапазон от меньшего к большему и скорость больше нуля.';
}
function install(){
 showDialog(pane,'Как установить билд',`<ol><li>Скачай план <b>${chaosMenu()?routeCode()+' · ':!maps&&hero.campaign?hero.campaign+' · ':''}${hero.name}${code==='06R'&&!rare?' · Разрыв души':''}${maps?' · 3 гнезда':''}</b> в формате .build.</li><li>Помести файл в папку <b>BuildPlanner</b> своей установки.<p>Windows</p><code>%USERPROFILE%\\Documents\\My Games\\Path of Exile 2\\BuildPlanner</code><p>SteamOS и Bazzite</p><code>steamapps/compatdata/2694490/pfx/drive_c/users/steamuser/Documents/My Games/Path of Exile 2/BuildPlanner</code></li><li>Открой в игре «План билда», выбери ${chaosMenu()?routeCode():hero.campaign||code}${maps?' с пометкой о гнёздах':''} и назначь умения на кнопки вручную.</li></ol><a class="download" href="./plans/${planFile()}" download>${icon('download')}Скачать .build</a>`);
}
async function share(){
 const url=location.href.split('#')[0]+route(location.hash.split('&')[0].split('/')[2]);
 try{await navigator.clipboard.writeText(url);toast('Ссылка на этап скопирована')}
 catch{showDialog(pane,'Ссылка на этап','<input id="shareurl" aria-label="Ссылка на гайд" readonly>');byId('shareurl').value=url;byId('shareurl').select()}
}
document.addEventListener('click',e=>{
 if(e.target.closest('.skip')){e.preventDefault();byId('content').focus();return}
 const hit=e.target.closest('button,[data-node]');
 if(!hit||!data)return;
 const d=hit.dataset;
 if(d.hero)return navigate(d.hero==='06'&&read('chaos')==='06R'?'06R':d.hero,chapter);
 if(d.branch)return navigate(d.branch,chapter);
 if(d.charge)return navigate(d.charge,chapter);
 if(d.kit){
  if((d.kit==='rare')===rare)return;
  if(!rare)save('lastSwordRoute',maps?'maps':pair?'pair':late?'late':'base');
  const previous=read('lastSwordRoute');
  setMode(rare?(previous==='maps'&&chapter!==endgame?'base':previous):'rare');load();setHash(route());byId('focus').scrollIntoView();return;
 }
 if(d.stage!==undefined)return navigate(code,d.stage);
 if(d.path){
  setMode(d.path);
  load();setHash(route('tree'),true);byId('tree').scrollIntoView();return;
 }
 if(d.idx)return showNode(d.idx,false);
 if(d.node){if(!pane.open)openTree();return showNode(d.node,true)}
 const op=d.op||hit.id;
 if(op==='close')hit.closest('dialog').close();
 if(op==='mobile')showDialog(byId('picker'),'Выбери билд','<div class="choices">'+pickList()+'</div><a class="source" href="https://github.com/Riannoni/poe2" target="_blank" rel="noopener">Расчёты на GitHub '+icon('external')+'</a>');
 if(op==='expand')openTree();
 if(op==='plus'||op==='minus')setPoint(points+(op==='plus'?1:-1));
 if(op==='set'){setPoint(selected);pane.close()}
 if(op==='top')scrollTo(0,0);
 if(op==='help')install();
 if(op==='share')share();
});
for(const p of document.querySelectorAll('dialog'))p.addEventListener('click',e=>{
 if(e.target!==p)return;
 const r=p.getBoundingClientRect();
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)p.close();
});
window.addEventListener('hashchange',()=>{if(data){if(pane.open)pane.close();initial()}});
fetch(document.querySelector('link[as=fetch]').href)
 .then(r=>{if(!r.ok)throw Error(r.status);return r.json()})
 .then(d=>{data=d;initial()})
 .catch(err=>{byId('loading').hidden=false;byId('loading').innerHTML='Не удалось загрузить гайды. <button onclick="location.reload()">Обновить</button>';console.error(err)});
