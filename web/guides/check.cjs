// Pass the output of lab/build-guides.py with its default /poe2/ prefix.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const c=require('@sparticuz/chromium'), p=require('puppeteer-core');
const root=fs.realpathSync(process.argv[2]);
assert.ok(fs.existsSync(path.join(root,'v2/heroes.json')));
(async()=>{
 const server=require('node:http').createServer((req,res)=>{
   const raw=req.url.split('?')[0];
   if(!/^\/poe2(?:\/|$)/.test(raw)||raw.includes('..')){res.writeHead(404);res.end();return}
   let name=path.join(root,raw.substring(5));
   if(fs.existsSync(name)&&fs.statSync(name).isDirectory())name=path.join(name,'index.html');
   if(!fs.existsSync(name)){res.writeHead(404);res.end();return}
   const mime={css:'text/css',js:'application/javascript',html:'text/html; charset=utf-8',json:'application/json',webp:'image/webp'};
   res.setHeader("Content-Type",mime[name.split('.').pop()]||'application/octet-stream');
   res.end(fs.readFileSync(name))
 });
 const browser=await p.launch({args:c.args,executablePath:await c.executablePath(),headless:true});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const origin='http://127.0.0.1:'+server.address().port+'/poe2';
 const page=await browser.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 const size=(width,height)=>page.setViewport({width,height,deviceScaleFactor:1});
 const go=async part=>{
   await page.goto(origin+'/'+part,{waitUntil:"load"});
   await page.waitForSelector('#preview .graph',{timeout:5000})
 };
 const click=s=>page.evaluate(s=>document.querySelector(s).click(),s);
 try{

 const check=async (hash,file,match)=>{
   await page.evaluate(h=>location.hash=h,hash);
   await page.waitForFunction((f,r)=>document.querySelector('#hero .download')?.getAttribute('href')==='./plans/'+f &&
     (!r||location.hash.startsWith(r)),{timeout:4000},file,match);
 };
 const width=async label=>{
   const overflow=await page.evaluate(()=>{
    const list=[...document.querySelectorAll('body,.card,.skill,.skill h3,.tabs,#chapters,.layout,.line,.inventory,.dock,.fulltree,dialog[open],.jewel,.pros,.tabs button')];
    return list.filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+2).map(n=>[n.id||n.className||n.tagName,n.clientWidth,n.scrollWidth,n.innerText.slice(0,40)]);
   });
   assert.deepEqual(overflow,[],label+' '+JSON.stringify(overflow));
 };
 const value=s=>page.$eval(s,e=>e.value);
 const txt=s=>page.$eval(s,e=>e.innerText);
 const count=s=>page.$$eval(s,a=>a.length);
 const entry=async()=>page.waitForFunction(()=>document.querySelector('#preview .graph'),{timeout:4000});
 const list=JSON.parse(fs.readFileSync(path.join(root,'v2/catalog.json')));
 await size(1440,940);
 await go('');
 assert.equal(await page.$eval('#hero .download',e=>e.href),origin+'/plans/01J.build');
 assert.equal(await page.evaluate(()=>performance.getEntriesByType('resource').filter(e=>e.name.includes('heroes.json')).length),0);
 await click('#choose');
 assert.equal(await count('[data-hero]'),10);
 assert.deepEqual(await page.$$eval('[data-hero]',a=>a.map(e=>e.dataset.hero)),list.order);
 await click('[data-hero="06"]');
 await page.waitForFunction(()=>document.body.dataset.build==='06');
 await check('#06R/6/transition&route=pair&points=82','06RJ.build','#06/6/transition');
 await page.waitForFunction(()=>document.querySelector('#delta')?.innerText.includes('совпадает'));
 assert.equal(await value('#points'),'82');
 assert.match(await txt('#delta'),/57 из 82/);
 await click('[data-op=plus]');
 assert.equal(await value('#points'),'83');
 await page.reload({waitUntil:'load'});await entry();
 assert.equal(await value('#points'),'83');
 await click('#tree header [data-op=expand]');
 assert.equal(await count('#routeList [data-idx]'),123);
 await click('[data-idx="65"]');assert.match(await txt('#peek'),/Гнездо/);
 await click('[data-op=in]');assert.equal(await page.$eval('#map svg',e=>e.style.width),'150%');
 await click('[data-op=set]');assert.equal(await value('#points'),'65');
 await check('#06R/8/maximum&tier=damage','06RJ-max.build','#06/9/overview');
 assert.equal(await value('#points'),'0');
 assert.equal(await count('.jewel'),3);
 assert.match(await txt('#overview'),/344 260/);
 await click('#overview [data-jump]');
 await page.waitForFunction(()=>document.querySelector('#transition').open);
 await click('[data-op=plus]');
 await check('#06/6/tree','06RJ.build','#06/6/tree');
 assert.equal(await value('#points'),'65');
 await check('#06/8/transition','06RJ-200.build','#06/8/transition');
 assert.equal(await value('#points'),'0');
 assert.equal(await value('#compareCount'),'110');
 await page.waitForFunction(()=>document.querySelector('#delta')?.innerText.includes('06RJ → 06RJ-200'));
 await click('[data-op=plus]');
 await check('#06/6/shopping','06RJ.build','#06/6/shopping');
 assert.equal(await value('#points'),'65');
 assert.ok(await page.$eval('#shopping',e=>e.open));
 await check('#06/8/tree','06RJ-200.build','#06/8/tree');
 assert.equal(await value('#points'),'1');
 await check('#07M/6/skills','07.build','#07/6/skills');
 assert.match(await txt('#skills'),/Наступление/);
 assert.equal(await count('#shopping a[href="./v2/budget/07-act6.xml"]'),1);
 assert.match(await page.$eval('#shopping',e=>e.textContent),/Spirit Charm/);
 assert.match(await page.$eval('#shopping',e=>e.textContent),/Phoenix Whorl/);
 assert.match(await txt('#play'),/бивня/i);
 assert.doesNotMatch(await txt('#sections'),/Метка снайпера/i);
 assert.ok(await count('#shopping .buy a[href*="/trade2/"]')>=12);
 await click('[data-op=tips]');assert.ok(await count('.skill details[open]'));
 await click('#gear .s1');
 assert.match(await txt('#item'),/Благослонность/);
 await click('.s8');assert.match(await txt('#item'),/Кольцо/);
 await click('[data-quest="quest26.5.0"]');
 await page.reload({waitUntil:'load'});await entry();
 assert.equal(await txt('#counter'),'1 / 25');
 await size(390,844);
 // Reflow changes which card is visible. Switch stages from the skills section.
 await page.$eval('#skills',e=>e.scrollIntoView({block:'start'}));
 await page.waitForFunction(()=>document.querySelector('#skills').getBoundingClientRect().top<=112 &&
   document.querySelector('#toc [aria-current="true"]')?.dataset.jump==='skills',{timeout:4500});
 await click('[data-op=stages]');await click('dialog [data-stage="8"]');
 await page.waitForFunction(()=>location.hash.startsWith('#07/9/skills'));
 await click('[data-op=contents]');await click('dialog [data-jump="gear"]');
 await page.waitForFunction(()=>location.hash==='#07/9/gear');
 await click('.s1');assert.match(await txt('#item'),/Благослонность/);
 await click('[data-op=expand]');await width('dialog mobile');await click('[data-op=close]');
 await check('#07M/8/tree&route=maps','07-max.build','#07/9/tree');
 await check('#01J/3/migration','01J.build','#01/3/transition');
 await check('#03/8/tree&route=maps','MM-03B-jewels.build','#03/8/tree&route=maps');
 await click('#tree a.link');
 await page.waitForFunction(()=>!location.hash.includes('maps'));
 await go('guide#gear116');
 assert.match(page.url(),/#01\/3\/calculator/);
 await go('witch#ghost&points=18');
 assert.match(page.url(),/#05\/2\/tree/);
 console.log('Legacy URLs, guide picker, skill cards, slots, saved points, zoom, rewards, comparisons and mobile navigation OK');
 let checked=0;
 for(const id of list.order){
   const item=JSON.parse(fs.readFileSync(path.join(root,'v2/guide-'+id+'.json')));
   for(let i=0;i<item.stages.length;i++){
    const name='#'+id+'/'+(item.standalone?8:i+1);
    const budget=i===7&&!!item.budget;
    const file=id==='10'?item.stages[i].file:i===8?item.peak.file:budget?item.budget.file:item.file;
    await check(name,file,name);
    const stage=item.stages[i];
    assert.equal(await count('.skill'),stage.skills.length+Number(!!stage.granted),name);
    assert.equal(await count('.slot'),10);
    assert.equal(await page.$eval('#page',e=>e.hidden),false,name);
    assert.equal(await count('.quests'),6);
    assert.equal(await count('.tabs [data-stage]'),item.stages.length);
    assert.equal(await count('.trial'),4);
    assert.equal(await count('#toc a'),await count('section'));
    if(item.budget?.trade&&[5,6,7].includes(i)){
     assert.ok(await count('details#shopping a[href*="/trade2/"]'),name);
     await page.$eval('#shopping',e=>e.open=true);
    }
    if(budget){
     assert.equal(await page.$eval('#points',e=>e.max),'110');
     assert.equal(await count('.jewel'),3);
     assert.equal(await count('#links [href="./v2/budget/'+item.budget.profile+'.xml"]'),1);
    }
    if(id==='07' && i>=5){
     assert.equal(await count('#skills .skill'),i>=6?9:8,name);
     const cards=await page.$$eval('#skills .skill h3',nodes=>nodes.map(el=>el.textContent));
     if(i===6){
      assert.match(cards[0],/Наступление.*A/,name);
      assert.match(cards[1],/Потрошение.*X/,name);
      assert.match(cards[2],/Прорыв сквозь реальность.*Y/,name);
      assert.match(cards.join(' '),/Оздоровление.*L1/);
      assert.match(cards.join(' '),/Шёпот проклятых.*R1/);
      assert.match(cards.join(' '),/Шок и трепет.*R2/);
      assert.match(cards.join(' '),/Проводящий клинок.*L2/);
      const current=await page.$$eval('#skills .skill',nodes=>nodes.map(el=>el.textContent));
      assert.match(current[1],/Разъярение II.*Сияние Иш.*Возвышенные заряды/);
      assert.match(current[2],/Очищающее пламя/);
      assert.equal(current.filter(x=>x.includes('Губительное прикосновение')).length,2);
      assert.match(await txt('#skills'),/142 . 148/);
      assert.doesNotMatch(cards.join(' '),/Час нужды/);
      assert.match(await txt('#tree'),/Крепкий барьер/);
      assert.equal(await count('#tree .callout [data-step]'),8);
      await click('#tree .callout [data-step="105"]');
      assert.match(await txt('#peek'),/Крепкий барьер/);
      await click('#popup [data-op=close]');
      const n=await value('#points');
      await click('#skills [data-level="76"]');
      assert.match(await txt('#skills'),/Эффективность II/);
      assert.match(await txt('#skills'),/Час нужды/);
      assert.doesNotMatch(await txt('#skills'),/Разъярение II/);
      await click('#overview [data-level="83"]');
      assert.equal(await value('#points'),n);
      await click('#gear [data-slot="0"]');
      assert.match(await txt('#item'),/Мучительный рассекатель/);
      await page.$eval('#shopping',e=>e.open=true);
     } else assert.match(cards[0],i>=7?/Наступление.*A/:/Наступление.*RB/,name);
     assert.match(cards[1],/Потрошение.*X/,name);
     assert.match(await page.$$eval('#skills .skill',nodes=>nodes[1].textContent),/Сияние Иш/,name);
     const allLinks=await page.$$eval('#skills .skill',nodes=>nodes.map(el=>el.textContent));
     assert.match(allLinks[1],i===6?/Разъярение II/:/Эффективность II/,name);
     assert.match(allLinks.find(t=>t.includes('Шок и трепет')),/Тяжёлые снаряды II/,name);
     assert.match(allLinks.find(t=>t.includes('Вестник грома')),/Увеличенная область II/,name);
     if(i>=6){
      assert.match(cards.join(' '),i>=6?/Шёпот проклятых.*R1/:/Шёпот проклятых.*LT.*X/,name);
      assert.match(allLinks.find(t=>t.includes('Шёпот проклятых')),/Свирепый клич/,name);
      assert.match(allLinks[0],/Поиск уязвимости/,name);
      assert.match(allLinks.find(t=>t.includes('Богохульство')),/Возвышенное проклятие/,name);
     }else assert.doesNotMatch(cards.join(' '),/Шёпот проклятых/,name);
     if(i===6){
      assert.equal(await count('#atlas a[href$="07-Atlas-66.xml"]'),1,name);
      assert.ok(await count('a[href$="07-76.xml"]'),name);
      assert.match(await page.$eval('#atlas',e=>e.textContent),/Спагеттификация/,name);
      assert.match(allLinks[1],/Возвышенные заряды/,name);
     }
     assert.match(cards[2],/Прорыв сквозь реальность.*Y/,name);
     assert.match(cards.find(t=>t.includes('Проводящий клинок')),i>=6?/Проводящий клинок.*L2/:/Проводящий клинок.*LT.*RB/,name);
     {
      assert.match(cards.join(' '),i>=6?/Шок и трепет.*R2/:/Шок и трепет.*LB/,name);
      assert.match(cards.join(' '),/Вестник грома/,name);
      assert.doesNotMatch(cards.join(' '),/Измор/,name);
     }
     if(i!==6)assert.doesNotMatch(cards.join(' '),/Оздоровление/,name);
     assert.doesNotMatch(cards.join(' '),/Пронзание|Разрывающий рывок|Заряженный разрез/,name);
     assert.doesNotMatch(await txt('#sections'),/LT\s*\+\s*LB|LT\s*\+\s*Y/,name);
     assert.match(await page.$eval('#skills',e=>e.textContent),/Как двигаться быстрее/,name);
    }
    if(id==='10'){
     assert.equal(await count('.jewel'),4);
     assert.equal(await count('#links [href="./v2/budget/'+stage.profile+'"]'),1);
     assert.equal(await page.$eval('#points',e=>e.max),String(105+i*5));
     assert.match(await txt('#skills'),/Разрывающий рывок/);
     assert.match(await txt('#skills'),/Уязвимость к стихиям/);
     assert.match(await txt('#skills'),/Власть молний/);
     assert.match(await txt('#skills'),/168 . 169/);
     assert.match(await txt('#skills'),/Третье гнездо оставь пустым/);
     const links = await page.$$eval('#skills article.skill',els=>Object.fromEntries(els.map(e=>[
       e.querySelector('h3 span').firstChild.textContent.trim(),
       Array.from(e.querySelectorAll('li span'),el=>el.textContent.trim())
     ])));
     assert.deepEqual(links['Час нужды'],['Ускорение перезарядки II','Знамение Утреда']);
     assert.deepEqual(links['Слияние стихий'],['Мастерство молнии','Ясность ума I']);
     assert.deepEqual(links['Богохульство'],['Уязвимость к стихиям','Увеличенная область II','Мастерство холода']);
     assert.equal(links['Разрывающий рывок'].length,4);
     assert.equal(links['Шок и трепет'].length,4);
     assert.match(await txt('#gear'),/Brimstone Skewer/);
     assert.match(await txt('#jewels'),/Honour Creed/);
     assert.match(await txt('#jewels'),/Eagle Ruin/);
     assert.match(await txt('#play'),/Только II · A/);
     await page.$eval('#transition',e=>e.open=true);
     await page.waitForFunction(()=>document.querySelector('#transition .delta'));
    }
    if(item.standalone){
     assert.equal(await txt('.tabs [data-stage]'),'Эндгейм');
     assert.equal(await count('.jewel'),3);
     assert.equal(await count('#links [href="./compare/'+id+'.xml"]'),1);
     assert.equal(await page.$eval('#points',e=>e.max),'110');
     assert.match(await txt('#play'),/RB/);
    }
    assert.equal(await count('#links [href="./plans/current.zip"]'),1);
    if(i===8||budget||item.standalone){
     assert.equal(await count('#preview .socket'),3,name);
     assert.equal(await count('#links [href$=".xml"]'),1);
    }
    const assets=await page.evaluate(async()=>{
      const images=[...document.images];
      images.forEach(e=>e.loading='eager');
      await Promise.all(images.map(e=>e.decode().catch(()=>{})));
      return images.filter(e=>!e.naturalWidth).map(e=>e.src);
    });
    assert.deepEqual(assets,[],name);
    assert.doesNotMatch(await txt('#sections'),/07M|06RL|06J\.build|undefined|NaN|Интерлюди/);
    const widths=id==='10'||(i===6&&id==='07')||i===7||i===8||item.standalone?[320,360,390,580,600,740,768,980,1024,1191,1440]:[360,1440];
    for(const w of widths){await size(w,850);await width(name+' '+w);checked++}
   }
   console.log(id+' · '+item.stages.length+' stages OK');
 }
 assert.deepEqual(errors,[]);
 console.log('QA OK · '+checked+' responsive checks');
 } finally {await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exit(1)});
