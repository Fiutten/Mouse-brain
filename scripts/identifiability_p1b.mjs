// Frozen exploratory nonlinear pilot; node scripts/identifiability_p1b.mjs
function run() {
 const regimes=["direct","indirect","latent","direct_confounded","null"], conditions=[{name:"clean",stride:1,noise:0},{name:"noisy",stride:1,noise:.25},{name:"coarse",stride:2,noise:0}], reps=20, nTrain=64,nTest=64,T=128,burn=24,nInter=512,nTrials=8,nRef=20000,margin=.15;
 const X=0,M=1,Y=2,H=3,Q=4;
 function check(c,m){if(!c)throw Error(m)}
 function rng(seed,salt){let a=(seed^Math.imul(salt,0x9e3779b9))>>>0;a=Math.imul(a^(a>>>16),0x85ebca6b)>>>0;a=Math.imul(a^(a>>>13),0xc2b2ae35)>>>0;a=(a^(a>>>16))>>>0||1;let spare=null;function u(){a^=a<<13;a^=a>>>17;a^=a<<5;return ((a>>>0)+.5)/4294967296}return ()=>{if(spare!==null){let v=spare;spare=null;return v}let r=Math.sqrt(-2*Math.log(u())),t=2*Math.PI*u();spare=r*Math.sin(t);return r*Math.cos(t)}}
 function params(r){return {direct:r==="direct"?.85:r==="direct_confounded"?.55:0,indirect:r==="indirect"?.85:0,confound:["latent","direct_confounded"].includes(r)?.9:0}}
 function innovation(g){return [g()*.5,g()*.5,g()*.5,g()*.5,g()*.5]}
 function step(s,p,e){return [.25*s[X]+p.confound*Math.tanh(s[H])+e[X],.30*s[M]+p.indirect*Math.tanh(s[X])+e[M],.30*s[Y]+p.direct*Math.tanh(s[X])+p.indirect*Math.tanh(s[M])+p.confound*Math.tanh(s[Q])+e[Y],.45*s[H]+e[H],.20*s[Q]+.8*Math.tanh(s[H])+e[Q]]}
 function init(p,g){let s=[0,0,0,0,0];for(let i=0;i<burn;i++)s=step(s,p,innovation(g));return s}
 function observed(s,c,g){return c.noise===0?s.slice():s.map(v=>v+c.noise*g())}
 function obsData(p,c,g,n){return Array.from({length:n},()=>{let s=init(p,g),a=[observed(s,c,g)];for(let j=1;j<T+2;j++){for(let k=0;k<c.stride;k++)s=step(s,p,innovation(g));a.push(observed(s,c,g))}return a})}
 function trajectory(p,c,g,arm){let s=init(p,g);s[X]+=arm;let out=[];for(let i=1;i<=2*c.stride;i++){s=step(s,p,innovation(g));if(i%c.stride===0)out.push(s[Y]+(c.noise?c.noise*g():0))}return out}
 function contrasts(p,c,g){return Array.from({length:nInter},()=>{const out=[0,0];for(let arm=0;arm<2;arm++)for(let i=0;i<nTrials;i++){const y=trajectory(p,c,g,arm);for(let h=0;h<2;h++)out[h]+=(arm?1:-1)*y[h]/nTrials}return out})}
 function mean(a){return a.reduce((s,v)=>s+v,0)/a.length}
 function stat(a){const mu=mean(a);return {mu,se:Math.sqrt(a.reduce((s,v)=>s+(v-mu)**2,0)/(a.length-1)/a.length)}}
 function ref(p,c,g){const rows=[];for(let k=0;k<nRef;k++){let s=init(p,g),a=s.slice(),b=s.slice();a[X]+=1;const d=[];for(let t=1;t<=2*c.stride;t++){const e=innovation(g);a=step(a,p,e);b=step(b,p,e);if(t%c.stride===0)d.push(a[Y]-b[Y])}rows.push(d)}return [0,1].map(h=>stat(rows.map(r=>r[h])))}
 function features(s,p,model,shift=0){const v=s.slice(0,p);v[0]+=shift;return model==="linear"?[1,...v]:[1,...v,...v.map(Math.tanh)]}
 function solve(a,b){const n=b.length,w=a.map((r,i)=>[...r,b[i]]);for(let i=0;i<n;i++){let k=i;for(let j=i+1;j<n;j++)if(Math.abs(w[j][i])>Math.abs(w[k][i]))k=j;[w[i],w[k]]=[w[k],w[i]];const piv=w[i][i];check(Math.abs(piv)>1e-10,"singular");for(let j=i;j<=n;j++)w[i][j]/=piv;for(let k=0;k<n;k++)if(k!==i){const f=w[k][i];for(let j=i;j<=n;j++)w[k][j]-=f*w[i][j]}}return w.map(r=>r[n])}
 function fit(session,p,model){const d=1+p*(model==="linear"?1:2),xx=Array.from({length:d},()=>Array(d).fill(0)),xy=Array.from({length:2},()=>Array(d).fill(0));for(let t=0;t<T;t++){const x=features(session[t],p,model);for(let i=0;i<d;i++){for(let j=0;j<=i;j++)xx[i][j]+=x[i]*x[j];for(let h=0;h<2;h++)xy[h][i]+=x[i]*session[t+h+1][Y]}}for(let i=0;i<d;i++){for(let j=0;j<i;j++)xx[j][i]=xx[i][j];if(i>0)xx[i][i]+=.1}return xy.map(y=>solve(xx,y))}
 function dot(a,b){return a.reduce((s,v,i)=>s+v*b[i],0)}
 function evaluate(train,test,p,model){const records=train.map((s,i)=>{const a=fit(s,p,model),d=[0,0];let loss=0;for(let t=0;t<T;t++){const x=features(test[i][t],p,model),z=features(test[i][t],p,model,1);for(let h=0;h<2;h++){const pred=dot(a[h],x);loss+=(test[i][t+h+1][Y]-pred)**2/(2*T);d[h]+=(dot(a[h],z)-pred)/T}}return {loss,d}});return {loss:mean(records.map(r=>r.loss)),response:[0,1].map(h=>stat(records.map(r=>r.d[h])))}}
 function assess(f,e,truth){const pred=f.response.map(s=>s.mu),d=e.map((s,h)=>{const v=s.mu-pred[h],w=2.2962367715148795*Math.hypot(s.se,f.response[h].se);return [v-w,v+w]});const inside=d.every(v=>v[0]>=-margin&&v[1]<=margin),outside=d.some(v=>v[0]>margin||v[1]<-margin);check(!(inside&&outside),"status");const err=pred.map((v,h)=>Math.abs(v-truth[h].mu));const label=err.every((v,h)=>v+1.96*truth[h].se<=margin)?"compatible":err.some((v,h)=>v-1.96*truth[h].se>margin)?"incompatible":"ambiguous";return {loss:f.loss,pred,estimate:e.map(s=>s.mu),se_pred:f.response.map(s=>s.se),se_effect:e.map(s=>s.se),intervals:d,status:inside?"compatible":outside?"incompatible":"inconclusive",plugin:pred.every((v,h)=>Math.abs(e[h].mu-v)<=margin)?"compatible":"incompatible",reference:label,abs_error:err,rmse:Math.sqrt(mean(err.map(v=>v*v)))}}
 check(solve([[2,1],[1,3]],[5,7]).every((v,i)=>Math.abs(v-[1.6,1.8][i])<1e-12),"solve");
 const rows=[],references=[],comparisons=[];
 for(let ri=0;ri<regimes.length;ri++)for(let ci=0;ci<conditions.length;ci++){
  const regime=regimes[ri],condition=conditions[ci],p=params(regime),cell=ri*conditions.length+ci;
  const truth=ref(p,condition,rng(51000000+cell,9));references.push({regime,condition:condition.name,truth});
  if(["latent","null"].includes(regime))check(truth.every(t=>t.mu===0&&t.se===0),"zero structural effect");
  for(let i=0;i<reps;i++){const seed=50122026+1000*cell+i;
   const train=obsData(p,condition,rng(seed,1),nTrain),test=obsData(p,condition,rng(seed,2),nTest),inter=contrasts(p,condition,rng(seed,3)),e=[0,1].map(h=>stat(inter.map(x=>x[h])));
   for(const view of ["partial","full"]){const models=[];for(const model of ["linear","nonlinear"]){const f=evaluate(train,test,view==="partial"?3:5,model),a=assess(f,e,truth),row={seed,regime,condition:condition.name,view,model,...a};rows.push(row);models.push(row)}
    const [l,n]=models,better=l.loss<=n.loss?l:n,other=better===l?n:l;
    comparisons.push({seed,regime,condition:condition.name,view,prediction_winner:better.model,response_winner:l.rmse<=n.rmse?"linear":"nonlinear",prediction_winner_excess_response_rmse:better.rmse-Math.min(l.rmse,n.rmse),prediction_winner_wrong_while_other_correct:better.reference==="incompatible"&&other.reference==="compatible"});
   }
  }
 }
 check(rows.length===1200&&comparisons.length===600&&new Set(rows.map(r=>r.seed)).size===300,"design");
 const summaries=[];for(const regime of regimes)for(const condition of conditions)for(const view of ["partial","full"])for(const model of ["linear","nonlinear"]){const g=rows.filter(r=>r.regime===regime&&r.condition===condition.name&&r.view===view&&r.model===model);check(g.length===reps,"cell count");summaries.push({regime,condition:condition.name,view,model,n:g.length,reference_compatible:g.filter(r=>r.reference==="compatible").length,reference_incompatible:g.filter(r=>r.reference==="incompatible").length,reference_ambiguous:g.filter(r=>r.reference==="ambiguous").length,compatible:g.filter(r=>r.status==="compatible").length,incompatible:g.filter(r=>r.status==="incompatible").length,inconclusive:g.filter(r=>r.status==="inconclusive").length,wrong_support:g.filter(r=>r.status==="compatible"&&r.reference==="incompatible").length,wrong_rejection:g.filter(r=>r.status==="incompatible"&&r.reference==="compatible").length,plugin_wrong_support:g.filter(r=>r.plugin==="compatible"&&r.reference==="incompatible").length,plugin_wrong_rejection:g.filter(r=>r.plugin==="incompatible"&&r.reference==="compatible").length,mean_loss:mean(g.map(r=>r.loss)),mean_response_rmse:mean(g.map(r=>r.rmse))})}
 return {protocol_commit:"b87d97d77eb148c557a0559a8b36987613dfa17e",design:{regimes,conditions,reps,nTrain,nTest,T,burn,nInter,nTrials,nRef,margin},references,summaries,comparisons,rows}
}
console.log(JSON.stringify(run(), null, 2));
