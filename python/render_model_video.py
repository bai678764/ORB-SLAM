#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_model_video.py — 从"室内三维模型"的几何定义渲染一段配套漫游视频

用与 docs/室内三维模型.html (Three.js) 完全相同的房间尺寸与家具配色，
通过画家算法逐帧渲染，相机绕房间环绕一圈。
这样得到的视频与 3D 模型是同一个场景，天然配套。

输出:
  model_walkthrough.mp4   配套漫游视频
  frame_*.jpg             若干帧样例

用法:
  python3 python/render_model_video.py --out synthetic_dataset/model_video
"""
import argparse
import math
from pathlib import Path

import cv2
import numpy as np

W, H = 960, 540
RW, RD, RH = 7.0, 6.0, 3.2   # 房间宽/深/高（与 Three.js 一致）

# 场景图元：每个 = (顶点Nx3, 颜色BGR)。画家算法按深度排序绘制
FACES = []


def add_box(cx, cy, cz, w, h, d, color):
    x0,x1=cx-w/2,cx+w/2; y0,y1=cy-d/2,cy+d/2; z0,z1=cz-h/2,cz+h/2
    v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
       (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    fs=[([0,1,2,3],0.55),([4,5,6,7],1.0),([0,1,5,4],0.7),
        ([2,3,7,6],0.8),([0,3,7,4],0.85),([1,2,6,5],0.75)]
    for idx,shade in fs:
        c=tuple(int(channel*shade) for channel in color)
        FACES.append((np.array([v[i] for i in idx],float),c))


def add_quad(pts, color):
    FACES.append((np.array(pts,float),color))


def build_scene():
    FACES.clear()
    # 地板（木色）
    add_quad([(-RW/2,-RD/2,0),(RW/2,-RD/2,0),(RW/2,RD/2,0),(-RW/2,RD/2,0)],(110,140,176))
    # 地毯
    add_quad([(-1.7,-0.9,0.01),(1.7,-0.9,0.01),(1.7,1.5,0.01),(-1.7,1.5,0.01)],(60,68,168))
    # 墙（米色）
    add_quad([(-RW/2,-RD/2,0),(RW/2,-RD/2,0),(RW/2,-RD/2,RH),(-RW/2,-RD/2,RH)],(210,224,232))
    add_quad([(-RW/2,RD/2,0),(RW/2,RD/2,0),(RW/2,RD/2,RH),(-RW/2,RD/2,RH)],(200,214,224))
    add_quad([(-RW/2,-RD/2,0),(-RW/2,RD/2,0),(-RW/2,RD/2,RH),(-RW/2,-RD/2,RH)],(198,212,222))
    add_quad([(RW/2,-RD/2,0),(RW/2,RD/2,0),(RW/2,RD/2,RH),(RW/2,-RD/2,RH)],(205,218,228))
    # 窗户
    add_quad([(-2.9,-RD/2+0.02,1.0),(-0.9,-RD/2+0.02,1.0),(-0.9,-RD/2+0.02,2.7),(-2.9,-RD/2+0.02,2.7)],(200,235,255))
    add_box(-1.9,0,-RD/2+0.05,2.0,1.7,0.06,(230,236,240))
    # 挂画
    for x in (0.8,1.8,2.8):
        add_box(x,0,-RD/2+0.06,0.7,0.55,0.05,(110,140,200))
    # 沙发（左）
    add_box(-2.1,0,-0.4,2.3,0.4,0.95,(130,105,125))
    add_box(-2.1,0,-0.8,2.3,0.75,0.22,(115,92,112))
    add_box(-3.15,0,-0.4,0.22,0.55,0.95,(115,92,112))
    add_box(-1.05,0,-0.4,0.22,0.55,0.95,(115,92,112))
    add_box(-2.6,0,-0.35,0.95,0.16,0.8,(153,128,150))
    add_box(-1.6,0,-0.35,0.95,0.16,0.8,(153,128,150))
    # 抱枕
    add_box(-2.8,0,-0.68,0.4,0.4,0.14,(90,112,200))
    add_box(-1.4,0,-0.68,0.4,0.4,0.14,(96,166,216))
    # 茶几
    add_box(0,0,0.4,1.5,0.08,0.8,(60,95,138))
    for dx in (-0.65,0.65):
        for dy in (-0.3,0.3):
            add_box(dx,0,0.4+dy,0.07,0.42,0.07,(48,74,107))
    add_box(-0.4,0,0.4,0.2,0.28,0.2,(208,196,181))
    # 书架（右）
    add_box(2.9,0,-1.4,1.4,2.2,0.35,(64,98,138))
    bcolors=[(78,91,194),(168,123,79),(74,160,208),(107,155,106),(155,107,155),(138,138,90),(90,138,201)]
    for r in range(4):
        y=0.35+r*0.55
        add_box(2.9,y,-1.4,1.3,0.04,0.32,(120,90,160))
        for b in range(7):
            add_box(2.3+b*0.17,y+0.18,-1.4,0.12,0.3,0.24,bcolors[(b+r)%7])
    # 盆栽
    for px,pz in [(-2.7,2.2),(2.6,2.3)]:
        add_box(px,0,pz,0.4,0.36,0.4,(79,113,181))
        for k in range(5):
            a=k/5*math.pi*2
            add_box(px+math.cos(a)*0.12,0.6+k*0.06,pz+math.sin(a)*0.12,0.28,0.3,0.28,(82,143,90))
    # 电视柜 + 电视（前墙）
    add_box(0,0,RD/2-0.5,2.2,0.45,0.45,(66,90,122))
    add_box(0,1.35,RD/2-0.45,1.8,1.05,0.06,(51,45,42))
    add_quad([(-0.85,RD/2-0.41,0.9),(0.85,RD/2-0.41,0.9),(0.85,RD/2-0.41,1.8),(-0.85,RD/2-0.41,1.8)],(138,106,58))


def render(cam_pos, target, fov=55):
    """画家算法渲染一帧。"""
    img=np.full((H,W,3),235,dtype=np.uint8)
    forward=np.array(target)-np.array(cam_pos); forward/=np.linalg.norm(forward)
    up0=np.array([0,0,1])
    right=np.cross(forward,up0); right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    f=0.5*H/math.tan(math.radians(fov)/2)
    cam=np.array(cam_pos,float)

    items=[]
    for verts,color in FACES:
        vc=(verts-cam)@np.stack([right,up,forward],axis=1)  # 转相机坐标
        if np.any(vc[:,2]<=0.05):
            continue
        u=f*vc[:,0]/vc[:,2]+W/2
        v=-f*vc[:,1]/vc[:,2]+H/2
        depth=vc[:,2].mean()
        # 背面剔除（屏幕投影面积）
        area=0.5*abs(np.dot(u-np.roll(u,1),np.roll(v,1)-v))
        if area<1: continue
        items.append((depth,np.stack([u,v],axis=1).astype(np.int32),color))
    items.sort(key=lambda x:-x[0])
    for _,uv,c in items:
        cv2.fillConvexPoly(img,uv,c,lineType=cv2.LINE_AA)
    return img


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',default='synthetic_dataset/model_video')
    ap.add_argument('--frames',type=int,default=360)
    args=ap.parse_args()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)

    build_scene()
    print(f"场景图元: {len(FACES)} 个面")

    video=out/'model_walkthrough.mp4'
    writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),30,(W,H))
    for i in range(args.frames):
        t=i/args.frames
        ang=2*math.pi*t
        # 相机在房间内靠边环绕，俯视中心，能看到地板/家具/墙
        R=2.6
        cam=[R*math.cos(ang), R*math.sin(ang), 2.3+0.3*math.sin(ang*2)]
        target=[0,0,0.9]
        writer.write(render(cam,target))
        if (i+1)%90==0: print(f"  渲染 {i+1}/{args.frames}")
        if i in (0,args.frames//4,args.frames//2,args.frames*3//4):
            cv2.imwrite(str(out/f'frame_{i:03d}.jpg'),render(cam,target))  # cam/target 为当前帧值
    writer.release()
    print("="*56)
    print(f"配套视频: {video}  ({args.frames}帧/30fps={args.frames/30:.0f}秒)")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
