var STOP=new Set("a an the is are was were be been of in on at to for from by with and or as it its this that these those what when where who whom which how many much do does did can could should would will i me my we our you your about into than then there their they them tell give please kjsit".split(" "));
var MIN_COVERAGE=0.6,MIN_SCORE=4.0;
function tok(t){var w=t.toLowerCase().match(/[a-z0-9]+/g)||[],o=[];for(var x of w){if(STOP.has(x))continue;if(x.length>3&&x.endsWith("s")&&!x.endsWith("ss"))x=x.slice(0,-1);o.push(x)}return o}
function buildIndex(chunks){var I={c:chunks,k1:1.5,b:0.75,tf:[],len:[]},df={},tot=0;
 chunks.forEach(function(c,i){var t=tok(c.k||c.t),m={};t.forEach(function(w){m[w]=(m[w]||0)+1});I.tf.push(m);I.len.push(t.length);tot+=t.length;Object.keys(m).forEach(function(w){df[w]=(df[w]||0)+1})});
 I.N=chunks.length;I.avg=tot/I.N;I.idf={};for(var w in df)I.idf[w]=Math.log(1+(I.N-df[w]+0.5)/(df[w]+0.5));return I}
function search(I,query,k){k=k||3;var q=tok(query),sc=[];
 for(var i=0;i<I.N;i++){var s=0,dl=I.len[i];for(var t of q){var f=I.tf[i][t]||0;if(f)s+=I.idf[t]*f*(I.k1+1)/(f+I.k1*(1-I.b+I.b*dl/I.avg))}sc.push([s,i])}
 sc.sort(function(a,b){return b[0]-a[0]||b[1]-a[1]});
 var qs=Array.from(new Set(q)),hits=sc.slice(0,k).map(function(p){var c=I.c[p[1]],pr=qs.filter(function(t){return t in I.tf[p[1]]}).length;return {score:p[0],coverage:pr/Math.max(qs.length,1),s:c.s,p:c.p,t:c.t}});
 return {q:q,hits:hits}}
function answerable(r){return !!(r.hits.length&&r.q.length&&r.hits[0].score>=MIN_SCORE&&r.hits[0].coverage>=MIN_COVERAGE)}
