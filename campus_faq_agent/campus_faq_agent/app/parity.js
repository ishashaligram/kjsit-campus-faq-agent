const fs=require('fs'),vm=require('vm');
vm.runInThisContext(fs.readFileSync('core.js','utf8'));
const D=JSON.parse(fs.readFileSync('data.json','utf8'));
const R=JSON.parse(fs.readFileSync('results.json','utf8'));
const I=buildIndex(D.chunks);
let bad=0,n=0;

for(const set of ['dev','held','selection']) {
  for(const row of R[set].rows) {
    n++;
    const result=search(I,row.q,3);
    const hit=result.hits[0];
    const browserAnswered=answerable(result);
    const pythonAnswered=!row.verdict.includes('refused');
    const sameSource=hit.s===row.src && hit.p===row.page;
    const sameScore=Math.abs(hit.score-row.score)<=0.05;
    const sameCoverage=Math.abs(hit.coverage-row.cov)<=0.006;
    if(!sameSource||!sameScore||!sameCoverage||browserAnswered!==pythonAnswered) {
      bad++;
      console.error('MISMATCH:',row.q,{
        source:[hit.s,hit.p],expectedSource:[row.src,row.page],
        score:[Number(hit.score.toFixed(2)),row.score],
        coverage:[Number(hit.coverage.toFixed(3)),row.cov],
        answered:[browserAnswered,pythonAnswered]
      });
    }
  }
}

console.log(`${n} recorded questions checked; mismatches: ${bad}`);
if(bad) process.exitCode=1;
