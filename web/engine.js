/* LOGISTICS 360 Smart Analyzer engine: runs in a Web Worker or on the main thread. No dependencies. */
(function(g){'use strict';
let D=null;
const MISS=new Set(['','na','n/a','nan','null','none','-','?','#n/a','nil']),isMiss=v=>v===undefined||MISS.has(v.trim().toLowerCase());
const NUMRE=/^[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$/,TH=/^[-+]?\d{1,3}(,\d{3})+(\.\d+)?$/,
 DRE=/^\d{4}[-\/]\d{1,2}[-\/]\d{1,2}([ T]\d{1,2}:\d{2}(:\d{2})?(\.\d+)?Z?)?$|^\d{1,2}[-\/]\d{1,2}[-\/]\d{2,4}([ T]\d{1,2}:\d{2}(:\d{2})?)?$|^\d{1,2}[ -][A-Za-z]{3,9}[ -,]*\d{2,4}$|^[A-Za-z]{3,9}\.? \d{1,2},? \d{4}$/;
function toNum(v){v=v.trim();if(NUMRE.test(v))return +v;const w=v.replace(/^[$€£¥]\s*/,'').replace(/%$/,'');if(NUMRE.test(w))return +w;if(TH.test(w))return +w.replace(/,/g,'');return null}
function toDate(v){v=v.trim();if(!DRE.test(v))return null;const t=Date.parse(/^\d{4}-/.test(v)?v.replace(' ','T'):v);return isNaN(t)?null:t}
const rng=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const sum=a=>{let s=0;for(let i=0;i<a.length;i++)s+=a[i];return s};
const r4=v=>Math.round(v*1e4)/1e4;
function decode(b){if(typeof b==='string')return b;const u=new Uint8Array(b);let t;try{t=new TextDecoder('utf-8',{fatal:true}).decode(u)}catch(e){t=new TextDecoder('windows-1252').decode(u)}return t.charCodeAt(0)===0xFEFF?t.slice(1):t}
function parse(t,d,cb,max){const n=t.length;let i=0,row=[],cnt=0;
 while(i<n){let f;const c0=t.charCodeAt(i);
  if(c0===34){let j=i+1,s='';for(;;){const k=t.indexOf('"',j);if(k<0){s+=t.slice(j);j=n;break}s+=t.slice(j,k);if(t.charCodeAt(k+1)===34){s+='"';j=k+2}else{j=k+1;break}}f=s;i=j;while(i<n){const c=t.charCodeAt(i);if(c===d||c===10||c===13)break;i++}}
  else{let j=i;while(j<n){const c=t.charCodeAt(j);if(c===d||c===10||c===13)break;j++}f=t.slice(i,j);i=j}
  row.push(f);const c=t.charCodeAt(i);
  if(c===d){i++;if(i>=n)row.push('')}
  else{if(c===13&&t.charCodeAt(i+1)===10)i++;i++;if(!(row.length===1&&row[0]==='')){cb(row,cnt++);if(max&&cnt>=max)return}row=[]}}
 if(row.length)cb(row,cnt++)}
function hash(s){let a=2166136261,b=5381;for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);a=Math.imul(a^c,16777619);b=(Math.imul(b,33)+c)|0}return (a>>>0)*2097152+(b&0x1FFFFF)}
function quant(sorted,q){const n=sorted.length;if(!n)return NaN;const p=(n-1)*q,l=Math.floor(p);return sorted[l]+(sorted[Math.min(l+1,n-1)]-sorted[l])*(p-l)}
const IDRE=/(^|[^a-z])(id|uuid|guid|key|sku|code|number|no|ref|index)([^a-z]|$)/i;

/* ---------------------------------------------------------------- LOAD + PROFILE */
function load(buf,opt,prog){opt=opt||{};prog=prog||(()=>{});
 let t=decode(buf),cut=false;const LIM=220e6;if(t.length>LIM){t=t.slice(0,t.lastIndexOf('\n',LIM));cut=true}
 const head=t.slice(0,5000).split(/\r?\n/).filter(Boolean).slice(0,5);
 const dl=[',',';','\t','|'].map(c=>[c,head.map(l=>l.split(c).length-1)]).map(([c,a])=>[c,Math.min(...a),a.every(x=>x===a[0])?1:0]).sort((x,y)=>y[1]*(1+y[2])-x[1]*(1+x[2]))[0][0];
 let hdr=null,sample=[];parse(t,dl.charCodeAt(0),(r,i)=>{if(i===0)hdr=r;else sample.push(r)},3001);
 if(!hdr||sample.length<2)throw new Error('Could not find a header row and at least 2 data rows.');
 const p=hdr.length,seen={},names=hdr.map((h,j)=>{h=(h||'').trim()||'Column '+(j+1);if(seen[h])h+=' ('+ ++seen[h]+')';else seen[h]=1;return h});
 const cols=names.map((name,j)=>{const vs=[];for(const r of sample){const v=r[j];if(v!==undefined&&!isMiss(v))vs.push(v)}const m=vs.length;let type='empty';
  if(m){const nn=vs.filter(v=>toNum(v)!==null).length,u=new Set(vs).size;
   if(nn/m>=.95){const intId=IDRE.test(name)&&vs.every(v=>Number.isInteger(+toNum(v)));type=intId?(u<=60?'cat':'id'):'num'}
   else if(nn/m<.5&&vs.filter(v=>toDate(v)!==null).length/m>=.9)type='date';
   else{const len=vs.reduce((s,v)=>s+v.length,0)/m;type=len>45?'text':(u/m>.9&&m>50)||(IDRE.test(name)&&u/m>.3)?'id':u<=60||u/m<.05?'cat':'text'}}
  return{name,type,miss:0,bad:0}});
 let N=0,q=-1;while((q=t.indexOf('\n',q+1))>=0)N++;N+=2;
 cols.forEach(c=>{c.v=(c.type==='num'||c.type==='date')?new Float64Array(N).fill(NaN):(c.type==='cat'||c.type==='id')?new Int32Array(N).fill(-1):null;c.lv=[];c.mp=new Map()});
 const dupSet=new Set();let dups=0,n=0,check=N<400000;
 parse(t,dl.charCodeAt(0),(r,i)=>{if(i===0)return;const k=n++;if(check){const h=hash(r.join('\x01'));if(dupSet.has(h))dups++;else dupSet.add(h)}
  for(let j=0;j<p;j++){const c=cols[j],v=r[j];if(v===undefined||isMiss(v)){c.miss++;continue}
   if(c.type==='num'){const x=toNum(v);if(x===null)c.bad++;else c.v[k]=x}
   else if(c.type==='date'){const x=toDate(v);if(x===null)c.bad++;else c.v[k]=x}
   else if(c.type==='cat'||c.type==='id'){let o=c.mp.get(v);if(o===undefined){if(c.mp.size>=(c.type==='cat'?5000:3e6)){c.bad++;continue}o=c.mp.size;c.mp.set(v,o);if(c.type==='cat')c.lv.push(v)}c.v[k]=o}
   else if(c.type==='text'){c.tn=(c.tn||0)+1}}
  if(k%20000===0)prog('Reading rows… '+k.toLocaleString())});
 cols.forEach(c=>{if(c.v&&c.type!=='num'&&c.type!=='date')c.v=c.v.subarray(0,n);else if(c.v)c.v=c.v.subarray(0,n);c.uniq=c.mp.size});
 D={name:opt.name||'data',cols,n,dups:check?dups:null,cut,delim:dl};
 prog('Profiling…');return profile()}
function profile(){const{cols,n}=D,out=[],issues=[];
 for(const c of cols){const o={name:c.name,type:c.type,missing:c.miss,missPct:c.miss/n,invalid:c.bad};
  if(c.type==='num'||c.type==='date'){const a=[];for(let i=0;i<n;i++){const x=c.v[i];if(x===x)a.push(x)}a.sort((x,y)=>x-y);const m=a.length;c.sorted=a;o.valid=m;
   if(m){if(c.type==='num'){const mean=sum(a)/m;let s2=0,s3=0;for(const x of a){const d=x-mean;s2+=d*d;s3+=d*d*d}const sd=Math.sqrt(s2/m),q1=quant(a,.25),q3=quant(a,.75),iqr=q3-q1;
     let out_=0;for(const x of a)if(x<q1-1.5*iqr||x>q3+1.5*iqr)out_++;let neg=0;for(const x of a){if(x<0)neg++;else break}
     Object.assign(o,{min:a[0],max:a[m-1],mean,median:quant(a,.5),std:sd,sum:sum(a),q1,q3,p1:quant(a,.01),p99:quant(a,.99),outliers:out_,negatives:neg,skew:sd?s3/m/(sd**3):0,uniq:new Set(a.length>50000?a.filter((x,i)=>i%7===0):a).size});c.uniq=o.uniq}
    else Object.assign(o,{min:a[0],max:a[m-1],spanDays:(a[m-1]-a[0])/864e5})}}
  else if(c.type==='cat'||c.type==='id'){o.uniq=c.mp.size;if(c.type==='cat'){const cnt=new Int32Array(c.lv.length);for(let i=0;i<n;i++)if(c.v[i]>=0)cnt[c.v[i]]++;c.cnt=cnt;o.top=[...cnt].map((x,i)=>[c.lv[i],x]).sort((x,y)=>y[1]-x[1]).slice(0,5)}else o.perId=(n-c.miss)/Math.max(1,c.mp.size)}
  else if(c.type==='text')o.uniq=null;
  out.push(o)}
 const iss=(sev,title,text)=>issues.push({sev,title,text});
 if(n<100)iss('high','Very small dataset',`Only ${n} rows: results will be noisy and models unreliable.`);
 if(D.dups)iss(D.dups/n>.05?'high':'medium','Duplicate rows',`${D.dups.toLocaleString()} rows (${(D.dups/n*100).toFixed(1)}%) are exact copies of another row. Check whether they are real repeats.`);
 for(const o of out){if(o.missPct>=.05)iss(o.missPct>=.3?'high':'medium','Missing values',`"${o.name}" is empty in ${(o.missPct*100).toFixed(1)}% of rows.`);
  if(o.type==='empty')iss('medium','Empty column',`"${o.name}" has no values at all.`);
  else if((o.uniq===1)&&o.type!=='text')iss('low','Constant column',`"${o.name}" has a single value, so it adds no information.`);
  if(o.invalid>n*.01)iss('medium','Mixed types',`"${o.name}" looks like ${o.type==='num'?'numbers':'dates'} but ${o.invalid.toLocaleString()} values could not be read as such.`);
  if(o.type==='id'&&o.perId>1.05&&o.perId<=100)iss('medium','Repeating ID',`"${o.name}" has ${o.uniq.toLocaleString()} unique values across ${(n-o.missing).toLocaleString()} rows: each row is probably one item inside a bigger record. Count unique IDs, not rows, when you count ${o.name.replace(/ ?id$/i,'')||'records'}.`);
  if(o.type==='num'&&o.outliers>o.valid*.05)iss('low','Many outliers',`"${o.name}" has ${o.outliers.toLocaleString()} unusual values (${(o.outliers/o.valid*100).toFixed(1)}%). Check for entry errors.`);
  if(o.type==='num'&&o.negatives&&/qty|quantity|price|amount|age|count|units|sales|revenue/i.test(o.name))iss('medium','Negative values',`"${o.name}" has ${o.negatives.toLocaleString()} negative values, which is unusual for this kind of column.`)}
 const rank={high:0,medium:1,low:2};issues.sort((a,b)=>rank[a.sev]-rank[b.sev]);
 const avgMiss=out.reduce((s,o)=>s+o.missPct,0)/out.length,score=Math.max(0,Math.round(100-Math.min(40,avgMiss*150)-Math.min(20,(D.dups||0)/n*200)-issues.filter(i=>i.sev==='high').length*6-issues.filter(i=>i.sev==='medium').length*2));
 const dates=cols.filter(c=>c.type==='date'&&c.sorted&&c.sorted.length>n*.5),nums=cols.filter(c=>c.type==='num'&&c.sorted&&c.sorted.length>n*.3);
 const dateCol=(dates.find(c=>/date|time|day|created|order/i.test(c.name))||dates[0]||{}).name||null,
  measure=(['sales|revenue','amount|total','profit|benefit|income','spend|cost|value','price','qty|quantity|units'].map(k=>nums.find(c=>new RegExp(k,'i').test(c.name))).find(Boolean)||nums[0]||{}).name||null,
  target=(['churn','fraud','default','late','risk','survived','target|label|outcome','class|flag','status'].map(k=>cols.find(c=>new RegExp(k,'i').test(c.name)&&(c.type==='cat'||c.type==='num')&&c.uniq>=2&&c.uniq<=10)).find(Boolean)||cols[cols.length-1]).name;
 return{file:D.name,rows:n,cols:cols.length,dups:D.dups,cut:D.cut,delim:D.delim,columns:out,issues,score,
  counts:{num:cols.filter(c=>c.type==='num').length,cat:cols.filter(c=>c.type==='cat').length,date:dates.length,id:cols.filter(c=>c.type==='id').length,text:cols.filter(c=>c.type==='text').length},
  complete:1-avgMiss,suggest:{dateCol,measure,target},dateRange:dateCol?[D.cols.find(c=>c.name===dateCol).sorted[0],D.cols.find(c=>c.name===dateCol).sorted.slice(-1)[0]]:null}}
const col=nm=>D.cols.find(c=>c.name===nm);

/* ---------------------------------------------------------------- ANALYZE */
const pad=x=>(x<10?'0':'')+x;
function analyze(cfg,prog){const{n}=D,mc=cfg.measure?col(cfg.measure):null,dc=cfg.dateCol?col(cfg.dateCol):null,ins=[],res={};
 const mean_=mc&&/rate|ratio|pct|percent|avg|mean|score|price|age|discount|temperature/i.test(mc.name),agg=mc?(mean_?'mean':'sum'):'count',label=mc?(agg==='mean'?'Average ':'Total ')+mc.name:'Rows';
 res.agg=agg;res.label=label;
 function groups(keyFn,K,filter){const s=new Float64Array(K),c=new Float64Array(K);for(let i=0;i<n;i++){const k=keyFn(i);if(k<0||(filter&&!filter(i)))continue;if(mc){const x=mc.v[i];if(x===x){s[k]+=x;c[k]++}}else c[k]++}return{s,c}}
 const val=(g,k)=>agg==='sum'?g.s[k]:agg==='mean'?(g.c[k]?g.s[k]/g.c[k]:0):g.c[k];
 if(dc&&dc.sorted&&dc.sorted.length>2){const lo=dc.sorted[0],span=(dc.sorted[dc.sorted.length-1]-lo)/864e5,mode=span>=120?'month':span>20?'week':'day',keys=new Map(),arr=[];
  const kf=ms=>{const d=new Date(ms);return mode==='month'?d.getUTCFullYear()*12+d.getUTCMonth():mode==='week'?Math.floor((ms-lo)/6048e5):Math.floor(ms/864e5)};
  const kk=new Int32Array(n).fill(-1);const mins=Math.min(...[kf(lo)]);const ids=new Map();
  for(let i=0;i<n;i++){const x=dc.v[i];if(x===x){const k=kf(x);let o=ids.get(k);if(o===undefined){o=ids.size;ids.set(k,o)}kk[i]=o}}
  const order=[...ids.entries()].sort((a,b)=>a[0]-b[0]),remap=new Int32Array(ids.size);order.forEach(([k,o],r)=>remap[o]=r);for(let i=0;i<n;i++)if(kk[i]>=0)kk[i]=remap[kk[i]];
  const g=groups(i=>kk[i],ids.size),lbl=k=>mode==='month'?Math.floor(k/12)+'-'+pad(k%12+1):mode==='week'?'wk '+(k+1):new Date(k*864e5).toISOString().slice(0,10);
  res.trend={mode,pts:order.map(([k],r)=>[lbl(k),val(g,r)])};
  const v=res.trend.pts.map(p=>p[1]);if(v.length>=3){const mx=Math.max(...v),i=v.indexOf(mx),ch=v[0]?(v[v.length-1]/v[0]-1)*100:null;
   ins.push(`${label} peaked in ${res.trend.pts[i][0]} (${fmt(mx)}).`+(ch!==null?` The latest ${mode} is ${Math.abs(ch).toFixed(0)}% ${ch>=0?'above':'below'} the first.`:'')+(mode==='month'?' Check whether the last period is complete before reading the end of the line.':''))}}
 res.breakdowns=[];const cats=D.cols.filter(c=>c.type==='cat'&&c.uniq>=2&&c.uniq<=40&&c.name!==cfg.measure);
 const pick=(cfg.breakCols&&cfg.breakCols.length?cfg.breakCols.map(col).filter(Boolean):cats.slice(0,4));
 for(const c of pick){const g=groups(i=>c.v[i],c.lv.length),rows=c.lv.map((l,k)=>[l,val(g,k)]).sort((a,b)=>b[1]-a[1]);res.breakdowns.push({col:c.name,rows:rows.slice(0,8),total:rows.length});
  if(agg!=='mean'&&rows.length>1){const tot=sum(rows.map(r=>r[1]));if(tot>0)ins.push(`In "${c.name}", ${rows[0][0]} leads with ${(rows[0][1]/tot*100).toFixed(0)}% of ${label.toLowerCase()}`+(rows.length>=3?`; the top 3 together make up ${(sum(rows.slice(0,3).map(r=>r[1]))/tot*100).toFixed(0)}%.`:'.'))}
  else if(rows.length>1)ins.push(`In "${c.name}", ${rows[0][0]} has the highest ${label.toLowerCase()} (${fmt(rows[0][1])}) and ${rows[rows.length-1][0]} the lowest (${fmt(rows[rows.length-1][1])}).`)}
 const nums=D.cols.filter(c=>c.type==='num'&&c.sorted&&c.sorted.length>n*.3&&c.uniq>1);res.hists=[];
 for(const c of nums.filter(c=>c.uniq>5).slice(0,6)){const lo=quant(c.sorted,.01),hi=quant(c.sorted,.99),B=16,h=new Array(B).fill(0),w=(hi-lo)||1;
  for(const x of c.sorted){let b=Math.floor((x-lo)/w*B);h[b<0?0:b>=B?B-1:b]++}res.hists.push({col:c.name,bins:h.map((k,b)=>[fmt(lo+w*b/B),k]),lo,hi})}
 const cc=nums.slice(0,10),S=Math.max(1,Math.floor(n/40000)),M=cc.map(()=>cc.map(()=>0));
 for(let a=0;a<cc.length;a++)for(let b=a;b<cc.length;b++){let sx=0,sy=0,sxx=0,syy=0,sxy=0,m=0;const A=cc[a].v,B_=cc[b].v;for(let i=0;i<n;i+=S){const x=A[i],y=B_[i];if(x===x&&y===y){m++;sx+=x;sy+=y;sxx+=x*x;syy+=y*y;sxy+=x*y}}
  const den=Math.sqrt((m*sxx-sx*sx)*(m*syy-sy*sy));M[a][b]=M[b][a]=m>10&&den>0?(m*sxy-sx*sy)/den:0}
 const pairs=[];for(let a=0;a<cc.length;a++)for(let b=a+1;b<cc.length;b++)pairs.push([cc[a].name,cc[b].name,M[a][b]]);pairs.sort((x,y)=>Math.abs(y[2])-Math.abs(x[2]));
 res.corr={cols:cc.map(c=>c.name),m:M.map(r=>r.map(r4)),top:pairs.slice(0,8).map(p=>[p[0],p[1],r4(p[2])])};
 const tp=pairs[0];if(tp&&Math.abs(tp[2])>=.5)ins.push(`"${tp[0]}" and "${tp[1]}" move ${tp[2]>0?'together':'in opposite directions'} (correlation ${tp[2].toFixed(2)}). Correlation shows a link, not a cause.`);
 res.missing=D.cols.map(c=>[c.name,c.miss/n]).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]).slice(0,10);
 if(res.missing[0]&&res.missing[0][1]>=.05)ins.push(`"${res.missing[0][0]}" is the emptiest column: ${(res.missing[0][1]*100).toFixed(0)}% missing.`);
 for(const c of nums.slice(0,12)){const a=c.sorted,m=a.length,mean=sum(a)/m,med=quant(a,.5);if(mc&&c.name===mc.name&&med>0&&a[m-1]/med>20){ins.push(`The largest "${c.name}" value is ${(a[m-1]/med).toFixed(0)} times the median, so a few extreme rows may drive the totals.`);break}}
 res.insights=ins.slice(0,9);return res}
const fmt=v=>{const a=Math.abs(v);return a>=1e9?(v/1e9).toFixed(2)+'B':a>=1e6?(v/1e6).toFixed(2)+'M':a>=1e4?(v/1e3).toFixed(1)+'K':a>=100?Math.round(v).toLocaleString('en-US'):(Math.round(v*100)/100).toString()};

/* ---------------------------------------------------------------- MACHINE LEARNING */
function lr(X,p,y,K,n,seed){const W=new Float64Array(K*(p+1)),r=rng(seed),idx=new Int32Array(n),z=new Float64Array(K),gr=new Float64Array(K*(p+1));for(let i=0;i<n;i++)idx[i]=i;let lrate=.15;
 for(let e=0;e<25;e++){for(let i=n-1;i>0;i--){const j=Math.floor(r()*(i+1)),t=idx[i];idx[i]=idx[j];idx[j]=t}
  for(let b=0;b<n;b+=512){gr.fill(0);const m=Math.min(512,n-b);
   for(let t=0;t<m;t++){const i=idx[b+t],o=i*p;let mx=-1e9;for(let k=0;k<K;k++){let s=W[k*(p+1)+p];for(let j=0;j<p;j++)s+=W[k*(p+1)+j]*X[o+j];z[k]=s;if(s>mx)mx=s}let sm=0;for(let k=0;k<K;k++){z[k]=Math.exp(z[k]-mx);sm+=z[k]}
    for(let k=0;k<K;k++){const d=z[k]/sm-(y[i]===k?1:0),bs=k*(p+1);for(let j=0;j<p;j++)gr[bs+j]+=d*X[o+j];gr[bs+p]+=d}}
   for(let q=0;q<gr.length;q++)W[q]-=lrate*(gr[q]/m+((q%(p+1))<p?1e-4*W[q]:0))}lrate*=.88}
 return{W,p,K}}
function lrPred(m,X,n){const{W,p,K}=m,out=new Float64Array(n*K),z=new Float64Array(K);for(let i=0;i<n;i++){let mx=-1e9;for(let k=0;k<K;k++){let s=W[k*(p+1)+p];for(let j=0;j<p;j++)s+=W[k*(p+1)+j]*X[i*p+j];z[k]=s;if(s>mx)mx=s}let sm=0;for(let k=0;k<K;k++){z[k]=Math.exp(z[k]-mx);sm+=z[k]}for(let k=0;k<K;k++)out[i*K+k]=z[k]/sm}return out}
function ridge(X,p,y,n){const q=p+1,A=new Float64Array(q*q),b=new Float64Array(q);for(let i=0;i<n;i++){const o=i*p;for(let a=0;a<q;a++){const xa=a<p?X[o+a]:1;b[a]+=xa*y[i];for(let c=a;c<q;c++)A[a*q+c]+=xa*(c<p?X[o+c]:1)}}
 for(let a=0;a<q;a++){for(let c=0;c<a;c++)A[a*q+c]=A[c*q+a];if(a<p)A[a*q+a]+=1e-3*n}
 for(let c=0;c<q;c++){let pv=c;for(let r=c+1;r<q;r++)if(Math.abs(A[r*q+c])>Math.abs(A[pv*q+c]))pv=r;if(pv!==c){for(let k=0;k<q;k++){const t=A[c*q+k];A[c*q+k]=A[pv*q+k];A[pv*q+k]=t}const t=b[c];b[c]=b[pv];b[pv]=t}
  const d=A[c*q+c]||1e-9;for(let r=c+1;r<q;r++){const f=A[r*q+c]/d;if(f){for(let k=c;k<q;k++)A[r*q+k]-=f*A[c*q+k];b[r]-=f*b[c]}}}
 const w=new Float64Array(q);for(let c=q-1;c>=0;c--){let s=b[c];for(let k=c+1;k<q;k++)s-=A[c*q+k]*w[k];w[c]=s/(A[c*q+c]||1e-9)}return{w,p}}
const ridgePred=(m,X,n)=>{const o=new Float64Array(n);for(let i=0;i<n;i++){let s=m.w[m.p];for(let j=0;j<m.p;j++)s+=m.w[j]*X[i*m.p+j];o[i]=s}return o};
function binner(X,n,p,B){const edges=[];for(let f=0;f<p;f++){const st=Math.max(1,Math.floor(n/4000)),v=[];for(let i=0;i<n;i+=st)v.push(X[i*p+f]);v.sort((a,b)=>a-b);const u=[...new Set(v)];let e;if(u.length<=B)e=u.slice(0,-1).map((x,i)=>(x+u[i+1])/2);else{e=[];for(let k=1;k<B;k++){const x=quant(v,k/B);if(!e.length||x>e[e.length-1])e.push(x)}}edges.push(Float64Array.from(e))}return edges}
function bin(X,n,p,edges){const o=new Uint8Array(n*p);for(let i=0;i<n;i++)for(let f=0;f<p;f++){const e=edges[f],v=X[i*p+f];let lo=0,hi=e.length;while(lo<hi){const m=(lo+hi)>>1;if(v<=e[m])hi=m;else lo=m+1}o[i*p+f]=lo}return o}
function forest(X,p,y,K,reg,n,seed,T=50){const r=rng(seed),edges=binner(X,n,p,32),Xb=bin(X,n,p,edges),trees=[],S=Math.min(n,9000),mtry=Math.max(1,Math.round(reg?p/3:Math.sqrt(p))),MD=10,ML=10,NB=33;
 const cnt=new Float64Array(NB*K),sm=new Float64Array(NB),sq=new Float64Array(NB),cn=new Float64Array(NB);
 for(let t=0;t<T;t++){const idx=new Int32Array(S);for(let i=0;i<S;i++)idx[i]=Math.floor(r()*n);const nodes=[];
  const build=(lo,hi,d)=>{const m=hi-lo,id=nodes.length,nd={};nodes.push(nd);
   if(reg){let s=0;for(let i=lo;i<hi;i++)s+=y[idx[i]];nd.v=s/m}else{const c=new Float64Array(K);for(let i=lo;i<hi;i++)c[y[idx[i]]]++;nd.v=c.map(x=>x/m)}
   if(d>=MD||m<2*ML)return id;let best=null;const fs=[];while(fs.length<mtry){const f=Math.floor(r()*p);if(!fs.includes(f))fs.push(f);if(fs.length>=p)break}
   for(const f of fs){const nb=edges[f].length+1;if(nb<2)continue;
    if(reg){sm.fill(0,0,nb);sq.fill(0,0,nb);cn.fill(0,0,nb);let ts=0,tq=0;for(let i=lo;i<hi;i++){const j=idx[i],b=Xb[j*p+f],v=y[j];sm[b]+=v;sq[b]+=v*v;cn[b]++;ts+=v;tq+=v*v}
     let ls=0,lq=0,lc=0;for(let b=0;b<nb-1;b++){ls+=sm[b];lq+=sq[b];lc+=cn[b];const rc=m-lc;if(lc<ML||rc<ML)continue;const sse=(lq-ls*ls/lc)+((tq-lq)-(ts-ls)*(ts-ls)/rc);if(!best||sse<best.s)best={f,t:b,s:sse}}}
    else{cnt.fill(0,0,nb*K);for(let i=lo;i<hi;i++){const j=idx[i];cnt[Xb[j*p+f]*K+y[j]]++}const L=new Float64Array(K),tot=new Float64Array(K);for(let b=0;b<nb;b++)for(let k=0;k<K;k++)tot[k]+=cnt[b*K+k];
     let lc=0;for(let b=0;b<nb-1;b++){let c=0,gl=0,gr_=0;for(let k=0;k<K;k++){L[k]+=cnt[b*K+k];c+=cnt[b*K+k]}lc+=c;const rc=m-lc;if(lc<ML||rc<ML)continue;for(let k=0;k<K;k++){gl+=(L[k]/lc)**2;gr_+=((tot[k]-L[k])/rc)**2}const s=lc*(1-gl)+rc*(1-gr_);if(!best||s<best.s)best={f,t:b,s}}}}
   if(!best)return id;nd.f=best.f;nd.t=best.t;let a=lo,b=hi-1;while(a<=b){if(Xb[idx[a]*p+best.f]<=best.t)a++;else{const x=idx[a];idx[a]=idx[b];idx[b]=x;b--}}
   if(a===lo||a===hi){delete nd.f;return id}nd.l=build(lo,a,d+1);nd.r=build(a,hi,d+1);return id};
  build(0,S,0);trees.push(nodes)}
 return{trees,edges,p,K,reg}}
function forestPred(m,X,n){const{trees,edges,p,K,reg}=m,Xb=bin(X,n,p,edges),out=new Float64Array(n*(reg?1:K));
 for(let i=0;i<n;i++){const o=i*p;for(const nodes of trees){let nd=nodes[0];while(nd.f!==undefined)nd=nodes[Xb[o+nd.f]<=nd.t?nd.l:nd.r];if(reg)out[i]+=nd.v;else for(let k=0;k<K;k++)out[i*K+k]+=nd.v[k]}}
 const T=trees.length;for(let q=0;q<out.length;q++)out[q]/=T;return out}
function auc(pos,yb){const n=pos.length,ix=Array.from({length:n},(_,i)=>i).sort((a,b)=>pos[a]-pos[b]);let rs=0,np=0;let i=0;while(i<n){let j=i;while(j+1<n&&pos[ix[j+1]]===pos[ix[i]])j++;const r=(i+j)/2+1;for(let k=i;k<=j;k++)if(yb[ix[k]]){rs+=r;np++}i=j+1}const nn=n-np;return np&&nn?(rs-np*(np+1)/2)/(np*nn):.5}
function clsMetrics(P,y,K,pos,n){const cm=Array.from({length:K},()=>new Array(K).fill(0));let ok=0;for(let i=0;i<n;i++){let b=0;for(let k=1;k<K;k++)if(P[i*K+k]>P[i*K+b])b=k;cm[y[i]][b]++;if(b===y[i])ok++}
 const prf=k=>{const tp=cm[k][k],fp=cm.reduce((s,r,a)=>s+(a!==k?r[k]:0),0),fn=sum(cm[k])-tp,p=tp+fp?tp/(tp+fp):0,r=tp+fn?tp/(tp+fn):0;return[p,r,p+r?2*p*r/(p+r):0]};
 let pr,re,f1;if(K===2){[pr,re,f1]=prf(pos)}else{const a=[...Array(K).keys()].map(prf);pr=sum(a.map(x=>x[0]))/K;re=sum(a.map(x=>x[1]))/K;f1=sum(a.map(x=>x[2]))/K}
 const m={accuracy:ok/n,precision:pr,recall:re,f1,cm};if(K===2){const pp=new Float64Array(n),yb=new Uint8Array(n);for(let i=0;i<n;i++){pp[i]=P[i*2+pos];yb[i]=y[i]===pos?1:0}m.auc=auc(pp,yb)}return m}
function regMetrics(P,y,n){let mae=0,se=0,my=0;for(let i=0;i<n;i++)my+=y[i];my/=n;let st=0;for(let i=0;i<n;i++){const e=P[i]-y[i];mae+=Math.abs(e);se+=e*e;st+=(y[i]-my)**2}return{r2:st?1-se/st:0,mae:mae/n,rmse:Math.sqrt(se/n)}}

function train(cfg,prog){prog=prog||(()=>{});const{n}=D,tc=col(cfg.target);if(!tc)throw new Error('Pick a target column.');
 const notes=[],leak=[],soft=[],r=rng(42);
 const isCls=tc.type==='cat'||(tc.type==='num'&&tc.uniq<=10);
 if(!(tc.type==='cat'||tc.type==='num'))throw new Error('The target must be a category or a number column.');
 // row selection
 let rows=[];const tv=tc.v,dc=cfg.dateCol?col(cfg.dateCol):null;
 for(let i=0;i<n;i++){if(tc.type==='num'?tv[i]===tv[i]:tv[i]>=0)rows.push(i)}
 if(rows.length<60)throw new Error('Too few rows with a target value to train a model.');
 let split='random';if(dc&&dc.sorted&&dc.sorted.length>rows.length*.5&&cfg.time!==false){rows=rows.filter(i=>dc.v[i]===dc.v[i]).sort((a,b)=>dc.v[a]-dc.v[b]);split='time'}
 const CAP=45000;if(rows.length>CAP){const st=rows.length/CAP;rows=Array.from({length:CAP},(_,i)=>rows[Math.floor(i*st)]);notes.push(`Used an evenly spaced sample of ${CAP.toLocaleString()} rows to keep the browser fast.`)}
 if(split==='random')for(let i=rows.length-1;i>0;i--){const j=Math.floor(r()*(i+1)),t=rows[i];rows[i]=rows[j];rows[j]=t}
 const N=rows.length,nTr=Math.floor(N*.75),nTe=N-nTr;
 // target encoding
 let classes=[],y;if(isCls){if(tc.type==='cat')classes=tc.lv.slice();else classes=[...new Set(rows.map(i=>tv[i]))].sort((a,b)=>a-b).map(String);
  const used=new Map();y=new Int32Array(N);rows.forEach((i,k)=>{const lab=tc.type==='cat'?tc.lv[tv[i]]:String(tv[i]);if(!used.has(lab))used.set(lab,used.size);y[k]=used.get(lab)});classes=[...used.keys()];if(classes.length>20)throw new Error('The target has too many different values ('+classes.length+') for classification.');if(classes.length<2)throw new Error('The target has only one value.')}
 else{y=new Float64Array(N);rows.forEach((i,k)=>y[k]=tv[i])}
 const K=classes.length;let pos=0;if(isCls&&K===2){const c=new Array(K).fill(0);for(let k=0;k<N;k++)c[y[k]]++;pos=cfg.positive&&classes.includes(cfg.positive)?classes.indexOf(cfg.positive):(c[0]<=c[1]?0:1)}
 // candidate features
 const ex=new Set(cfg.exclude||[]),cand=D.cols.filter(c=>c.name!==cfg.target&&!ex.has(c.name)&&(c.type==='num'||c.type==='cat'||c.type==='date')&&c.miss/n<.6&&(c.uniq>1||c.type==='date'));
 // leakage screen: how well does ONE column alone predict the target (held-out half)?
 const S2=Math.min(N,20000),half=S2>>1;
 for(const c of cand.slice()){if(cfg.allowLeaky)break;const v=new Float64Array(S2);for(let k=0;k<S2;k++){const x=c.v[rows[k]];v[k]=x}let key;
  if(c.type==='cat')key=k=>c.v[rows[k]];else{const a=Array.from(v.subarray(0,half)).filter(x=>x===x).sort((x,y)=>x-y);if(!a.length)continue;const e=[];for(let q=1;q<20;q++)e.push(quant(a,q/20));key=k=>{const x=v[k];if(x!==x)return -1;let b=0;while(b<e.length&&x>e[b])b++;return b}}
  const tab=new Map();for(let k=0;k<half;k++){const b=key(k);let o=tab.get(b);if(!o)tab.set(b,o=isCls?new Float64Array(K):[0,0]);if(isCls)o[y[k]]++;else{o[0]+=y[k];o[1]++}}
  let sc=0,sc0=0;if(isCls){const mj=new Map();tab.forEach((o,b)=>{let a=0;for(let k=1;k<K;k++)if(o[k]>o[a])a=k;mj.set(b,a)});const g0=new Float64Array(K);for(let k=0;k<half;k++)g0[y[k]]++;let gm=0;for(let k=1;k<K;k++)if(g0[k]>g0[gm])gm=k;for(let k=half;k<S2;k++){const m=mj.get(key(k));if(m===y[k])sc++;if(gm===y[k])sc0++}sc/=S2-half;sc0/=S2-half;
    if(sc>=.97&&sc-sc0>=.1&&c.name!==cfg.target){leak.push({col:c.name,why:`On its own it predicts the target ${(sc*100).toFixed(0)}% of the time (guessing gets ${(sc0*100).toFixed(0)}%). That usually means it is a result or a copy of the target, not a clue known beforehand.`})}}
  else{let sse=0,sst=0,mn=0,cc=0;tab.forEach(o=>{mn+=o[0];cc+=o[1]});mn/=Math.max(1,cc);for(let k=half;k<S2;k++){const o=tab.get(key(k));const pr=o?o[0]/o[1]:mn;sse+=(pr-y[k])**2;sst+=(mn-y[k])**2}const r2=sst?1-sse/sst:0;if(r2>=.95)leak.push({col:c.name,why:`On its own it explains ${(r2*100).toFixed(0)}% of the target's variation, so it is probably derived from the target.`})}}
 const leakSet=new Set(leak.map(l=>l.col)),feats=cand.filter(c=>!leakSet.has(c.name)||cfg.allowLeaky);
 const tl=cfg.target.toLowerCase();for(const c of feats){const nl=c.name.toLowerCase();if(/actual|delivery|result|outcome|refund|cancel|final|after|post|resolved|closed/.test(nl)||nl.includes(tl)||(nl.length>3&&tl.includes(nl)))soft.push(c.name)}
 if(!feats.length)throw new Error('No usable feature columns are left after removing IDs, constants, text and likely leaks.');
 // feature matrix
 const spec=[],groups=[];let p=0;
 for(const c of feats){const g={name:c.name,idx:[]};
  if(c.type==='num'){const a=c.sorted,med=quant(a,.5);spec.push({c,k:'num',med,i:p});g.idx.push(p++)}
  else if(c.type==='date'){const med=quant(c.sorted,.5);for(const kk of['year','month','dow']){spec.push({c,k:kk,med,i:p});g.idx.push(p++)}}
  else{const lv=[...c.lv.keys()].sort((a,b)=>c.cnt[b]-c.cnt[a]).slice(0,10);for(const l of lv){spec.push({c,k:'oh',l,i:p});g.idx.push(p++)}}
  groups.push(g)}
 if(p>150)throw new Error('Too many feature columns after encoding. Exclude some columns.');
 const X=new Float32Array(N*p);for(let k=0;k<N;k++){const i=rows[k],o=k*p;for(const s of spec){const c=s.c;let x;
   if(s.k==='num'){x=c.v[i];if(x!==x)x=s.med;X[o+s.i]=x}
   else if(s.k==='oh')X[o+s.i]=c.v[i]===s.l?1:0;
   else{x=c.v[i];if(x!==x)x=s.med;const d=new Date(x);X[o+s.i]=s.k==='year'?d.getUTCFullYear():s.k==='month'?d.getUTCMonth()+1:d.getUTCDay()}}}
 // split + standardise
 const sl=(a,lo,hi,w)=>a.subarray(lo*w,hi*w);
 const mu=new Float64Array(p),sd=new Float64Array(p);for(let j=0;j<p;j++){let s=0;for(let k=0;k<nTr;k++)s+=X[k*p+j];mu[j]=s/nTr;let v=0;for(let k=0;k<nTr;k++)v+=(X[k*p+j]-mu[j])**2;sd[j]=Math.sqrt(v/nTr)||1}
 const std=(A,m)=>{const o=new Float32Array(m*p);for(let k=0;k<m;k++)for(let j=0;j<p;j++)o[k*p+j]=(A[k*p+j]-mu[j])/sd[j];return o};
 const Xs=std(X,N),nFit=Math.floor(nTr*.8);
 const defs=isCls?[['Always guess the most common',null],['Logistic Regression','lr'],['Random Forest','rf']]:[['Always predict the average',null],['Linear Regression','lin'],['Random Forest','rf']];
 function trainModel(kind,lo,hi){const m=hi-lo,yy=y.subarray(lo,hi);
  if(kind===null){if(isCls){const c=new Float64Array(K);for(const v of yy)c[v]++;const pr=Array.from(c,x=>x/m);return{std:false,pred:(A,q)=>{const o=new Float64Array(q*K);for(let i=0;i<q;i++)for(let k=0;k<K;k++)o[i*K+k]=pr[k];return o}}}else{const mn=sum(yy)/m;return{std:false,pred:(A,q)=>new Float64Array(q).fill(mn)}}}
  if(kind==='lr'){const mdl=lr(Xs.subarray(lo*p,hi*p),p,yy,K,m,7);return{std:true,pred:(A,q)=>lrPred(mdl,A,q)}}
  if(kind==='lin'){const mdl=ridge(Xs.subarray(lo*p,hi*p),p,yy,Math.min(m,40000));return{std:true,pred:(A,q)=>ridgePred(mdl,A,q)}}
  const mdl=forest(X.subarray(lo*p,hi*p),p,yy,K,!isCls,m,11);return{std:false,pred:(A,q)=>forestPred(mdl,A,q)}}
 const score=(mod,lo,hi)=>{const q=hi-lo,A=mod.std?Xs.subarray(lo*p,hi*p):X.subarray(lo*p,hi*p),P=mod.pred(A,q),yy=y.subarray(lo,hi);return isCls?clsMetrics(P,yy,K,pos,q):regMetrics(P,yy,q)};
 const prim=m=>isCls?(K===2?m.auc:m.accuracy):m.r2,results=[];
 for(const[name,kind]of defs){prog('Training: '+name+'…');let val=null;if(kind!==null){try{val=prim(score(trainModel(kind,0,nFit),nFit,nTr))}catch(e){val=null}}
  const mod=trainModel(kind,0,nTr),mt=score(mod,nTr,N);results.push({name,kind,val,metrics:mt,mod})}
 const cand_=results.filter(x=>x.kind!==null&&x.val!==null),best=cand_.length?cand_.reduce((a,b)=>b.val>a.val?b:a):results[1],base=results[0];
 // permutation importance on the chosen model
 prog('Measuring which columns matter…');const TS=Math.min(nTe,1500),lo=nTr,imp=[],A0=best.mod.std?Xs:X;
 const base_=(()=>{const P=best.mod.pred(A0.subarray(lo*p,(lo+TS)*p),TS),yy=y.subarray(lo,lo+TS);return prim(isCls?clsMetrics(P,yy,K,pos,TS):regMetrics(P,yy,TS))})();
 for(const g of groups){let drop=0;for(let rep=0;rep<3;rep++){const A=Float32Array.from(A0.subarray(lo*p,(lo+TS)*p)),perm=Array.from({length:TS},(_,i)=>i);for(let i=TS-1;i>0;i--){const j=Math.floor(r()*(i+1)),t=perm[i];perm[i]=perm[j];perm[j]=t}
   const B=Float32Array.from(A);for(let k=0;k<TS;k++)for(const j of g.idx)B[k*p+j]=A[perm[k]*p+j];const P=best.mod.pred(B,TS),yy=y.subarray(lo,lo+TS);drop+=base_-prim(isCls?clsMetrics(P,yy,K,pos,TS):regMetrics(P,yy,TS))}
  imp.push([g.name,Math.max(0,r4(drop/3))])}
 imp.sort((a,b)=>b[1]-a[1]);
 const mt=best.metrics,bm=base.metrics,tot=sum(imp.map(x=>x[1]))||1;
 let scatter=null;if(!isCls){const q=Math.min(300,nTe),P=best.mod.pred((best.mod.std?Xs:X).subarray(nTr*p,(nTr+nTe)*p),nTe),st=Math.max(1,Math.floor(nTe/q));scatter=[];for(let i=0;i<nTe&&scatter.length<q;i+=st)scatter.push([y[nTr+i],P[i]])}
 // verdict + warnings
 let verdict;if(isCls){const gain=(mt.accuracy-bm.accuracy)*100;verdict=`${best.name} is right ${(mt.accuracy*100).toFixed(1)}% of the time on ${nTe.toLocaleString()} rows it never saw, against ${(bm.accuracy*100).toFixed(1)}% for a model that always guesses the most common answer`+(gain>=1?` (${gain.toFixed(1)} points better).`:gain>-1?'. That is no real improvement, so these columns carry little signal for this target.':'. It does worse than guessing, so it should not be trusted.');
  if(mt.auc!==undefined)verdict+=` Its ranking score (AUC) is ${mt.auc.toFixed(2)}, where 0.5 is chance and 1.0 is perfect.`}
 else{verdict=`${best.name} explains ${Math.max(0,mt.r2*100).toFixed(0)}% of the variation in unseen rows (R² ${mt.r2.toFixed(2)}); it is off by ${fmt(mt.mae)} on average. Always predicting the average gives R² ${bm.r2.toFixed(2)}.`+(mt.r2<.05?' So these columns carry almost no signal for this target: the data does not contain what drives it.':'')}
 if(split==='time')notes.push('Split by time: it learns from the oldest 75% of rows and is tested on the newest 25%, which is how it would be used in real life.');else notes.push('No date column was used, so rows were split at random (75% learn, 25% test).');
 notes.push(`Learned from ${nTr.toLocaleString()} rows, tested on ${nTe.toLocaleString()} unseen rows. The best model was picked on a validation slice of the learning rows, not on the test rows.`);
 if(nTe<200)notes.push('The test set is small (under 200 rows), so these numbers can move a lot with new data.');
 if(isCls){const c=new Array(K).fill(0);for(let k=nTr;k<N;k++)c[y[k]]++;const mj=Math.max(...c)/nTe;if(mj>=.9)notes.push(`One class makes up ${(mj*100).toFixed(0)}% of test rows, so accuracy alone is misleading: look at precision and recall.`)}
 const tooGood=isCls?(mt.accuracy>=.98||(mt.auc!==undefined&&mt.auc>=.99)):mt.r2>=.99;
 if(tooGood)notes.push('These scores are suspiciously high. Check the top columns below: one of them may reveal the answer (information only known after the event).');
 return{task:isCls?'classification':'regression',target:cfg.target,classes,positive:K===2?classes[pos]:null,split,nTrain:nTr,nTest:nTe,features:groups.map(g=>g.name),
  models:results.map(x=>({name:x.name,val:x.val,selected:x===best,metrics:strip(x.metrics)})),best:best.name,metrics:strip(mt),baseline:strip(bm),
  tooGood,cm:isCls?mt.cm:null,importance:imp.slice(0,10).map(([a,b])=>[a,b,b/tot]),leakage:leak,soft,notes,verdict,scatter}}
const strip=m=>{const o={};for(const k in m)if(k!=='cm')o[k]=r4(m[k]);return o};
g.Engine={load,analyze,train,columns:()=>D.cols.map(c=>({name:c.name,type:c.type,uniq:c.uniq,levels:c.type==='cat'?c.lv.slice(0,200):(c.type==='num'&&c.uniq<=10&&c.sorted?[...new Set(c.sorted)].map(String):null)})),ready:()=>!!D};
if(typeof module!=='undefined')module.exports=g.Engine;
})(typeof self!=='undefined'?self:globalThis);
