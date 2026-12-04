(function(){
var $=function(i){return document.getElementById(i)},S={kind:'steady',seed:1,on:{snaive:1,hw:1,reg:1},fold:6},cfg,R,rid=0;
var KD={steady:'Flat level, weekly cycle, random noise.',trend:'Level grows about 0.4 a day.',shift:'Level jumps by 45 in the last 45 days.',spiky:'Random promotion spikes on about 1 day in 20.'};
var COL={naive:'#8a8f99',snaive:'#c4452f',mavg:'#b78a00',ses:'#7a4fc4',hw:'#1f6fd0',reg:'#1f8f5f'};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function short(n){return cfg.methods[n].split(' (')[0]}
function kindChips(){$('kinds').innerHTML=Object.keys(cfg.kinds).map(function(k){return '<button type="button" class="chip'+(S.kind===k?' on':'')+'" data-k="'+k+'">'+esc(cfg.kinds[k])+'</button>'}).join('');
 $('kdesc').textContent=KD[S.kind];$('kinds').querySelectorAll('.chip').forEach(function(b){b.onclick=function(){S.kind=b.dataset.k;kindChips();load()}})}
function methChips(){$('methods').innerHTML=Object.keys(cfg.methods).map(function(k){return '<button type="button" class="chip'+(S.on[k]?' on':'')+'" data-k="'+k+'"><span class="dot" style="background:'+COL[k]+'"></span>'+esc(short(k))+'</button>'}).join('');
 $('methods').querySelectorAll('.chip').forEach(function(b){b.onclick=function(){if(S.on[b.dataset.k])delete S.on[b.dataset.k];else S.on[b.dataset.k]=1;methChips();draw()}})}
function avg(a){return a.reduce(function(x,y){return x+y},0)/a.length}
function draw(){if(!R)return;var o=R.origins[S.fold-1],h=R.horizon,y=R.series,from=Math.max(0,o-56),W=360,H=210,pl=34,pr=6,pt=8,pb=20;
 var act=y.slice(o,o+h),vals=y.slice(from,o+h);Object.keys(S.on).forEach(function(k){vals=vals.concat(R.results[k].forecasts[S.fold-1])});
 var lo=Math.min.apply(null,vals),hi=Math.max.apply(null,vals),pad=(hi-lo)*0.08||1;lo=Math.max(0,lo-pad);hi+=pad;
 var n=o+h-from;function X(i){return pl+(i-from)/(n-1)*(W-pl-pr)}function Y(v){return pt+(1-(v-lo)/(hi-lo))*(H-pt-pb)}
 function line(arr,start,c,w,dash){return '<polyline fill="none" stroke="'+c+'" stroke-width="'+w+'" stroke-linejoin="round"'+(dash?' stroke-dasharray="'+dash+'"':'')+' points="'+arr.map(function(v,i){return X(start+i).toFixed(1)+','+Y(v).toFixed(1)}).join(' ')+'"/>'}
 var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Line chart of history, actual values and forecasts">';
 for(var g=0;g<=3;g++){var v=lo+(hi-lo)*g/3;s+='<line x1="'+pl+'" x2="'+(W-pr)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#e1e8e4"/><text x="'+(pl-4)+'" y="'+(Y(v)+3)+'" font-size="9" text-anchor="end" fill="#6b7a74">'+Math.round(v)+'</text>'}
 s+='<rect x="'+X(o)+'" y="'+pt+'" width="'+(X(o+h-1)-X(o))+'" height="'+(H-pt-pb)+'" fill="#0f7b6c" opacity="0.07"/>';
 s+=line(y.slice(from,o),from,'#9aa5a0',1.6);
 s+=line(y.slice(o-1,o+h),o-1,'#14231f',2);
 Object.keys(S.on).forEach(function(k){s+=line([y[o-1]].concat(R.results[k].forecasts[S.fold-1]),o-1,COL[k],2,'5 3')});
 s+='<text x="'+pl+'" y="'+(H-5)+'" font-size="9" fill="#6b7a74">day '+from+'</text><text x="'+(W-pr)+'" y="'+(H-5)+'" font-size="9" text-anchor="end" fill="#6b7a74">day '+(o+h-1)+'</text></svg>';
 $('chart').innerHTML=s;
 $('legend').innerHTML='<span><i style="background:#9aa5a0"></i>history</span><span><i style="background:#14231f"></i>what happened</span>'+Object.keys(S.on).map(function(k){return '<span><i style="background:'+COL[k]+'"></i>'+esc(short(k))+'</span>'}).join('');
 $('ov').textContent=o;$('fv').textContent=S.fold}
function scores(){var ks=Object.keys(cfg.methods),m={};ks.forEach(function(k){m[k]={mae:avg(R.results[k].mae),sm:avg(R.results[k].smape)}});
 var best=ks.reduce(function(a,b){return m[b].mae<m[a].mae?b:a});
 $('scores').innerHTML='<table><tr><th>Method</th><th class="n">MAE</th><th class="n">sMAPE</th></tr>'+ks.map(function(k){return '<tr'+(k===best?' class="best"':'')+'><td>'+esc(cfg.methods[k])+'</td><td class="n">'+m[k].mae.toFixed(1)+'</td><td class="n">'+m[k].sm.toFixed(1)+'%</td></tr>'}).join('')+'</table>'}
function load(){var my=++rid;$('chart').innerHTML='<p class="muted">Loading...</p>';
 fetch('/api/run?kind='+S.kind+'&seed='+S.seed).then(function(r){return r.json()}).then(function(r){if(my!==rid||r.detail)return;R=r;draw();scores()}).catch(function(){$('chart').innerHTML='<p class="err">Could not load. The free server may be waking up.</p>'})}
function bench(){fetch('/api/benchmark').then(function(r){return r.json()}).then(function(b){
 var ks=Object.keys(cfg.methods),h='<p class="muted">Seeds '+b.seeds[0]+' to '+b.seeds[1]+', '+b.folds+' forecasts of '+b.horizon+' days each. Mean sMAPE (lower is better); "wins" counts the seeds where the method had the lowest MAE.</p><div class="tblw"><table><tr><th>Method</th>'+Object.keys(b.by_kind).map(function(k){return '<th class="n">'+esc(k)+'</th>'}).join('')+'</tr>';
 ks.forEach(function(k){h+='<tr><td>'+esc(cfg.methods[k].split(' (')[0])+'</td>'+Object.keys(b.by_kind).map(function(kd){var x=b.by_kind[kd][k];return '<td class="n">'+x.smape.toFixed(1)+'% ('+x.wins+')</td>'}).join('')+'</tr>'});
 $('bench').innerHTML=h+'</table></div>'}).catch(function(){$('bench').innerHTML='<p class="err">Benchmark unavailable.</p>'})}
$('fold').oninput=function(){S.fold=parseInt(this.value,10);draw()};
$('ns').onclick=function(){S.seed=S.seed%9999+1;$('sd').textContent=S.seed;load()};
$('pe').onclick=function(){var a=[],i;for(i=0;i<56;i++)a.push(Math.round(100+i*0.3+[0,-6,-4,-2,3,14,18][i%7]+((i*37)%11-5)));$('pt').value=a.join(', ')};
$('pg').onclick=function(){$('po').innerHTML='<p class="muted">Comparing...</p>';
 fetch('/api/paste',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:$('pt').value,period:parseInt($('pp').value,10)})}).then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(o){
  if(!o.ok){$('po').innerHTML='<p class="err">'+esc(o.j.detail||'Could not compare.')+'</p>';return}
  var j=o.j,ks=Object.keys(j.summary);
  $('po').innerHTML='<p class="muted">'+j.points+' numbers, '+j.folds+' forecasts of '+j.horizon+' steps each. Lowest miss: <b>'+esc(cfg.methods[j.best])+'</b>.</p><div class="tblw"><table><tr><th>Method</th><th class="n">MAE</th><th class="n">sMAPE</th></tr>'+ks.map(function(k){return '<tr'+(k===j.best?' class="best"':'')+'><td>'+esc(cfg.methods[k])+'</td><td class="n">'+j.summary[k].mae.toFixed(1)+'</td><td class="n">'+j.summary[k].smape.toFixed(1)+'%</td></tr>'}).join('')+'</table></div><p class="muted" style="margin-top:10px">Next '+j.horizon+' steps from the best method: '+j.next.join(', ')+'</p>'}).catch(function(){$('po').innerHTML='<p class="err">Could not reach the server.</p>'})};
fetch('/api/config').then(function(r){return r.json()}).then(function(c){cfg=c;kindChips();methChips();load();bench()}).catch(function(){$('chart').innerHTML='<p class="err">The free server is waking up. Reload in a minute.</p>'});
})();
