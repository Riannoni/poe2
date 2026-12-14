// Node >=18, run node calc/damage.mjs from any directory. No dependencies.
import fs from 'node:fs';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const snapshot=read('../data/pob-v0.26.0-extract.json');
const trees=Object.fromEntries(['MM-01','MM-02','MM-03'].map(id=>[id,read('../trees/'+id+'.json')]));
const {profiles,scenarios}=read('./scenarios.json');
function compute(snapshot,trees,profiles,scenarios){
 const result=[];
 const pct=(s,pat)=>{let m=s.match(pat);return m?+m[1]:0};
 const clean=s=>s.replace(/\[([^|\]]+)\|([^\]]+)\]/g,"$2").replace(/\[([^\]]+)\]/g,"$1");
 function aggregate(tree,p,sword,sc){let a={attack:0,phys:0,chaos:0,light:0,elem:0,attackSpeed:0,skillSpeed:0,lightSpeed:0,critBonus:0,shade:0,extraChaos:0,extraLight:0,extraLightFromElem:0,penetration:0,eff:0,es:0,acc:0};for(const n of tree.order.slice(0,p.points)){for(const raw of n.stats){const s=clean(raw);
 a.attack+=pct(s,/^(\d+)% increased Attack Damage$/);
 a.attack+=pct(s,sword?/^(\d+)% increased Damage with Swords?$/:/^(\d+)% increased Damage with Daggers?$/);
 a.attack+=pct(s,/^(\d+)% increased Damage$/);
 a.attack+=pct(s,/^(\d+)% increased Damage if you've dealt a Critical Hit in the past 8 seconds$/)*sc.crashing;
 a.attack+=pct(s,/^(\d+)% increased Damage with Hits against Blinded Enemies$/)*sc.blind;
 a.phys+=pct(s,/^(\d+)% increased Physical Damage$/);
 a.chaos+=pct(s,/^(\d+)% increased Chaos Damage$/);
 a.light+=pct(s,/^(\d+)% increased Lightning Damage$/);
 a.elem+=pct(s,/^(\d+)% increased Elemental Damage(?: with Attacks)?$/);
 a.attackSpeed+=pct(s,/^(\d+)% increased Attack Speed$/);
 if(!sword)a.attackSpeed+=pct(s,/^(\d+)% increased Attack Speed while Dual Wielding$/);
 a.skillSpeed+=pct(s,/^(\d+)% increased Skill Speed$/);
 a.lightSpeed+=pct(s,/^(\d+)% increased Attack and Cast Speed with (?:Lightning|Elemental) Skills$/);
 a.critBonus+=pct(s,/^(\d+)% increased Critical Damage Bonus$/);
 if(!sword)a.critBonus+=pct(s,/^(\d+)% increased Critical Damage Bonus with Daggers?$/);
 a.shade+=pct(s,/^(\d+)% increased damage with Shades$/i);
 a.extraChaos+=pct(s,/^Gain (\d+)% of Physical Damage as extra Chaos Damage$/i);
 a.extraLight+=pct(s,/^Gain (\d+)% of (?:Physical )?Damage as extra Lightning Damage$/i);
 a.extraLightFromElem+=pct(s,/^Gain (\d+)% of Elemental Damage as Extra Lightning Damage$/i);
 a.penetration+=pct(s,/^Damage Penetrates (\d+)% (?:of Enemy Elemental Resistances|Lightning Resistance)$/);
 a.eff+=pct(s,/^(\d+)% increased (?:Mana )?Cost Efficiency$/);
 a.es+=pct(s,/^(\d+)% increased maximum Energy Shield$/);
 a.acc+=pct(s,/^(\d+)% increased Accuracy Rating$/);
 }}
 return a}
 function weapon(name,aff){const b=Object.values(snapshot.weaponBases).find(x=>x.name===name);if(!b)throw Error(name);const w=b.weapon;return {name,physical:((w.PhysicalMin+w.PhysicalMax)/2+aff.flat)*(1+aff.phys/100),aps:w.AttackRateBase*(1+aff.as/100),crit:w.CritChanceBase/100*(1+aff.crit/100),req:b.req}}
 const L=(id,g)=>{const a=snapshot.skills[id]?.levels[g];if(!a)throw Error("missing "+id+" "+g);return a};
 const base=(id,g)=>L(id,g).baseMultiplier??1;
 const setBase=(id,label,g)=>snapshot.skills[id].sets.find(x=>x.label===label)?.levels[g]?.baseMultiplier??base(id,g);
 const cost=(id,g)=>L(id,g).Mana??0;
 for(const p of profiles)for(const sc of scenarios)for(const id of ["MM-01","MM-02","MM-03"]){let sword=id==="MM-03",lich=id==="MM-01",g=p.gem,a=aggregate(trees[id],p,sword,sc),w=weapon(sword?p.sword:p.dagger,sword?p.swordAffix:p.dagAffix);
 const chrono=!lich&&p.trials>=1?34.5:0; // 4% small + midpoint 30.5% increased skill speed; linear approximation.
 const conduit=lich&&p.trials>=3?.30*sc.conduitUptime:0;
 const crit=Math.min(1,w.crit);
 const critMulti=2+(a.critBonus+p.extraCritBonus)/100;
 const expected=p.accuracy*(1+crit*(critMulti-1));
 const all=(a.attack+p.extraAttack)/100;
 const speed=1+(a.attackSpeed+a.skillSpeed+p.extraSpeed+chrono)/100;
 const lightSpeed=speed+a.lightSpeed/100;
 const chaosFrac=a.extraChaos/100+conduit;
 const swordLightFrac=a.extraLight/100;
 const physReduction=.25,chaosRes=.25,lightRes=.40;
 const pen=Math.min(lightRes,a.penetration/100); // penetration not below zero for this model
 function hit(coef,{hands=1,penalty=1,conv=0,shade=false,more=1,elemMore=1}={}){
 let raw=w.physical*coef*hands*penalty;
 let generic=all+(shade?a.shade/100:0);
 let physical=raw*(1-conv)*(1+generic+a.phys/100)*(1-physReduction);
 let chaos=raw*chaosFrac*(1+generic+a.chaos/100)*(1-chaosRes);
 let lightning=raw*(conv+swordLightFrac+conv*a.extraLightFromElem/100)*(1+generic+(a.light+a.elem)/100)*(1-lightRes+pen)*elemMore;
 const shock=sword?1+sc.shock:1;
 return {physical:physical*expected*more*shock,chaos:chaos*expected*more*shock,lightning:lightning*expected*more*shock,total:(physical+chaos+lightning)*expected*more*shock}
 }
 const eff=1+a.eff/100;
 let events=[],time=0,mana=0,directDps=0;
 function add(name,h,count=1){events.push({name,count,damage:h.total*count,physical:h.physical*count,chaos:h.chaos*count,lightning:h.lightning*count})}
 if(!sword){
 const b=base("BladeOfNightPlayer",g),e=base("ShadowExtractionPlayer",g),sa=base("ShadowAssaultPlayer",g),back=base("ShadowExtractionBackstabPlayer",g),dash=base("ShadowAssaultShadeStabPlayer",g);
 const btime=1/(w.aps*(speed+.15)*.8*1.3); // Rapid Attacks I
 const etime=1/(w.aps*speed*.55);
 const satime=3/(w.aps*speed*1.1); // explicit three attack-time hypothesis
 const bh=hit(b,{more:1+sc.close});
 directDps=bh.total/btime;
 add("Blade of Night",bh,1);
 add("Shadow Extraction",hit(e),sc.extractionHits);
 add("Shadow Assault (ordinary coefficient only)",hit(sa),sc.assaultHands);
 add("Backstab",hit(back,{hands:2,penalty:.65*sc.shadeFactor,shade:true}),sc.backstab);
 add("Shade Dash",hit(dash,{hands:2,penalty:sc.shadeFactor,shade:true}),sc.shadeDash);
 time=btime+etime+satime+sc.overhead;
 mana=(cost("BladeOfNightPlayer",g)*1.2+cost("ShadowExtractionPlayer",g)*.7+cost("ShadowAssaultPlayer",g)*3)/eff;
 }else{
 const charged=base("ChargedSlashPlayer",g),earth=base("EarthrendPlayer",g),erupt=base("TriggeredBladePillarPlayer",g),bolt=setBase("TriggeredBladePillarPlayer","Charged Blades",g);
 const ctime=1/(w.aps*(lightSpeed+.15)*1.15); // Rapid Attacks, base stat set +15% more attack speed
 const etime=1/(w.aps*speed*1.1);
 const ch=hit(charged,{conv:.75,elemMore:1.2}); // Elemental Armament I only charged slash
 directDps=ch.total/ctime;
 add("Charged Slash",ch,4);
 add("Earthrend",hit(earth),1);
 add("Buried Blade eruption",hit(erupt),sc.eruption);
 add("Charged blade pulses",hit(bolt,{conv:1}),sc.boltHits);
 time=4*ctime+etime+sc.overhead;
 mana=(4*cost("ChargedSlashPlayer",g)*1.2+cost("EarthrendPlayer",g)*.7)/eff;
 }
 const sum=events.reduce((a,e)=>a+e.damage,0);
 const totalMana=mana/time+(lich&&p.trials>=3?.05*p.mana:0);
 const regenSoulless=lich&&p.trials>=2?.06*p.life:null;
 result.push({build:id,profile:p.name,scenario:sc.name,level:p.level,points:p.points,gem:g,weapon:w,treeStats:a,assumptions:{chronoSkillSpeed:chrono,conduit,crit,critMulti,accuracy:p.accuracy},directDps,cycleDamage:sum,cycleSeconds:time,sustainedDps:sum/time,manaPerSecond:totalMana,soullessBaseRegen:regenSoulless,events});
 }
 return result;
}
const result=compute(snapshot,trees,profiles,scenarios);
if(result.length!==profiles.length*scenarios.length*3||result.some(r=>!Number.isFinite(r.sustainedDps)||r.sustainedDps<=0))throw Error('invalid results');
console.log(JSON.stringify(result,null,2));
