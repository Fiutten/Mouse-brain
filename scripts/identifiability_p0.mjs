// Standalone, dependency-free exploratory P0 pilot. Run: node scripts/identifiability_p0.mjs > p0.json
function run() {
  const B=[0.15,0.35,0.60], N=[8,24,64], R=100, rho=0.6, margin=0.15;
  const nTrain=24, nTest=24, nTrials=32;
  function check(condition,message){if(!condition)throw Error(message);}
  function rng(seed,salt) {
    let a=(seed ^ Math.imul(salt,0x9e3779b9))>>>0;
    a=Math.imul(a^(a>>>16),0x85ebca6b)>>>0;
    a=Math.imul(a^(a>>>13),0xc2b2ae35)>>>0;
    a=(a^(a>>>16))>>>0 || 1;
    return function(){a^=a<<13;a^=a>>>17;a^=a<<5;return ((a>>>0)+0.5)/4294967296;};
  }
  function normal(random){return Math.sqrt(-2*Math.log(random()))*Math.cos(2*Math.PI*random());}
  function pair(random,b,world,shift=0) {
    if(world==="direct"){
      const x=normal(random)+shift;
      return [x,b*x+normal(random)];
    }
    check(world==="latent","unknown world");
    const residual=1-b*b*(1-rho)/rho;
    check(residual>0,"invalid latent residual");
    const h=Math.sqrt(rho)*normal(random);
    return [h+Math.sqrt(1-rho)*normal(random)+shift,b/rho*h+Math.sqrt(residual)*normal(random)];
  }
  function sessions(random,b,n,world="direct",shift=0){
    return Array.from({length:n},()=>Array.from({length:nTrials},()=>pair(random,b,world,shift)));
  }
  function mean(xs){return xs.reduce((a,x)=>a+x,0)/xs.length;}
  function moments(xs){
    const m=mean(xs), se=Math.sqrt(xs.reduce((a,x)=>a+(x-m)**2,0)/(xs.length-1)/xs.length);
    check(xs.length>1&&Number.isFinite(se),"invalid sample");
    return {mean:m,se,n:xs.length};
  }
  function critical(n){const c={8:2.364624251,24:2.068657610,64:1.998340543}[n];check(c!==undefined,"unexpected sample size");return c;}
  function interval(m){const d=critical(m.n)*m.se;return [m.mean-d,m.mean+d];}
  function regression(session){
    const mx=mean(session.map(p=>p[0])),my=mean(session.map(p=>p[1]));
    const denominator=session.reduce((a,p)=>a+(p[0]-mx)**2,0);
    check(denominator>0,"degenerate training");
    const slope=session.reduce((a,p)=>a+(p[0]-mx)*(p[1]-my),0)/denominator;
    return {slope,intercept:my-slope*mx,baseline:my};
  }
  function fit(train){
    const fits=train.map(regression);
    return {slope:moments(fits.map(f=>f.slope)),intercept:mean(fits.map(f=>f.intercept)),baseline:mean(fits.map(f=>f.baseline))};
  }
  function observation(candidate,test){
    const gain=mean(test.map(s=>mean(s.map(([x,y])=>(y-candidate.baseline)**2-(y-candidate.intercept-candidate.slope.mean*x)**2))));
    return {gain,prediction:gain>0&&candidate.slope.mean>0,lag:interval(candidate.slope)[0]>0};
  }
  function intervention(random,b,n,world){
    // Separate active/sham innovations, paired within the session; no trial-level pseudo-replication.
    return Array.from({length:n},()=>{
      const active=Array.from({length:nTrials},()=>pair(random,b,world,1)[1]);
      const sham=Array.from({length:nTrials},()=>pair(random,b,world,0)[1]);
      return mean(active)-mean(sham);
    });
  }
  function assess(candidate,contrasts){
    // No truth labels, generator parameters or intervention-world identity enter this function.
    const effect=moments(contrasts), ci=interval(effect);
    const difference=effect.mean-candidate.slope.mean;
    const half=Math.max(critical(effect.n),critical(candidate.slope.n))*Math.hypot(effect.se,candidate.slope.se);
    const dc=[difference-half,difference+half];
    const compatible=ci[0]>0&&dc[0]>=-margin&&dc[1]<=margin;
    const incompatible=dc[0]>margin||dc[1]<-margin;
    check(!(compatible&&incompatible),"contradictory status");
    return {effect:effect.mean,ci,difference,dc,positive:ci[0]>0,zero_equivalent:ci[0]>=-margin&&ci[1]<=margin,status:compatible?"support":incompatible?"reject":"inconclusive"};
  }
  function wilson(k,n){
    const z=1.959963984540054,p=k/n,den=1+z*z/n,mid=(p+z*z/(2*n))/den;
    const radius=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;
    return {k,n,rate:p,ci:[Math.max(0,mid-radius),Math.min(1,mid+radius)]};
  }
  // Algebraic checks: both observational distributions have identical mean/covariance.
  for(const b of B){
    const residual=1-b*b*(1-rho)/rho;
    check(Math.abs(rho+(1-rho)-1)<1e-12,"X variance");
    check(Math.abs((b/rho)*rho-b)<1e-12,"covariance");
    check(Math.abs(b*b/rho+residual-(1+b*b))<1e-12,"Y variance");
  }
  // Basic invariants: exact regression on noiseless synthetic samples; no hidden label in assessor.
  const testfit=regression([[-1,-1],[0,2],[1,5]]);
  check(testfit.slope===3&&testfit.intercept===2,"regression sanity");
  const deterministic={slope:{mean:0.6,se:0,n:24}};
  check(assess(deterministic,Array(24).fill(0.6)).status==="support","positive fixture");
  check(assess(deterministic,Array(24).fill(0)).status==="reject","negative fixture");
  check(assess(deterministic,Array(24).fill(0.5)).status==="support","margin fixture");
  const rows=[], cells=[];
  for(const b of B)for(const n of N){
    const cell=B.indexOf(b)*N.length+N.indexOf(n), group=[];
    for(let i=0;i<R;i++){
      const seed=20261201+1000*cell+i;
      const train=sessions(rng(seed,1),b,nTrain);
      const test=sessions(rng(seed,2),b,nTest);
      const candidate=fit(train);
      // Exact paired observations are intentionally reused across the two counterfactual worlds.
      const obs=observation(candidate,test);
      check(JSON.stringify(obs)===JSON.stringify(observation(candidate,test)),"paired observation invariant");
      const d=assess(candidate,intervention(rng(seed,3),b,n,"direct"));
      const l=assess(candidate,intervention(rng(seed,4),b,n,"latent"));
      group.push({seed,b,n,slope:candidate.slope.mean,obs,d,l});
    }
    rows.push(...group);
    const rate=fn=>wilson(group.filter(fn).length,R);
    const counts=key=>({
      positive:rate(x=>x[key].positive),zero_equivalent:rate(x=>x[key].zero_equivalent),
      support:rate(x=>x[key].status==="support"),reject:rate(x=>x[key].status==="reject"),
      inconclusive:rate(x=>x[key].status==="inconclusive"),
      effect_ci_coverage:rate(x=>x[key].ci[0]<=(key==="d"?b:0)&&x[key].ci[1]>=(key==="d"?b:0)),
      mean_effect:mean(group.map(x=>x[key].effect))
    });
    cells.push({b,n,obs_prediction:rate(x=>x.obs.prediction),obs_lag:rate(x=>x.obs.lag),
      mean_mse_gain:mean(group.map(x=>x.obs.gain)),direct:counts("d"),latent:counts("l")});
  }
  check(rows.length===900,"wrong design size");
  check(new Set(rows.map(x=>x.seed)).size===900,"duplicate seed");
  for(const c of cells)for(const k of ["direct","latent"])
    check(c[k].support.k+c[k].reject.k+c[k].inconclusive.k===R,"status count");
  return {protocol:"docs/IDENTIFIABILITY_P0_PROTOCOL_20261201.md",protocol_commit:"dd561dc308a63d15bdd6505dfdfd70cb66d14556",design:{B,N,R,rho,margin,nTrain,nTest,nTrials},checks:"passed",cells,rows};
}
console.log(JSON.stringify(run(), null, 2));
