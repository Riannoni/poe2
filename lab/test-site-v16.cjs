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
 assert.equal(data.meta.revision,'1.6');
 assert.equal(data.builds.flatMap(b=>b.variants).filter(v=>v.research).length,21);
 for(const width of [360,1280]){
  await page.setViewport({width,height:800});
  await page.goto('http://127.0.0.1:8080/');
  await page.waitForSelector('.step',{timeout:4500}).catch(()=>{throw Error(errors.join(','))});
  const result=await page.evaluate((builds)=>{
   const $=q=>document.querySelector(q),all=q=>Array.from(document.querySelectorAll(q));
   const click=q=>{if(!$(q))throw Error(q);$(q).click()};
   let n=0, over=[], research=0, quick=0;
   function verify(q,v){if(document.documentElement.scrollWidth>innerWidth||$(q).scrollWidth>$(q).clientWidth+2)over.push([v.id,q,innerWidth,$(q).scrollWidth])}
   for(const r of all('[data-route]')){r.click();if(!location.hash.includes(r.dataset.to||'campaign-start'))throw Error(r.dataset.to+' route')};click('[data-compare-mode="metrics"]');
   for(const a of all('[data-comparison-preset]'))click('[data-comparison-preset="'+a.dataset.comparisonPreset+'"]');
   for(const b of builds){
    click('.build-choice[data-select-build="'+b.id+'"]');
    if(all('.step').length!==10)throw Error('stage count');
    const selected=id=>new URLSearchParams(location.hash.slice(1)).get('profile')===id;
    const studies=b.variants.filter(v=>v.research);
    if(studies.length){
     click('.step:nth-child(9)');
     const quickIds=all('.research-picks [data-profile]').map(y=>y.dataset.profile);
     if(!quickIds.length)throw Error('missing shortcuts '+b.id);
     for(const id of quickIds){
      click('.research-picks [data-profile="'+id+'"]');
      if(!selected(id))throw Error('bad shortcut '+b.id+'/'+id);
      quick++;
     }
    }
    for(const v of [...b.campaignProfiles,...b.variants]){
     if(v.kind!=='campaign')click('.step:nth-child('+(v.step+1)+')');
     click('[data-profile="'+v.id+'"]');
     if(!location.hash.includes('profile='+v.id)||!$('.button-primary').href.endsWith(v.download)||!$('.stats-grid').textContent.includes(v.mainSkill))throw Error('selection '+b.id+v.id);
     if(!selected(v.id)||$('.detail-header .source-link').href!==b.guideUrl)throw Error('guide or profile '+b.id+'/'+v.id);
     if(!v.game.manual.every(s=>$('.howto').textContent.includes(s)))throw Error('manual meta '+v.id);
     verify('.detail-body',v); if(v.kind!=='campaign'&&!$('.kits[open] .profile-tab.is-active'))throw Error('closed variant '+v.id);
     for(const tab of ['skills','items','passives','rotation','review','tests','roadmap']){
      click('[data-content-tab="'+tab+'"]');verify('#content-panel',v);
      if(tab==='skills'&&!$('.skill-grid').textContent.includes(v.mainSkill))throw Error('wrong main');
      if(!$('.game-button').href.endsWith(v.game.file))throw Error('wrong .build');
      if(tab==='skills'){
       const cards=all('.skill-card');
       if(cards.length!==v.skills.length)throw Error('skills');
       for(const g of v.skills){
        const el=cards.find(x=>x.querySelector('.skill-title').textContent.trim()===g.name);
        if(!el||el.classList.contains('is-disabled')===g.enabled)throw Error('skill state '+v.id+'/'+g.name);
        const gems=Array.from(el.querySelectorAll('.support-chip'),x=>x.textContent.trim().replace(/^\d+ /,''));
        if(JSON.stringify(gems)!==JSON.stringify(g.supports))throw Error('supports '+v.id+'/'+g.name);
       }
      }
      if(tab==='tests'&&all('.study-choice').length!==studies.length)throw Error('studies '+b.id);
      if(tab==='tests'&&v.research){
       click('.study-choice[data-to="'+v.id+'"]');
       if(!selected(v.id)||!$('.research').textContent.includes(v.research.price)||$('.research a').href!==v.research.url)throw Error('study '+v.id);
       click('.research [data-route]');
       if(!selected(v.research.baseId))throw Error('baseline '+v.id);
       click('[data-content-tab="tests"]');
       click('.study-choice[data-to="'+v.id+'"]');
       research++;
      }
      if(tab==='items'&&all('.equipment').length!==v.items.length)throw Error('equipment');
      if(tab==='passives'&&!$('.tree-viewer'))throw Error('tree');
      if(tab==='rotation'&&!$('.turns').textContent.includes(v.actions[0]))throw Error('rotation');
      if(tab==='roadmap'&&!$('.main-gem'))throw Error('main gem');
     }
     click('[data-show-code]');if($('textarea').value!==v.code)throw Error('code');n++;
    }
   }
   return {n,research,quick,over:over.slice(0,4)};
  },data.builds);
  console.log(width,JSON.stringify(result));assert.equal(result.n,data.builds.reduce((n,b)=>n+b.variants.length+b.campaignProfiles.length,0));assert.equal(result.n,200);assert.equal(result.research,21);assert(!result.over.length);
 }
 await page.goto('http://127.0.0.1:8080/#build=MM-07B&profile=campaign-A2&tab=roadmap');await page.reload();await page.waitForSelector('[data-mark]');await page.click('[data-mark]');await page.reload();await page.waitForSelector('.step.done');assert(await page.$eval('[data-mark]',e=>e.checked));console.log('progress OK');
 for(const [bid,id] of [['MM-02A','ideal100-manual'],['MM-07B','cascade90'],['MM-06B','triple90'],['MM-01B','choir90']]){
   const v=data.builds.find(b=>b.id===bid).variants.find(v=>v.id===id);
   await page.goto('file:///repo/planner-v1.6.html#build='+bid+'&profile='+id+'&tab=skills');
   await page.reload();
   await page.waitForSelector('.skill-card',{timeout:6000});
   assert((await page.$eval('.profile-label',x=>x.textContent)).includes(v.buttons+' кноп'));
   await page.evaluate(()=>{window.saved=null;URL.createObjectURL=x=>{window.saved=x;return 'blob:test'};HTMLAnchorElement.prototype.click=()=>{};document.querySelector('[data-local-xml]').click()});
   await page.waitForFunction(()=>window.saved,{timeout:3000});
   assert.equal(await page.evaluate(()=>window.saved.text()),fs.readFileSync('/repo/dist/'+v.download,'utf8'));
   await page.evaluate(()=>{window.saved=null;document.querySelector('[data-game]').click()});
   await page.waitForFunction(()=>window.saved,{timeout:3000});
   assert.equal(await page.evaluate(()=>window.saved.text()),fs.readFileSync('/repo/dist/downloads/game/'+v.game.file,'utf8'));
   console.log('offline XML and .build OK',bid,id);
 }
 await page.goto('http://127.0.0.1:8080/#build=MM-07B&profile=focus-rage90&tab=roadmap');await page.waitForSelector('.step');
 assert(await page.$eval('.howto',el=>el.textContent.includes('Слабость')));
 assert(await page.$eval('.gem-chain',el=>el.textContent.includes('Свирепость III')));
 await page.click('[data-profile="focus-rapid90"]');
 assert(await page.$eval('.gem-chain',el=>el.textContent.includes('Быстрые атаки II')));
 await page.click('[data-content-tab="passives"]');assert(await page.$('.tree-node.gained'));console.log('focus & tree OK');
 console.log('errors',errors.slice(0,4));assert.equal(errors.length,0);await browser.close();server.close()
})().catch(e=>{console.error(e);process.exit(1)})
