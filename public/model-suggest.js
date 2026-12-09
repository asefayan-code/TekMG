(function(){
var FUJ='https://tekmg.com/LensRepair/Lens.aspx',seq=0,tm=0,known={},went=false;
function isModel(e){return e&&e.matches&&e.matches('#esModel,input[name=equip_model]')}
function isBrand(e){return e&&e.matches&&e.matches('#esBrand,input[data-brand]')}
function brandList(el){try{return JSON.parse(el.getAttribute('data-brands')||'[]')}catch(x){return[]}}
function brandInput(el){if(el.id==='esModel')return document.getElementById('esBrand');var f=el.closest('[data-item]');return f&&f.querySelector('[data-brand]')}
function atEnd(el){return el.selectionStart===el.value.length&&el.selectionEnd===el.value.length}
function starts(full,q){return full.length>q.length&&full.toLowerCase().indexOf(q.toLowerCase())===0}
function complete(el,q,full){
if(el.value!==q||document.activeElement!==el||!atEnd(el))return;
el.value=full;el.setSelectionRange(q.length,full.length)}
function ask(el,q){
var n=++seq,u='/api/model-suggest?q='+encodeURIComponent(q),b=brandInput(el);
b=b?b.value.trim():'';if(b)u+='&brand='+encodeURIComponent(b);
fetch(u,{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
if(n!==seq)return;var it=j.items||[],i,hit=null;
for(i=0;i<it.length;i++){known[it[i].m.toLowerCase()]=it[i].b;if(!hit&&starts(it[i].m,q))hit=it[i]}
if(hit)complete(el,q,hit.m)}).catch(function(){})}
function guess(e){
var el=e.target,q,full;
if(!isBrand(el)&&!isModel(el))return;
el.setAttribute('autocomplete','off');
var typed=el._typed||'',v=el.value;
el._typed=v;
if(v.length<=typed.length||!atEnd(el)||!v.trim())return;
q=v;
if(isBrand(el)){
var l=brandList(el),i;
for(i=0;i<l.length;i++){if(starts(l[i],q)){full=l[i];break}}
if(full)complete(el,q,full);
return}
clearTimeout(tm);tm=setTimeout(function(){ask(el,q)},120)}
function toFujinon(el){
if(went||!isBrand(el))return;
if(el.value.trim().toLowerCase()==='fujinon'){went=true;window.location.href=FUJ}}
document.addEventListener('input',guess);
document.addEventListener('keydown',function(e){
var el=e.target;if(!isBrand(el)&&!isModel(el))return;
var sel=el.selectionStart!==el.selectionEnd;
if(e.key==='Enter'){
if(sel){e.preventDefault();var n=el.value.length;el.setSelectionRange(n,n);el._typed=el.value}
if(isBrand(el)){toFujinon(el)}}
else if(e.key==='Escape'&&sel){el.value=el.value.slice(0,el.selectionStart);el._typed=el.value}});
document.addEventListener('change',function(e){
var el=e.target;
if(isModel(el)){
var b=brandInput(el),hit=known[el.value.trim().toLowerCase()];
if(b&&hit&&!b.disabled&&!b.value.trim()){b.value=hit;toFujinon(b)}}
else toFujinon(el)});
document.addEventListener('focusout',function(e){toFujinon(e.target)});
})();
