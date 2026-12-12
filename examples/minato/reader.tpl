<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>三千影录 · 录音提词</title>
<style>
*{box-sizing:border-box}body{margin:6vh auto;padding:0 5vw;max-width:1040px;background:#111820;color:#f2f4f8;font:16px/1.6 system-ui,sans-serif}
nav{display:flex;flex-wrap:wrap;align-items:center;gap:12px}a,small,time{color:#a2dfed;font-variant-numeric:tabular-nums}
a{margin-right:auto}button,select{background:#233444;border:1px solid #456173;color:#eef6ff;padding:8px;border-radius:6px;font:inherit;cursor:pointer}
select{max-width:100%}h1{font-size:clamp(20px,3vw,30px);margin:32px 0 0}
#text{font-size:clamp(24px,3.5vw,38px);font-weight:600;line-height:1.7;min-height:32vh;margin:24px 0}
#cut{color:#b5c6d9}input{width:100%;accent-color:#96deed;margin:20px 0}#play{background:#96deed;color:#111820;min-width:88px}
</style>
<nav><a href="index.html">← 返回复盘</a><a href="narration.txt" download>下载口播稿</a><select id="list" aria-label="选段"></select></nav>
<h1 id="title"></h1>
<p id="text" aria-live="polite"></p>
<p id="cut"></p>
<input id="pos" type="range" min="0" step="0.01" value="0" aria-label="成片时间">
<nav><button id="prev">上一段</button><button id="play">开始</button><button id="next">下一段</button><time></time></nav>
<p><small>这里显示成片时间。空格暂停，左右方向键跳段。仅供试读，不含录音。</small></p>
<script>
const scenes=__STORY__;
const el=id=>document.getElementById(id), pos=el('pos'), list=el('list');
const lengthSec=scenes[scenes.length-1].end;
pos.max=lengthSec;
function stamp(t){return Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')}
scenes.forEach(s=>list.add(new Option(stamp(s.start)+'　'+s.label)));
let index=-1, playing=false, base=0;
function display(t){
  pos.value=t;
  const j=scenes.findIndex(x=>t<x.end);
  const i=j<0?scenes.length-1:j;
  if(index!==i){
    index=list.selectedIndex=i;
    el('title').textContent=scenes[i].label;
    el('text').textContent=scenes[i].vo;
    el('cut').textContent=scenes[i].cut;
  }
  document.querySelector('time').textContent=stamp(t)+' / '+stamp(lengthSec);
}
function go(t){base=performance.now()-t*1000;display(t)}
function step(dir){go(scenes[Math.max(0,Math.min(scenes.length-1,index+dir))].start)}
function tick(){
  if(!playing)return;
  const t=Math.min(lengthSec,(performance.now()-base)/1000);
  display(t);
  if(t>=lengthSec){playing=false;el('play').textContent='重播'}
  else requestAnimationFrame(tick);
}
el('play').onclick=()=>{
  playing=!playing; el('play').textContent=playing?'暂停':'继续';
  if(playing){go(+pos.value>=lengthSec?0:+pos.value);tick()}
};
list.onchange=()=>go(scenes[list.selectedIndex].start);
pos.oninput=()=>go(+pos.value);
el('prev').onclick=()=>step(-1);
el('next').onclick=()=>step(1);
document.onkeydown=e=>{
  if(e.target.matches('select,input'))return;
  if(e.code==='Space'){e.preventDefault();el('play').click()}
  if(e.key==='ArrowLeft'||e.key==='ArrowRight')step(e.key==='ArrowLeft'?-1:1);
};
display(0);
</script>
</html>
