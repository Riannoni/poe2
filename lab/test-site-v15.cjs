const fs=require('fs'), assert=require('node:assert/strict'),c=require('@sparticuz/chromium'), p=require('puppeteer-core');
(async()=>{
 const server=require('http').createServer((req,res)=>{
   const path=req.url.split('?')[0];if(!/^\/[A-Za-z0-9.\/-]*$/.test(path)||path.includes('..'))return res.end();
   const file='/repo/dist'+(path==='/'?'/index.html':path);
   if(!fs.existsSync(file)){res.writeHead(404);res.end();return}
   res.setHeader('content-type',({'css':'text/css','js':'application/javascript','html':'text/html','json':'application/json'})[file.split('.').pop()]+'; charset=utf-8');
   fs.createReadStream(file).pipe(res);
 });server.listen(8080,'127.0.0.1');
 const browser=await p.launch({args:c.args,executablePath:await c.executablePath(),headless:true});
 const page=await browser.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 const data=JSON.parse(fs.readFileSync('/repo/dist/data.json'));
 for(const width of [360,1280]){
  await page.setViewport({width,height:800});
  await page.goto('http://127.0.0.1:8080/');
  await page.waitForSelector('.step',{timeout:4500}).catch(()=>{throw Error(errors.join(','))});
  const result=await page.evaluate((builds)=>{
   const $=q=>document.querySelector(q),all=q=>Array.from(document.querySelectorAll(q));
   const click=q=>{if(!$(q))throw Error(q);$(q).click()};
   let n=0, over=[];
   function verify(q,v){if(document.documentElement.scrollWidth>innerWidth||$(q).scrollWidth>$(q).clientWidth+2)over.push([v.id,q,innerWidth,$(q).scrollWidth])}
   for(const r of all('[data-route]')){r.click();if(!location.hash.includes(r.dataset.to||'campaign-start'))throw Error(r.dataset.to+' route')};click('[data-compare-mode="metrics"]');
   for(const a of all('[data-comparison-preset]'))click('[data-comparison-preset="'+a.dataset.comparisonPreset+'"]');
   for(const b of builds){
    click('.build-choice[data-select-build="'+b.id+'"]');
    if(all('.step').length!==10)throw Error('stage count');
    for(const v of [...b.campaignProfiles,...b.variants]){
     if(v.kind!=='campaign')click('.step:nth-child('+(v.step+1)+')');
     click('[data-profile="'+v.id+'"]');
     if(!location.hash.includes('profile='+v.id)||!$('.button-primary').href.endsWith(v.download)||!$('.stats-grid').textContent.includes(v.mainSkill))throw Error('selection '+b.id+v.id);
     verify('.detail-body',v); if(v.kind!=='campaign'&&!$('.kits[open] .profile-tab.is-active'))throw Error('closed variant '+v.id);
     for(const tab of ['skills','items','passives','rotation','review','tests','roadmap']){
      click('[data-content-tab="'+tab+'"]');verify('#content-panel',v);
      if(tab==='skills'&&!$('.skill-grid').textContent.includes(v.mainSkill))throw Error('wrong main');
      if(!$('.game-button').href.endsWith(v.game.file))throw Error('wrong .build');
      if(tab==='skills'&&all('.skill-card').length!==v.skills.length)throw Error('skills');
      if(tab==='items'&&all('.equipment').length!==v.items.length)throw Error('equipment');
      if(tab==='passives'&&!$('.tree-viewer'))throw Error('tree');
      if(tab==='rotation'&&!$('.turns').textContent.includes(v.actions[0]))throw Error('rotation');
      if(tab==='roadmap'&&!$('.main-gem'))throw Error('main gem');
     }
     click('[data-show-code]');if($('textarea').value!==v.code)throw Error('code');n++;
    }
   }
   return {n,over:over.slice(0,4)};
  },data.builds);
  console.log(width,JSON.stringify(result));assert.equal(result.n,data.builds.reduce((n,b)=>n+b.variants.length+b.campaignProfiles.length,0));assert(!result.over.length);
 }
 await page.goto('http://127.0.0.1:8080/#build=MM-07B&profile=campaign-A2&tab=roadmap');await page.reload();await page.waitForSelector('[data-mark]');await page.click('[data-mark]');await page.reload();await page.waitForSelector('.step.done');assert(await page.$eval('[data-mark]',e=>e.checked));console.log('progress OK');
 if(fs.existsSync('/repo/planner-v1.5.html')){
   await page.goto('file:///repo/planner-v1.5.html#build=MM-02A&profile=ideal100-manual&tab=skills');
   await page.waitForSelector('.skill-card',{timeout:6000});assert((await page.$eval('.profile-label',x=>x.textContent)).includes('8 кноп'));
   await page.evaluate(()=>{window.saved=null;URL.createObjectURL=x=>{window.saved=x;return 'blob:test'};HTMLAnchorElement.prototype.click=()=>{};document.querySelector('[data-local-xml]').click()});
   await page.waitForFunction(()=>window.saved,{timeout:3000});assert.equal(await page.evaluate(()=>window.saved.text()),fs.readFileSync('/repo/dist/downloads/MM-02A-ideal100-manual.xml','utf8'));console.log('offline XML OK');
   await page.evaluate(()=>{window.saved=null;document.querySelector('[data-game]').click()});await page.waitForFunction(()=>window.saved,{timeout:3000});
   assert.equal(await page.evaluate(()=>window.saved.text()),fs.readFileSync('/repo/dist/downloads/game/MM-02A-ideal100-manual.build','utf8'));console.log('offline .build OK');
 }
 await page.goto('http://127.0.0.1:8080/#build=MM-07B&profile=focus-rage90&tab=roadmap');await page.waitForSelector('.step');
 assert(await page.$eval('.howto',el=>el.textContent.includes('Слабость')));
 assert(await page.$eval('.gem-chain',el=>el.textContent.includes('Свирепость III')));
 await page.click('[data-profile="focus-rapid90"]');
 assert(await page.$eval('.gem-chain',el=>el.textContent.includes('Быстрые атаки II')));
 await page.click('[data-content-tab="passives"]');assert(await page.$('.tree-node.gained'));console.log('focus & tree OK');
 console.log('errors',errors.slice(0,4));assert.equal(errors.length,0);await browser.close();server.close()
})().catch(e=>{console.error(e);process.exit(1)})