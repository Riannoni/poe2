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
 await size(1440,1050);
 await page.goto(origin,{waitUntil:'load'});
 await page.waitForSelector('#preview .graph',{timeout:5000});
 assert.equal(await page.$eval('.download',e=>e.href),origin+'/plans/01J.build');
 await go('guide#gear116');
 assert.match(page.url(),/#01\/3\/calculator/);
 await go('witch#ghost&points=18');
 assert.match(page.url(),/#05\/2\/tree/);
 await page.evaluate(()=>localStorage.clear());
 await page.goto('about:blank');
 await go('#01/3');
 let total=0;
 for(const width of [320,390,768,1024,1440]){
  await size(width,890);
  const problems=await page.evaluate(()=>{
  const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],bad=[];
  const ids=all('#builds button').map(b=>b.dataset.hero);
  if(ids.length!==7)throw Error('wrong build count');ids.push('07M','06R');
  for(const id of ids){
    if(id==='06R')$('#builds [data-hero="06"]').click();
    $(id==='07M'?'[data-charge="07M"]':id==='06R'?'button[data-branch="06R"]':'#builds [data-hero="'+id+'"]').click();
    if(id==='06')$('button[data-branch="06"]').click();
    for(let i=0;i<8;i++){
      $('#chapters [data-stage="'+i+'"]').click();
      const label=id+'/'+(i+1);
      const tabs=all('#chapters button').map(e=>e.textContent);
      if(tabs.join('|')!=='Акт I|Акт II|Акт III|Акт IV|Акт V|Акт VI|Карты|Эндгейм')bad.push(label+' tabs');
      if([4,5].includes(i)){
       if(!$('#focus .rewards')||!$('#focus .aim').textContent.includes(i===4?'54–60':'61–64'))bad.push(label+' rewards');
       else $('#focus .rewards').open=true;
      }
      if(/интерлюд/i.test($('#page').textContent))bad.push(label+' interludes');
      if(id==='01'){
        const lb=all('#skills .gem h3').filter(t=>t.textContent.includes('Пронзание')&&t.querySelector('kbd')?.textContent==='LB');
        if(lb.length!==(i===0?0:1))bad.push(label+' LB');
        if(i>=2&&!$('#play').textContent.includes('LB'))bad.push(label+' rotation');
      }
      if(!location.hash.startsWith('#'+label)||!$('h1').textContent||$('#builds [aria-current]').dataset.hero!==id.slice(0,2)||$('#chapters [aria-current]').dataset.stage!==String(i))bad.push(label+' route');
      if(!$('#hero .download').href.endsWith('.build')||all('.gem').length<2||all('.trial').length!==4||all('.slots>div').length!==10||all('#next .step').length!==3||!$('#preview .graph'))bad.push(label+' content');
      if(id==='01'&&(!$('#hero .download').href.endsWith('/plans/01J.build')||!$('#hero .kicker').innerText.includes('01J')||$('#jewels summary').textContent!=='Самоцветы · шаги 49, 68'||!$('#migration')||/79 и 83|шаге 79|шаге 83/.test($('#page').textContent)))bad.push(label+' 01J');
      if(!$('#jewels')||Boolean($('#jewels .download'))===['02','05'].includes(id))bad.push(label+' jewels');
      if(/undefined|NaN|\[object Object\]/.test($('#page').textContent))bad.push(label+' text');
      all('.card details').forEach(e=>e.open=true);
      if(document.documentElement.scrollWidth>innerWidth+1)bad.push(label+' width '+document.documentElement.scrollWidth+' '+all('section,header,nav,button,div,p,h1,h2,h3').filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,3).map(e=>e.id||e.className).join('/'));
      if(all('.hero-text,#chapters,#chapters button,.card,.gem,#builds,.fight,.gear-row,.actions').some(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+2))bad.push(label+' inside '+all('.hero-text,#chapters,#chapters button,.card,.gem,#builds,.fight,.gear-row,.actions').filter(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+2).map(e=>(e.id||e.className)+':'+e.scrollWidth+'/'+e.clientWidth));
    }
  }
  return bad;
  });
  if(problems.length){console.log(width,problems.length,problems.slice(0,5));errors.push('overflow or data '+width)}
  total+=72;
 }
 console.log('Guides tested:',total);
 await click('#timing');assert.match(page.url(),/route=late/);
 await click('#preview');assert.equal(await page.$$eval('[data-idx]',l=>l.length),123);
 await click('[data-idx="50"]');await click('[data-op=set]');assert.equal(await page.$eval('#points',e=>e.value),'50');
 await page.reload();await page.waitForSelector('#preview .graph');assert.equal(await page.$eval('#points',e=>e.value),'50');assert.ok(await page.$eval('#timing',e=>e.checked));
 await click('[data-op=plus]');await click('[data-stage="5"]');assert.equal(await page.$eval('#points',e=>e.value),'51');
 await click('[data-op=minus]');await click('[data-branch="06"]');assert.equal(await page.$eval('#points',e=>e.value),'50');
 await size(390,900);await page.click('#mobile');await page.click('#picker [data-hero="01"]');await page.click('[data-stage="2"]');
 await page.click('[data-op=help]');assert.match(await page.$eval('#popup',e=>e.innerText),/BuildPlanner/);await page.keyboard.press('Escape');
 await go('witch/#swords&points=20');assert.equal(await page.$eval('#points',e=>e.value),'20');console.log('Tree steps',await page.$eval('#next',e=>e.textContent.slice(0,96)));
 await page.$eval('#preview [data-node="15"] circle',e=>e.dispatchEvent(new MouseEvent('click',{bubbles:true})));
 assert.equal(await page.$eval('#routeList [aria-current]',e=>e.dataset.idx),'15');await page.keyboard.press('Escape');
 await go('guide/#gear116');assert.ok(await page.$eval('#calculator',e=>e.open));assert.match(await page.$eval('#result',e=>e.innerText),/112[.,]8/);
 await go('guide/#dual06R');assert.match(page.url(),/#06R\/5/);assert.match(await page.$eval('.download',e=>e.href),/MM-08R/);
 await go('guide/#rb115');assert.match(page.url(),/#01\/3/);
 await go('#build=MM-07B&profile=campaign-A3&tab=skills');await page.waitForFunction(()=>location.hash.startsWith('#01/3/skills'),{timeout:2500});
 await go('');assert.match(page.url(),/#01\/3/);assert.equal(await page.$eval('#points',e=>e.value),'20');
 console.log('Legacy, local state, tree, mobile, calculator OK');
 await go('#01J/3/jewels&points=48');
 await page.waitForFunction(()=>document.querySelector('#jewels')?.open);
 assert.match(await page.$eval('#next .step',e=>e.innerText),/Гнездо для самоцвета/);
 assert.equal(await page.$eval('#jewels summary',e=>e.textContent),'Самоцветы · шаги 49, 68');
 assert.match(await page.$eval('#focus',e=>e.textContent),/шаге 49/);
 await click('#preview');
 const primary=JSON.parse(fs.readFileSync(path.join(root,'plans','01J.build'),'utf8'));
 assert.deepEqual(await page.$$eval('#routeList b',els=>els.map(e=>e.textContent)),primary.passives.slice(0,110).map(p=>p.additional_text.split('\n')[0].split(' · ')[1]));
 await page.keyboard.press('Escape');
 await go('#01/3/migration&points=51');
 await page.waitForFunction(()=>document.querySelector('#migration')?.open);
 assert.match(await page.$eval('#priorDelta',e=>e.textContent),/37 из 51/);
 assert.equal(await page.$$eval('#priorDelta li',l=>l.length),28);
 assert.match(await page.$eval('#next .step',e=>e.textContent),/Уклонение и энергетический щит/);
 await page.reload();await page.waitForSelector('#preview .graph');
 assert.equal(await page.$eval('#points',e=>e.value),'51');
 await go('#01/4/jewels&points=67');
 await page.waitForFunction(()=>document.querySelector('#points').value==='67');
 assert.match(await page.$eval('#next .step',e=>e.textContent),/Гнездо для самоцвета/);
 assert.match(await page.$eval('#focus',e=>e.textContent),/шаге 68/);
 console.log('01J game order, sockets, saved points and migration OK');
 await go('#01/3/transition&points=38');
 await page.waitForFunction(()=>document.querySelector('#transition')?.open);
 assert.match(await page.$eval('#delta',e=>e.textContent),/31 из 38/);
 assert.equal(await page.$$eval('#delta li',l=>l.length),14);
 await click('[data-op=plus]');
 assert.match(await page.$eval('#delta',e=>e.textContent),/32 из 39/);
 await go('#01/8/jewels');
 await page.waitForFunction(()=>document.querySelector('#jewels')?.open);
 assert.match(await page.$eval('#jewels summary',e=>e.textContent),/49, 68/);
 await click('#jewels a[href*="route=maps"]');
 await page.waitForFunction(()=>document.querySelector('[data-path="maps"]')?.getAttribute('aria-current')==='true');
 assert.equal(await page.$eval('#points',e=>e.value),'110');
 await click('[data-op=minus]');
 await page.reload();await page.waitForSelector('#preview .graph');
 assert.equal(await page.$eval('#points',e=>e.value),'109');
 await click('[data-path="base"]');
 assert.equal(await page.$eval('#points',e=>e.value),'39');
 for(const w of [320,390,1440]){
   await size(w,900);
   for(const id of ['01','03','04','06','06R','07','07M']){
     await go('#'+id+'/8/tree&route=maps');
     await page.waitForFunction(id=>location.hash.startsWith('#'+id+'/8/')&&document.querySelector('[data-path="maps"]')?.hasAttribute('aria-current')&&document.querySelector('#hero .download')?.href===document.querySelector('#jewels .download')?.href,{timeout:4000},id);
     const file=await page.$eval('#hero .download',e=>e.href);
     assert.ok(file.endsWith('-jewels.build'));
     const alt=JSON.parse(fs.readFileSync(path.join(root,'plans',path.basename(file)),'utf8'));
     await click('#jewels details summary');
     assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
     await click('#preview');
     const names=await page.$$eval('#routeList b',els=>els.map(e=>e.textContent));
     assert.deepEqual(names,alt.passives.slice(0,-8).map(x=>x.additional_text.split('\n')[0].split(' · ')[1]));
     await page.keyboard.press('Escape');
     await click('[data-path="base"]');
     assert.ok(!(await page.$eval('#hero .download',e=>e.href)).endsWith('-jewels.build'));
   }
 }
 await go('#01/7/tree&route=maps');
 await page.waitForFunction(()=>location.hash.startsWith('#01/8/tree')&&document.querySelector('[data-path="maps"]')?.hasAttribute('aria-current'));
 await go('#build=MM-07B&profile=campaign-A6&tab=skills');
 await page.waitForFunction(()=>location.hash.startsWith('#01/6/skills'));
 assert.equal(await page.$eval('#chapters [aria-current]',e=>e.textContent),'Акт VI');
 await page.evaluate(()=>{localStorage.clear();localStorage.setItem('riannoni.poe2.chapter','6')});
 await page.goto('about:blank');await go('');
 assert.equal(await page.$eval('#chapters [aria-current]',e=>e.textContent),'Карты');
 await click('[data-stage="4"]');assert.equal(await page.$eval('#points',e=>e.value),'68');
 await click('[data-stage="5"]');assert.equal(await page.$eval('#points',e=>e.value),'79');
 await page.reload();await page.waitForSelector('#preview .graph');
 assert.equal(await page.$eval('#chapters [aria-current]',e=>e.textContent),'Акт VI');
 await click('[data-stage="6"]');assert.equal(await page.$eval('#points',e=>e.value),'88');
 await size(360,800);
 await page.goto('about:blank');
 await go('#06R/6/transition&route=pair&points=82');
 const checkPlan=async file=>assert.equal(await page.$eval('#hero .download',e=>e.href),origin+'/plans/'+file);
 await checkPlan('06RJ.build');
 assert.match(await page.$eval('#delta .diffstat',e=>e.textContent),/57 из 82/);
 assert.equal(await page.$eval('#transition',e=>e.open),true);
 assert.equal(await page.$$eval('#gear .loot:not(.improved) details',e=>e.length),11);
 assert.equal(await page.$$eval('#upgrade .improved details',e=>e.length),10);
 assert.equal(await page.$$eval('#numbers input',e=>e.length),6);
 assert.match(await page.$eval('#jewels summary',e=>e.textContent),/49, 65/);
 await click('[data-branch="06"]');
 await checkPlan('06J.build');
 assert.equal(await page.$eval('#points',e=>e.value),'82');
 assert.match(await page.$eval('#skills',e=>e.textContent),/Пронзание/);
 await click('[data-kit="rare"]');
 await checkPlan('01J.build');
 assert.equal(await page.$('#gear .uniques'),null);
 assert.match(await page.$eval('#jewels summary',e=>e.textContent),/49, 68/);
 await click('[data-kit="sword"]');
 await checkPlan('06J.build');
 await click('[data-path="base"]');
 await checkPlan('MM-08B.build');
 await click('#timing');
 await checkPlan('06L.build');
 await click('[data-branch="06R"]');
 await checkPlan('06RL.build');
 assert.match(await page.$eval('#jewels summary',e=>e.textContent),/76/);
 await click('[data-stage="7"]');
 await click('[data-path="maps"]');
 await checkPlan('MM-08R-jewels.build');
 assert.match(await page.$eval('#jewels summary',e=>e.textContent),/61, 101, 106/);
 await click('[data-kit="rare"]');
 await checkPlan('01J.build');
 await click('[data-kit="sword"]');
 await checkPlan('MM-08R-jewels.build');
 await page.goto('about:blank');
 await go('#06/5/gear&route=maps');
 await checkPlan('MM-08B.build');
 await page.evaluate(()=>document.querySelectorAll('#gear details,#jewels,#jewels details').forEach(e=>e.open=true));
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 console.log('06 and 06R branches, gear, jewels, route changes and all chaos downloads OK');
 console.log('Acts V and VI, Skewer, progress, legacy URLs, 21 alternate trees and game downloads OK');
 await page.goto('about:blank');
 await go('#07/6/compare&points=82');
 await checkPlan('07.build');
 assert.ok(await page.$eval('#compare',d=>d.open));
 assert.match(await page.$eval('#upgrade',d=>d.textContent),/65-му/);
 assert.match(await page.$eval('#skills',d=>d.textContent),/Потрошение/);
 await click('[data-charge="07M"]');
 await checkPlan('07M.build');
 assert.match(await page.$eval('#skills',d=>d.textContent),/Метка снайпера/);
 assert.equal(await page.$eval('#points',e=>e.value),'82');
 await page.evaluate(()=>document.querySelectorAll('details').forEach(e=>e.open=true));
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 console.log('07 and 07M, comparison and gear OK');
 await page.goto('about:blank');
 await go('#06/8/maximum');
 await page.waitForSelector('#maximum[open]');
 for(const width of [320,390,768,1024,1440]){
   await size(width,890);
   for(const id of ['01','06R','06','07']){
     await page.evaluate(k=>{location.hash='#'+k+'/8/maximum'},id);
     await page.waitForFunction(k=>document.querySelector('#maximum[open] [aria-current]')?.hash==='#'+k+'/8/maximum',{},id);
     const before=await page.$eval('#points',e=>e.value);
     for(const tier of [0,1,2]){
       await click('[data-peak="'+tier+'"]');
       const verdict=await page.evaluate(async({tier,id})=>{
         const sel=s=>document.querySelector('#maximum '+s);
         const panel=document.querySelector('#maximum');
         panel.querySelectorAll('details').forEach(el=>el.open=true);
         if(document.documentElement.scrollWidth>innerWidth+1)return 'viewport';
         for(const el of panel.querySelectorAll('table,summary,dd,a,li,.max-scores div,.max-path label')){
           if(el.clientWidth>0&&el.scrollWidth>el.clientWidth+2)return el.outerHTML.slice(0,160);
         }
         if(!sel('[aria-pressed=true]')||sel('[aria-pressed=true]').dataset.peak!==String(tier))return 'tier';
         if(panel.querySelectorAll('.max-path label').length!==(tier?13:0))return 'nodes';
         if(/undefined|NaN|\[object Object\]/.test(panel.textContent))return 'values';
         const a=sel('#maxLoadout a[download]');
         const doc=new DOMParser().parseFromString(await (await fetch(a.href)).text(),'application/xml');
         if(doc.querySelector('Build')?.getAttribute('level')!==(tier?'100':'90'))return 'level';
         const nodes=doc.querySelector('Spec').getAttribute('nodes').split(',');
         if(nodes.length!==(tier?133:120))return 'tree';
         if([...panel.querySelectorAll('.max-path small')].some(s=>!nodes.includes(s.textContent)))return 'metadata';
         if(tier===2&&id!=='01'&&!nodes.includes('59451'))return 'keystone';
         if(tier===2&&id==='06'&&!/396\s777/.test(sel('.max-scores').textContent))return 'late DPS';
         return 'ok';
       },{id,tier});
       assert.equal(verdict,'ok',[width,id,tier,verdict].join(' · '));
     }
     await click('.max-path input');
     const checked=await page.$eval('.max-path input',e=>e.checked);
     await click('[data-peak="1"]');await click('[data-peak="2"]');
     assert.equal(await page.$eval('.max-path input',e=>e.checked),checked);
     assert.equal(await page.$eval('#points',e=>e.value),before);
   }
 }
 console.log('Maximum: 60 profiles and screen combinations, downloads, independent progress OK');
 await page.goto('about:blank');
 await go('#06/8/maximum&tier=damage');
 await page.waitForSelector('#maximum[open] [data-peak="2"][aria-pressed=true]');
 assert.match(await page.$eval('.max-scores',d=>d.textContent),/396\s777/);
 await click('#maximum .max-picks a[href*="07/8"]');
 await page.waitForFunction(()=>location.hash.startsWith('#07/8/maximum&tier=damage')&&/77\s175/.test(document.querySelector('.max-scores').textContent));
 await click('#maximum [data-peak="0"]');
 await page.reload();await page.waitForSelector('#maximum[open] [data-peak="0"][aria-pressed=true]');
 assert.match(await page.$eval('.max-scores',d=>d.textContent),/54\s008/);
 console.log('Direct links to peak and level 90 OK');
 assert.deepEqual(errors,[]);
 console.log('QA OK');
 } finally {
   await browser.close();
   server.close();
 }
})().catch(e=>{console.error(e);process.exit(1)});
