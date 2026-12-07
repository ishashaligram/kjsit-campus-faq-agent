const fs=require('fs'),vm=require('vm');vm.runInThisContext(fs.readFileSync('core.js','utf8'));
const D=JSON.parse(fs.readFileSync('data.json')),R=JSON.parse(fs.readFileSync('results.json'));const I=buildIndex(D.chunks);let bad=0,n=0;
for(const set of ['dev','held'])for(const row of R[set].rows){n++;const r=search(I,row.q,3),a=answerable(r),h=r.hits[0];
 const pyAns=!row.verdict.includes('refused')&&row.type!=='out'?null:null;
 if(h.s!==row.src||h.p!==row.page||Math.abs(h.score-row.score)>0.05||Math.abs(h.coverage-row.cov)>0.006){bad++;console.log('MISMATCH',row.q,h.s,h.p,h.score.toFixed(1),row.src,row.page,row.score)}}
console.log(n,'questions checked, mismatches:',bad)
