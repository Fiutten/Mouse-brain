// Frozen P2 precision follow-up. Run: node scripts/identifiability_p2.mjs > p2.json
function run() {
  const regimes=["direct","indirect","latent","direct_confounded","reverse","null"];
  const ns=[256,1024], reps=80, nTrain=96, nTest=24, transitions=192, burn=16, nTrials=16, margin=.15;
  const X=0,M=1,Y=2,H=3,Q=4;
  function check(c,m){if(!c)throw Error(m);}
  function rng(seed,salt){
    let a=(seed^Math.imul(salt,0x9e3779b9))>>>0;
    a=Math.imul(a^(a>>>16),0x85ebca6b)>>>0;
    a=Math.imul(a^(a>>>13),0xc2b2ae35)>>>0;
    a=(a^(a>>>16))>>>0||1;
    let spare=null;
    function uniform(){a^=a<<13;a^=a>>>17;a^=a<<5;return ((a>>>0)+.5)/4294967296;}
    return function(){if(spare!==null){const v=spare;spare=null;return v;}
      const r=Math.sqrt(-2*Math.log(uniform())),t=2*Math.PI*uniform();
      spare=r*Math.sin(t);return r*Math.cos(t);};
  }
  function matrix(regime){
    const a=Array.from({length:5},()=>Array(5).fill(0));
    [.25,.30,.30,.45,.20].forEach((v,i)=>a[i][i]=v);a[Q][H]=.70;
    if(regime==="direct")a[Y][X]=.50;
    if(regime==="indirect"){a[M][X]=.55;a[Y][M]=.55;}
    if(regime==="latent"||regime==="direct_confounded"){a[X][H]=.70;a[Y][Q]=.80;}
    if(regime==="direct_confounded")a[Y][X]=.35;
    if(regime==="reverse")a[X][Y]=.50;
    return a;
  }
  function impulse(a){return [a[Y][X],a[Y].reduce((s,v,k)=>s+v*a[k][X],0)];}
  function step(a,s,normal){
    const out=Array(5);
    for(let i=0;i<5;i++){let v=normal();for(let j=0;j<5;j++)v+=a[i][j]*s[j];out[i]=v;}
    return out;
  }
  function start(a,normal){
    let s=Array(5).fill(0);for(let t=0;t<burn;t++)s=step(a,s,normal);return s;
  }
  function dataset(a,normal,n){
    return Array.from({length:n},()=>{let s=start(a,normal);const rows=[];
      for(let t=0;t<transitions;t++){const next=step(a,s,normal);rows.push([s,next]);s=next;}return rows;});
  }
  function project(data,p){return data.map(session=>session.map(([x,y])=>[x.slice(0,p),y.slice(0,p)]));}
  function perturbExplicit(a,normal,n){
    return Array.from({length:n},()=>{
      const diff=[0,0];
      for(const arm of [0,1])for(let t=0;t<nTrials;t++){
        const s=start(a,normal);s[X]+=arm;const s1=step(a,s,normal),s2=step(a,s1,normal);
        const sign=arm?1:-1;diff[0]+=sign*s1[Y]/nTrials;diff[1]+=sign*s2[Y]/nTrials;
      }
      return diff;
    });
  }
  // Exact finite-burn Gaussian contrast law. Truth is confined to simulation.
  function contrastLaw(a){
    function propagate(c){
      return Array.from({length:5},(_,i)=>Array.from({length:5},(_,j)=>{
        let v=i===j?1:0;for(let k=0;k<5;k++)for(let l=0;l<5;l++)v+=a[i][k]*c[k][l]*a[j][l];return v;
      }));
    }
    let c=Array.from({length:5},()=>Array(5).fill(0));
    for(let i=0;i<burn;i++)c=propagate(c);
    const c1=propagate(c),c2=propagate(c1);
    const cross=c1[Y].reduce((z,v,k)=>z+v*a[Y][k],0);
    const f=2/nTrials;
    const cov=[[f*c1[Y][Y],f*cross],[f*cross,f*c2[Y][Y]]];
    const l00=Math.sqrt(cov[0][0]),l10=cov[1][0]/l00,l11=Math.sqrt(cov[1][1]-l10*l10);
    check(Number.isFinite(l11)&&l11>0,"contrast covariance");
    return {mu:impulse(a),cov,l00,l10,l11};
  }
  function perturb(law,normal,n){
    return Array.from({length:n},()=>{const z0=normal(),z1=normal();return [law.mu[0]+law.l00*z0,law.mu[1]+law.l10*z0+law.l11*z1];});
  }
  function mean(xs){return xs.reduce((a,x)=>a+x,0)/xs.length;}
  function stats(xs){
    const mu=mean(xs),se=Math.sqrt(xs.reduce((a,x)=>a+(x-mu)**2,0)/(xs.length-1)/xs.length);
    check(xs.length>1&&Number.isFinite(se),"invalid sample");return {mu,se,n:xs.length};
  }
  function crit(n,simultaneous=false){
    const c=(simultaneous?{24:2.3978750646571103,96:2.2774827625343956,256:2.2547155186170786,1024:2.244707006352136}:{24:2.0686576104190486,96:1.9852510035054978,256:1.9693105698498752,1024:1.962285619647268})[n];
    check(c!==undefined,"unexpected sample size");return c;
  }
  function ci(s,simultaneous=false){const d=crit(s.n,simultaneous)*s.se;return [s.mu-d,s.mu+d];}
  function solve(a,b){
    const n=b.length,w=a.map((r,i)=>[...r,b[i]]);
    for(let i=0;i<n;i++){
      let k=i;for(let j=i+1;j<n;j++)if(Math.abs(w[j][i])>Math.abs(w[k][i]))k=j;
      [w[i],w[k]]=[w[k],w[i]];
      const pivot=w[i][i];check(Math.abs(pivot)>1e-10,"singular OLS");
      for(let j=i;j<=n;j++)w[i][j]/=pivot;
      for(let k=0;k<n;k++)if(k!==i){const f=w[k][i];for(let j=i;j<=n;j++)w[k][j]-=f*w[i][j];}
    }
    return w.map(r=>r[n]);
  }
  function fitSession(rows){
    const p=rows[0][0].length, mx=Array(p).fill(0), my=Array(p).fill(0);
    for(const [x,y] of rows)for(let k=0;k<p;k++){mx[k]+=x[k]/rows.length;my[k]+=y[k]/rows.length;}
    const xx=Array.from({length:p},()=>Array(p).fill(0)), xy=Array.from({length:p},()=>Array(p).fill(0));
    for(const [x,y] of rows)for(let i=0;i<p;i++)for(let j=0;j<p;j++){
      xx[i][j]+=(x[i]-mx[i])*(x[j]-mx[j]);
      xy[i][j]+=(x[i]-mx[i])*(y[j]-my[j]);
    }
    const a=Array.from({length:p},(_,target)=>solve(xx,xy.map(r=>r[target])));
    const intercept=a.map((row,i)=>my[i]-row.reduce((s,v,j)=>s+v*mx[j],0));
    const keep=Array.from({length:p-1},(_,i)=>i+1);
    const restrictedY=[0,...solve(keep.map(i=>keep.map(j=>xx[i][j])),keep.map(i=>xy[i][Y]))];
    const ar=a.map((r,i)=>i===Y?restrictedY:r.slice()), ir=intercept.slice();
    ir[Y]=my[Y]-restrictedY.reduce((s,v,j)=>s+v*mx[j],0);
    return {full:{a,intercept},restricted:{a:ar,intercept:ir}};
  }
  function fit(data){
    const fits=data.map(fitSession),p=data[0][0][0].length;
    function aggregate(key){
      const models=fits.map(f=>f[key]),ips=models.map(m=>impulse(m.a));
      return {a:Array.from({length:p},(_,i)=>Array.from({length:p},(_,j)=>mean(models.map(m=>m.a[i][j])))),
        intercept:Array.from({length:p},(_,i)=>mean(models.map(m=>m.intercept[i]))),
        impulse:[0,1].map(h=>stats(ips.map(v=>v[h])))};
    }
    return {full:aggregate("full"),restricted:aggregate("restricted")};
  }
  function observational(candidate,test){
    function mse(model,session){
      return mean(session.map(([x,y])=>{
        const predicted=model.intercept[Y]+model.a[Y].reduce((s,v,j)=>s+v*x[j],0);return (y[Y]-predicted)**2;
      }));
    }
    const f=test.map(s=>mse(candidate.full,s)),r=test.map(s=>mse(candidate.restricted,s));
    const gain=stats(r.map((v,i)=>v-f[i]));
    return {full_mse:mean(f),restricted_mse:mean(r),gain:gain.mu,gain_ci:ci(gain),
      conditional_lag:ci(candidate.full.impulse[0])[0]>0,
      predictive_gain:ci(gain)[0]>0&&candidate.full.impulse[0].mu>0};
  }
  function interventionAssessment(candidate,contrasts){
    const effects=[0,1].map(h=>stats(contrasts.map(v=>v[h]))), intervals=effects.map(s=>ci(s,true));
    function compare(model){
      const predicted=model.impulse.map(s=>s.mu);
      const differences=effects.map((e,h)=>{
        const pred=model.impulse[h],d=e.mu-pred.mu;
        const half=Math.max(crit(e.n,true),crit(pred.n,true))*Math.hypot(e.se,pred.se);
        return [d-half,d+half];
      });
      const inside=differences.every(d=>d[0]>=-margin&&d[1]<=margin);
      const outside=differences.some(d=>d[0]>margin||d[1]<-margin);
      check(!(inside&&outside),"contradictory status");
      return {predicted,differences,status:inside?"compatible":outside?"incompatible":"inconclusive"};
    }
    const full=compare(candidate.full),restricted=compare(candidate.restricted);
    return {effect:effects.map(s=>s.mu),ci:intervals,positive_h1:intervals[0][0]>0,positive_h2:intervals[1][0]>0,
      full,restricted,direct_support:intervals[0][0]>0&&full.status==="compatible"};
  }
  function wilson(k,n){
    const z=1.959963984540054,p=k/n,den=1+z*z/n,mid=(p+z*z/(2*n))/den,d=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;
    return {k,n,rate:p,ci:[Math.max(0,mid-d),Math.min(1,mid+d)]};
  }
  const expected={direct:[.5,.275],indirect:[0,.3025],latent:[0,0],direct_confounded:[.35,.1925],reverse:[0,0],null:[0,0]};
  for(const r of regimes)check(impulse(matrix(r)).every((v,h)=>Math.abs(v-expected[r][h])<1e-12),"impulse ground truth");
  check(solve([[2,1],[1,3]],[5,7]).every((v,i)=>Math.abs(v-[1.6,1.8][i])<1e-12),"OLS sanity");
  const zeroLaw=contrastLaw(Array.from({length:5},()=>Array(5).fill(0)));
  check(zeroLaw.cov[0][0]===2/nTrials&&zeroLaw.cov[1][1]===2/nTrials&&zeroLaw.cov[0][1]===0,"zero covariance check");
  const validationA=matrix("direct_confounded"), validationLaw=contrastLaw(validationA);
  const explicit=perturbExplicit(validationA,rng(40999999,11),2000);
  const explicitMean=[0,1].map(h=>mean(explicit.map(r=>r[h])));
  const explicitCov=[0,1].map(h=>[0,1].map(k=>explicit.reduce((v,r)=>v+(r[h]-explicitMean[h])*(r[k]-explicitMean[k]),0)/(explicit.length-1)));
  const lawCheck={n:explicit.length,analytic_mean:validationLaw.mu,analytic_covariance:validationLaw.cov,explicit_mean:explicitMean,explicit_covariance:explicitCov};
  const rows=[],cells=[];
  for(const regime of regimes)for(const n of ns){
    const cell=regimes.indexOf(regime)*ns.length+ns.indexOf(n),a=matrix(regime),truth=impulse(a),law=contrastLaw(a);
    const byView={partial:[],full:[]};
    for(let i=0;i<reps;i++){
      const seed=40122026+1000*cell+i;
      const train=dataset(a,rng(seed,1),nTrain),test=dataset(a,rng(seed,2),nTest),inter=perturb(law,rng(seed,3),n);
      for(const view of ["partial","full"]){
        const p=view==="partial"?3:5;
        const projectedTrain=project(train,p),projectedTest=project(test,p);
        check(projectedTrain[0][0][0].length===p&&projectedTest[0][0][0].length===p,"view dimension");
        const candidate=fit(projectedTrain);
        check(candidate.restricted.a[Y][X]===0,"restricted edge");
        const obs=observational(candidate,projectedTest),iv=interventionAssessment(candidate,inter);
        const response_error=iv.full.predicted.map((v,h)=>Math.abs(v-truth[h]));
        const row={seed,regime,n,view,truth,obs,iv,response_error,true_response_within_margin:response_error.every(e=>e<=margin)};
        byView[view].push(row);rows.push(row);
      }
    }
    for(const view of ["partial","full"]){
      const g=byView[view],rate=fn=>wilson(g.filter(fn).length,reps);
      const statuses=key=>Object.fromEntries(["compatible","incompatible","inconclusive"].map(s=>[s,rate(r=>r.iv[key].status===s)]));
      cells.push({regime,n,view,truth,conditional_lag:rate(r=>r.obs.conditional_lag),predictive_gain:rate(r=>r.obs.predictive_gain),
        positive_h1:rate(r=>r.iv.positive_h1),positive_h2:rate(r=>r.iv.positive_h2),direct_support:rate(r=>r.iv.direct_support),
        simultaneous_coverage:rate(r=>r.iv.ci.every((c,h)=>c[0]<=truth[h]&&c[1]>=truth[h])),
        full:statuses("full"),restricted:statuses("restricted"),
        mean_effect:[0,1].map(h=>mean(g.map(r=>r.iv.effect[h]))),
        mean_full_response:[0,1].map(h=>mean(g.map(r=>r.iv.full.predicted[h]))),
        mean_restricted_response:[0,1].map(h=>mean(g.map(r=>r.iv.restricted.predicted[h]))),
        mean_mse_gain:mean(g.map(r=>r.obs.gain)),true_response_within_margin:rate(r=>r.true_response_within_margin),supported_wrong_response:rate(r=>r.iv.direct_support&&!r.true_response_within_margin)});
    }
  }
  check(rows.length===1920,"row count");
  check(new Set(rows.map(r=>r.seed)).size===960,"paired seed count");
  for(let i=0;i<rows.length;i+=2){
    check(rows[i].seed===rows[i+1].seed&&JSON.stringify(rows[i].iv.effect)===JSON.stringify(rows[i+1].iv.effect),"paired intervention invariant");
  }
  for(const c of cells)for(const k of ["full","restricted"])
    check(Object.values(c[k]).reduce((s,v)=>s+v.k,0)===reps,"status count");
  const gates=[];
  for(const c of cells.filter(c=>c.n===1024)){
    if(c.view==="full"&&["direct","direct_confounded"].includes(c.regime))
      gates.push({regime:c.regime,view:c.view,criterion:"support >= .8 and lower CI >= .7",pass:c.direct_support.rate>=.8&&c.direct_support.ci[0]>=.7});
    if(!["direct","direct_confounded"].includes(c.regime))
      gates.push({regime:c.regime,view:c.view,criterion:"support upper CI <= .05",pass:c.direct_support.ci[1]<=.05});
    if(c.view==="partial"&&c.regime==="latent")
      gates.push({regime:c.regime,view:c.view,criterion:"incompatible >= .8",pass:c.full.incompatible.rate>=.8});
    if(c.view==="partial"&&c.regime==="direct_confounded")
      gates.push({regime:c.regime,view:c.view,criterion:"support <= .05",pass:c.direct_support.rate<=.05});
  }
  return {protocol:"docs/IDENTIFIABILITY_P2_PROTOCOL_20261201.md",protocol_commit:"3451d5033a12d7c3b7b6d61baffa28549b1bf35b",lawCheck,gates,decision:gates.every(g=>g.pass)?"GO_SIMULATION_ONLY":"NO_GO",
    design:{regimes,ns,reps,nTrain,nTest,transitions,burn,nTrials,margin},checks:"passed",cells,rows};
}
console.log(JSON.stringify(run(), null, 2));
