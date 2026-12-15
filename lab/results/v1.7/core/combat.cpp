// g++ -O3 -std=c++17 combat.cpp -o combat
// Simulation counts damage in contact. Mana trace is an independent stress test.
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <iomanip>
#include <random>
#include <vector>
#include <string>
using namespace std;
struct State {double dmg,p,wetChance,speed,rain,arc,ember;};
struct Event {double t; int index;};
constexpr double inf=1e6;
constexpr int N=25000;
State states[2][7][2];
struct Scene {string name;int contact;bool move,lock,bonus,reset;};
int main(){
 cout<<"tag,scene,n,attacks,main,extra,total,se,casts,firstP50,firstP95,hitP50,castBy5,hitBy5,noCast,noHit,early2,early5,riskMana,riskHalf\n";
 cout<<fixed<<setprecision(3);
 string tag;
 int count;
 int hands;
 double rain,ember,shocktime,cost,avail,regen,extra,burst,tap,hitcost;
 while(cin>>tag>>count>>hands>>rain>>ember>>shocktime>>cost>>avail>>regen>>extra>>burst>>tap>>hitcost){
 for(auto& a:states)for(auto& b:a)for(auto& x:b)if(!(cin>>x.dmg>>x.p>>x.wetChance>>x.speed>>x.rain>>x.arc>>x.ember))return 2;
 for(auto scene:vector<Scene>{{"still",4,0,0,1,0},{"move",4,1,0,1,0},{"short",3,1,0,1,0},{"lock",4,0,1,1,0},{"cold",4,0,0,0,0},{"hold",5,0,0,1,0},{"reset",4,1,0,1,1},{"single",4,0,0,1,0},{"bank",4,0,0,1,0}}){
  if(hands==1 && (scene.name=="single" || scene.name=="bank"))continue;
  int w=scene.contact;
  vector<Event> hits;
  double prev=-100;
  int r=0;
  for(int start=0;start<30;start+=(w==5?30:5)){
   double t=start;
   if(scene.reset){r=0;prev=-100;}
   while((t+=1/states[0][r][0].speed)<=(w==5?30:start+w)+1e-8){
    hits.push_back({t,r});
    if(t-prev>=.5-1e-8){r=min(6,r+1);prev=t;}
   }
  }
  hits.push_back({30,-1});
  mt19937 gen(73154);
  vector<double> fires,firsts;
  int early=0,damaged=0,uses=0,fail=0,half=0;
  double total=0,square=0,main=0,add=0,early2=0,early5=0;
  double step=scene.move?2.10:.70;
  auto inside=[&](double t){return w==5||fmod(t,5.)<w;};
  for(int iter=0;iter<N;iter++){
   int charge=0,idx=0;
   double sum=0,first=inf,fire=inf,wet=0,end=0,next=inf,release=inf,hot=0,shock=0;
   double mana=avail-burst+hitcost,low=mana,prior=0;
   bool unsafe=false,weak=false;
   auto score=[&](double dmg,double t){sum+=dmg;if(t<=2)early2+=dmg;if(t<=5)early5+=dmg;};
   for(auto [t,i]:hits){
    if(scene.reset&&i>=0&&(int)(t/5)>(int)(prior/5)){
     charge=0;wet=0;hot=0;shock=0;end=0;next=inf;release=inf;
    }
    while(next<=min(t,end)){
     if(inside(next)){
      double d=states[next<hot][idx==6?6:0][next<shock].rain;
      if(d>0){score(d,next);add+=d;fire=min(fire,next);}
     }
     next+=step;
    }
    if(release<=t){
     if(inside(release)){
      double d=states[release<hot][idx==6?6:0][release<shock].ember;
      score(d,release);add+=d;fire=min(fire,release);
     }
     release=inf;
    }
    if(i<0)break;
    idx=i;
    const auto& x=states[t<hot][i][t<shock];
    score(x.dmg,t);main+=x.dmg;
    double m=hitcost;
    double chance=t<wet?x.wetChance:x.p;
    int success=0;
    for(int h=0;h<hands;h++)success+=gen()*(1./4294967296.)<chance;
    if(success&&(!scene.lock||t>=shock)){
     shock=t+shocktime;
     charge+=scene.name=="single"||scene.lock?1:success;
     if(count&&charge>=count){
      charge=scene.name=="bank"?charge-count:0;first=min(first,t);uses++;m+=cost;
      if(states[t<hot][i==6?6:0][1].arc>0){
       double d=states[t<hot][i==6?6:0][1].arc;
       score(d,t);add+=d;fire=min(fire,t);
      }
      if(rain>0){end=scene.move?min(t+rain,5*floor(t/5)+w):t+rain;wet=end+2;next=t+step;}
      if(ember>0)release=t+ember;
      if(scene.bonus)hot=t+4;
     }
    }
    // Utility burst at t=0 and additional flat drain thereafter, even out of contact.
    mana=min(avail,mana+(regen-extra)*(t-prior))-m;
    low=min(avail,low+(.5*regen-extra)*(t-prior))-m;
    if(mana<=.35*avail)unsafe=true;
    if(low<=.35*avail)weak=true;
    prior=t;
   }
   if(first<inf)firsts.push_back(first);
   if(fire<inf)fires.push_back(fire);
   early+=first<=5;damaged+=fire<=5;fail+=unsafe;half+=weak;
   total+=sum/30.;square+=sum*sum/900.;
  }
  auto pct=[](double n){return n*100/N;};
  auto q=[](vector<double>& v,double p){if(v.empty())return -1.;sort(v.begin(),v.end());return v[ceil(v.size()*p)-1];};
  double se=sqrt(max(0.,(square-total*total/N)/(N-1)/N));
  cout<<tag<<","<<scene.name<<","<<N<<","<<hits.size()-1<<","<<main/N/30<<","<<add/N/30<<","<<total/N<<","<<se<<","<<double(uses)/N<<","<<q(firsts,.5)<<","<<q(firsts,.95)<<","<<q(fires,.5)<<","<<pct(early)<<","<<pct(damaged)<<","<<pct(N-firsts.size())<<","<<pct(N-fires.size())<<","<<early2/N/2<<","<<early5/N/5<<","<<pct(fail)<<","<<pct(half)<<"\n";
 }
 }
}
