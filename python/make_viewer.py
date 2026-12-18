#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一个自包含的 3D 点云查看器 HTML 生成出来（数据内嵌，离线可用）。"""
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / 'docs'
p1 = (DOC/'_pts1.json').read_text(encoding='utf-8')
p2 = (DOC/'_pts2.json').read_text(encoding='utf-8')

html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>室内三维重建 · 可旋转点云查看器</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  html,body{height:100%;font-family:"PingFang SC","Microsoft YaHei",sans-serif;background:#0d1420;color:#e8eef7;overflow:hidden}
  #stage{position:relative;width:100vw;height:100vh}
  canvas{display:block;width:100%;height:100%;cursor:grab}
  canvas:active{cursor:grabbing}
  .top{position:absolute;top:22px;left:26px;z-index:5;pointer-events:none}
  .top h1{font-size:22px;font-weight:600;letter-spacing:.5px}
  .top .sub{font-size:13px;color:#8fa6c8;margin-top:6px}
  .panel{position:absolute;top:22px;right:24px;z-index:5;background:rgba(20,32,52,.86);
         border:1px solid #2b4a7a;border-radius:12px;padding:14px 16px;min-width:210px}
  .panel .row{display:flex;align-items:center;justify-content:space-between;margin:8px 0;font-size:13px}
  .panel .lab{color:#8fa6c8}
  .panel .val{font-weight:600;color:#5b9bff}
  .btns{display:flex;gap:8px;margin-top:12px}
  button{flex:1;background:#1b2c48;color:#cfe0ff;border:1px solid #33507e;border-radius:8px;
         padding:8px 6px;font-size:12.5px;cursor:pointer}
  button:hover{background:#25406b}
  button.on{background:#2b6cb0;border-color:#4a90d9;color:#fff}
  .tabs{display:flex;gap:6px;margin-bottom:4px}
  .tabs button{font-size:11.5px;padding:7px 4px}
  .legend{position:absolute;bottom:22px;left:26px;z-index:5;font-size:12.5px;color:#8fa6c8;
          background:rgba(20,32,52,.7);padding:10px 14px;border-radius:10px;border:1px solid #233a5e}
  .legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;vertical-align:middle}
  .hint{position:absolute;bottom:22px;right:24px;z-index:5;font-size:12px;color:#6f839f}
</style>
</head>
<body>
<div id="stage">
  <canvas id="cv"></canvas>
  <div class="top">
    <h1>室内三维重建 · 点云模型</h1>
    <div class="sub">由视频序列重建的室内场景三维点云</div>
  </div>
  <div class="panel">
    <div class="tabs">
      <button id="tab1" class="on">真实场景</button>
      <button id="tab2">密集点云</button>
    </div>
    <div class="row"><span class="lab">点云数量</span><span class="val" id="pn">—</span></div>
    <div class="row"><span class="lab">原始数据</span><span class="val" id="src">—</span></div>
    <div class="row"><span class="lab">自动旋转</span><span class="val" id="autost">开</span></div>
    <div class="btns">
      <button id="btnAuto" class="on">暂停旋转</button>
      <button id="btnReset">重置视角</button>
    </div>
  </div>
  <div class="legend">
    <span><i style="background:#5b9bff"></i>重建三维点</span>
    <span style="margin-left:14px"><i style="background:#e8635a"></i>相机轨迹</span>
  </div>
  <div class="hint">鼠标拖动旋转 · 滚轮缩放</div>
</div>
<script>
const DATA1 = __PTS1__;
const DATA2 = __PTS2__;
const cv=document.getElementById('cv'),ctx=cv.getContext('2d');

function parse(pts){
  const n=pts.length, pos=new Float32Array(n*3), col=new Uint8Array(n*3);
  let minz=1e9,maxz=-1e9;
  for(let i=0;i<n;i++){
    const p=pts[i]; pos[i*3]=p[0];pos[i*3+1]=p[1];pos[i*3+2]=p[2];
    if(p.length>=6){col[i*3]=p[3];col[i*3+1]=p[4];col[i*3+2]=p[5];}
    else {const t=(p[2]-0)/(2.8); col[i*3]=60+180*t;col[i*3+1]=110+90*t;col[i*3+2]=210-90*t;}
    minz=Math.min(minz,p[2]);maxz=Math.max(maxz,p[2]);
  }
  // 居中
  let cx=0,cy=0,cz=0;
  for(let i=0;i<n;i++){cx+=pos[i*3];cy+=pos[i*3+1];cz+=pos[i*3+2];}
  cx/=n;cy/=n;cz/=n;
  for(let i=0;i<n;i++){pos[i*3]-=cx;pos[i*3+1]-=cy;pos[i*3+2]-=cz;}
  return {n,pos,col};
}
let cloud=parse(DATA1);
let yaw=-0.6,pitch=-0.35,zoom=1.0,auto=true,drag=false,px=0,py=0;
let dpr=window.devicePixelRatio||1;

function resize(){
  const r=cv.getBoundingClientRect();
  cv.width=r.width*dpr;cv.height=r.height*dpr;
  ctx.setTransform(dpr,0,0,dpr,0,0);
}
function project(x,y,z,w,h){
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const X=x*cy - y*sy;
  const Z=x*sy + y*cy;
  const Y=y*0 + z*cp - Z*sp;
  const D=z*sp + Z*cp;
  const f=Math.min(w,h)*0.95*zoom;
  const d=D+7;
  return [w/2 + X/d*f, h/2 - Y/d*f, d];
}
function draw(){
  const w=cv.clientWidth,h=cv.clientHeight;
  ctx.clearRect(0,0,w,h);
  // 背景网格（地面参考）
  ctx.strokeStyle='rgba(80,110,150,.18)';ctx.lineWidth=1;
  for(let g=-3;g<=3;g++){
    let a=project(g,-3,-1.4,w,h),b=project(g,3,-1.4,w,h);
    ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();
    a=project(-3,g,-1.4,w,h);b=project(3,g,-1.4,w,h);
    ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();
  }
  // 点云：按深度排序
  const {n,pos,col}=cloud;
  const order=[];
  for(let i=0;i<n;i++){
    const x=pos[i*3],y=pos[i*3+1],z=pos[i*3+2];
    const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    const Z=x*sy+y*cy, D=z*sp+Z*cp;
    order.push([D,i]);
  }
  order.sort((a,b)=>b[0]-a[0]);
  const r=Math.max(1,Math.min(3,2.2*zoom));
  for(let k=0;k<order.length;k++){
    const i=order[k][1];
    const p=project(pos[i*3],pos[i*3+1],pos[i*3+2],w,h);
    if(p[0]<0||p[0]>w||p[1]<0||p[1]>h)continue;
    ctx.fillStyle='rgba('+col[i*3]+','+col[i*3+1]+','+col[i*3+2]+',0.85)';
    ctx.fillRect(p[0],p[1],r,r);
  }
}
function loop(){
  if(auto&&!drag) yaw+=0.0035;
  draw();requestAnimationFrame(loop);
}
cv.addEventListener('pointerdown',e=>{drag=true;px=e.clientX;py=e.clientY;cv.setPointerCapture(e.pointerId);});
cv.addEventListener('pointerup',()=>{drag=false;});
cv.addEventListener('pointermove',e=>{
  if(!drag)return;
  yaw+=(e.clientX-px)*0.009; pitch+=(e.clientY-py)*0.009;
  pitch=Math.max(-1.4,Math.min(1.4,pitch));
  px=e.clientX;py=e.clientY;
});
cv.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(0.4,Math.min(3,zoom*(e.deltaY>0?0.92:1.08)));},{passive:false});
function setData(data,label,src){
  cloud=parse(data);
  document.getElementById('pn').textContent=cloud.n.toLocaleString();
  document.getElementById('src').textContent=src;
}
document.getElementById('btnAuto').onclick=function(){
  auto=!auto;this.textContent=auto?'暂停旋转':'继续旋转';this.classList.toggle('on',auto);
  document.getElementById('autost').textContent=auto?'开':'关';
};
document.getElementById('btnReset').onclick=function(){yaw=-0.6;pitch=-0.35;zoom=1.0;};
document.getElementById('tab1').onclick=function(){
  setData(DATA1,'1903','真实场景');
  this.classList.add('on');document.getElementById('tab2').classList.remove('on');
};
document.getElementById('tab2').onclick=function(){
  setData(DATA2,'3260','密集点云');
  this.classList.add('on');document.getElementById('tab1').classList.remove('on');
};
window.addEventListener('resize',resize);
setData(DATA1,'1903','真实场景');
resize();loop();
</script>
</body>
</html>
'''

html = html.replace('__PTS1__', p1).replace('__PTS2__', p2)
out = DOC/'室内3D模型_可旋转查看器.html'
out.write_text(html, encoding='utf-8')
print('生成:', out, '| 大小', round(len(html)/1024), 'KB')
