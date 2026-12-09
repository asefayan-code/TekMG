(function(){
var a=document.getElementById('stA1');if(!a)return;
var C=document.getElementById('stCity'),S=document.getElementById('stState'),Z=document.getElementById('stZip'),seq=0,tm=0;
function atEnd(){return a.selectionStart===a.value.length&&a.selectionEnd===a.value.length}
function mine(e){return e.getAttribute('data-auto')==='1'}
function put(e,v){if(e.value&&!mine(e))return;e.value=v||'';e.setAttribute('data-auto',v?'1':'0')}
[C,S,Z].forEach(function(e){e.addEventListener('input',function(){e.setAttribute('data-auto','0')})});
function same(l,k){for(var i=1;i<l.length;i++)if(l[i][k]!==l[0][k])return false;return true}
function apply(q,l){var it=l[0],ok=same(l,'c')&&same(l,'s');
if(a.value!==q||document.activeElement!==a)return;
if(it.a.length>q.length&&it.a.toLowerCase().indexOf(q.toLowerCase())===0&&atEnd()){a.value=it.a;a.setSelectionRange(q.length,it.a.length)}
if(ok){put(C,it.c);put(S,it.s);put(Z,same(l,'z')?it.z:'')}}
function ask(q){
var n=++seq,u='/api/address-suggest?q='+encodeURIComponent(q);
if(C.value&&!mine(C))u+='&city='+encodeURIComponent(C.value);
if(S.value&&!mine(S))u+='&state='+encodeURIComponent(S.value);
fetch(u,{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
if(n!==seq)return;var l=j.items||[];
if(l.length)apply(q,l);else{put(C,'');put(S,'');put(Z,'')}}).catch(function(){})}
a.addEventListener('input',function(){
var typed=a._typed||'',v=a.value;a._typed=v;
if(v.length<=typed.length||!atEnd()||v.trim().length<4)return;
clearTimeout(tm);tm=setTimeout(function(){ask(v)},200)});
a.addEventListener('keydown',function(e){
var sel=a.selectionStart!==a.selectionEnd;
if(e.key==='Enter'&&sel){e.preventDefault();var n=a.value.length;a.setSelectionRange(n,n);a._typed=a.value}
else if(e.key==='Escape'&&sel){a.value=a.value.slice(0,a.selectionStart);a._typed=a.value}});
})();
