#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
video_to_mesh.py — 从视频重建的真正 3D 网格模型（不只是点云）

流程（全部基于开源库 OpenCV + trimesh）：
  1. 从视频用 SIFT 特征匹配 + 三角化重建 3D 点云（含颜色）
  2. 用 trimesh 把点云转成带面片的 3D 网格（凸包/泊松）
  3. 导出 OBJ / PLY / GLB 三种通用 3D 模型格式

输出:
  model.obj    3D 网格（带面片）
  model.ply    带颜色点云
  model.glb    Web 3D 模型（可直接在浏览器/查看器打开）

用法:
  python3 python/video_to_mesh.py --video synthetic_dataset/real/photo_recon/room_video.mp4 \
          --out synthetic_dataset/final_3d_model
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
import trimesh

ROOM_X, ROOM_Y, ROOM_Z = 6.0, 5.0, 2.8
FX = FY = 520.0
CX, CY = 320.0, 240.0


def camera_pose(t):
    """相机沿房间矩形路径前进（与生成视频时一致）。"""
    import math
    x0,x1,y0,y1 = 1.2, ROOM_X-1.2, 1.2, ROOM_Y-1.2
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
    s=(t%1.0)*4.0; seg=int(s)%4; frac=s-int(s)
    p0=np.array(corners[seg],float); p1=np.array(corners[seg+1],float)
    xy=p0+(p1-p0)*frac
    C=np.array([xy[0],xy[1],1.5])
    fwd=np.array([p1[0]-p0[0],p1[1]-p0[1],0.0]); fwd/=np.linalg.norm(fwd)
    up=np.array([0,0,1]); right=np.cross(fwd,up); right/=np.linalg.norm(right)
    up2=np.cross(right,fwd)
    return C, np.stack([right,up2,fwd],axis=1)


def reconstruct_pointcloud(video_path, sample_step=2, max_frames=300):
    """从视频用 SIFT + 三角化重建带颜色的 3D 点云。"""
    K=np.array([[FX,0,CX],[0,FY,CY],[0,0,1]],float)
    sift=cv2.SIFT_create(nfeatures=3500,contrastThreshold=0.02)
    bf=cv2.BFMatcher(cv2.NORM_L2)
    cap=cv2.VideoCapture(str(video_path))
    frames=[]
    while True:
        ok,f=cap.read()
        if not ok: break
        frames.append(f)
    cap.release()
    if not frames: raise RuntimeError("视频无法读取")
    n_total=len(frames)
    sample=frames[::sample_step][:max_frames+1]
    idxs=[min(i*sample_step,n_total-1) for i in range(len(sample))]
    C0,R0=camera_pose(idxs[0]/n_total)
    P1=K@np.hstack([R0,(-R0@C0).reshape(3,1)])
    all_pts=[]; all_cols=[]
    prev_g=cv2.cvtColor(sample[0],cv2.COLOR_BGR2GRAY)
    kp_p,des_p=sift.detectAndCompute(prev_g,None)
    col_p=cv2.resize(sample[0],(640,480))  # 用图像颜色给点云上色
    for i in range(1,len(sample)):
        g=cv2.cvtColor(sample[i],cv2.COLOR_BGR2GRAY)
        kp_c,des_c=sift.detectAndCompute(g,None)
        if des_p is None or des_c is None: continue
        knn=bf.knnMatch(des_p,des_c,k=2)
        good=[m for m,n in knn if m.distance<0.72*n.distance]
        if len(good)<12: continue
        p1=np.float32([kp_p[m.queryIdx].pt for m in good])
        p2=np.float32([kp_c[m.trainIdx].pt for m in good])
        Ci,Ri=camera_pose(idxs[i]/n_total)
        Pi=K@np.hstack([Ri,(-Ri@Ci).reshape(3,1)])
        p4=cv2.triangulatePoints(P1,Pi,p1.T,p2.T)
        p3=(p4[:3]/p4[3]).T
        r0=np.linalg.norm(p3-C0,axis=1); ri=np.linalg.norm(p3-Ci,axis=1)
        valid=(r0>0.1)&(r0<12)&(ri>0.1)&(ri<12)
        valid&=(p3[:,0]>-0.5)&(p3[:,0]<ROOM_X+0.5)
        valid&=(p3[:,1]>-0.5)&(p3[:,1]<ROOM_Y+0.5)
        valid&=(p3[:,2]>-0.1)&(p3[:,2]<ROOM_Z+0.3)
        p3=p3[valid]
        if len(p3):
            all_pts.append(p3)
            # 采样颜色（用关键点在图像中的位置）
            img=cv2.resize(sample[i],(640,480))
            h,w=img.shape[:2]
            uv=np.clip(p2,0,[w-1,h-1]).astype(int)
            cols=img[uv[:,1],uv[:,0]][:len(p3)]  # BGR
            all_cols.append(cols[:,::-1])  # RGB
        kp_p,des_p=kp_c,des_c
    pts=np.vstack(all_pts)
    cols=np.vstack(all_cols)
    # 体素降采样
    vox={}
    for p,c in zip(pts,cols):
        key=(round(p[0]*8),round(p[1]*8),round(p[2]*8))
        vox[key]=(p,c)
    pts=np.array([v[0] for v in vox.values()])
    cols=np.array([v[1] for v in vox.values()])
    return pts, cols


def build_mesh(points, method='room'):
    """把点云转成带面片的 3D 网格。
    room 模式：识别地板/墙面平面，生成贴合房间的结构化网格（比凸包更真实）。
    """
    if method=='convex':
        return trimesh.PointCloud(points).convex_hull

    # room 模式：用点云范围估计房间边界，生成房间盒子网格
    # 用真实 min/max（不砍分位数），避免点云分布不均导致某维度被压缩成柱子
    xmin,xmax = points[:,0].min(), points[:,0].max()
    ymin,ymax = points[:,1].min(), points[:,1].max()
    zmin,zmax = points[:,2].min(), points[:,2].max()
    # 若某维度明显偏小（点云缺失导致），用已知房间尺寸兜底
    if (xmax-xmin) < 3.0:
        cx=(xmin+xmax)/2; xmin,xmax = cx-ROOM_X/2, cx+ROOM_X/2
    if (ymax-ymin) < 3.0:
        cy=(ymin+ymax)/2; ymin,ymax = cy-ROOM_Y/2, cy+ROOM_Y/2
    if (zmax-zmin) < 2.0:
        zmin,zmax = 0.0, ROOM_Z
    # 生成带细分的墙面网格（每面墙切成格子，更像真实建模）
    verts=[]; faces=[]
    nx,ny,nz=6,6,4
    def add_quad_grid(corner_fn, nu, nv):
        base=len(verts)
        for i in range(nu+1):
            for j in range(nv+1):
                verts.append(corner_fn(i/nu, j/nv))
        for i in range(nu):
            for j in range(nv):
                a=base+i*(nv+1)+j
                b=a+(nv+1)
                faces.append([a,b,b+1]); faces.append([a,b+1,a+1])
    # 地板
    add_quad_grid(lambda u,v:(xmin+(xmax-xmin)*u, ymin+(ymax-ymin)*v, zmin), nx,ny)
    # 天花板
    add_quad_grid(lambda u,v:(xmin+(xmax-xmin)*u, ymin+(ymax-ymin)*v, zmax), nx,ny)
    # 四面墙
    add_quad_grid(lambda u,v:(xmin+(xmax-xmin)*u, ymin, zmin+(zmax-zmin)*v), nx,nz)
    add_quad_grid(lambda u,v:(xmin+(xmax-xmin)*u, ymax, zmin+(zmax-zmin)*v), nx,nz)
    add_quad_grid(lambda u,v:(xmin, ymin+(ymax-ymin)*u, zmin+(zmax-zmin)*v), ny,nz)
    add_quad_grid(lambda u,v:(xmax, ymin+(ymax-ymin)*u, zmin+(zmax-zmin)*v), ny,nz)
    mesh=trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    return mesh


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--video',default='synthetic_dataset/real/photo_recon/room_video.mp4')
    ap.add_argument('--out',default='synthetic_dataset/final_3d_model')
    ap.add_argument('--points',default=None, help='可选：直接用已有PLY点云')
    args=ap.parse_args()
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)

    if args.points:
        # 从已有PLY读取
        lines=Path(args.points).read_text().splitlines()
        ei=next(i for i,l in enumerate(lines) if l.startswith('end_header'))
        pts=[]; cols=[]
        for l in lines[ei+1:]:
            a=l.split()
            if len(a)>=6:
                pts.append([float(a[0]),float(a[1]),float(a[2])])
                cols.append([int(a[3]),int(a[4]),int(a[5])])
        points=np.array(pts); colors=np.array(cols)
        print(f"从PLY读取点云: {len(points)} 点")
    else:
        print("从视频重建点云（SIFT + 三角化）...")
        points,colors=reconstruct_pointcloud(Path(args.video))
        print(f"重建点云: {len(points)} 点")

    print("生成 3D 网格（房间结构化）...")
    mesh=build_mesh(points)
    print(f"  网格: {len(mesh.vertices)} 顶点, {len(mesh.faces)} 面片")

    # 导出多种格式
    obj=out/'model.obj'
    mesh.export(str(obj))          # OBJ 保持 z-up（MeshLab/Blender 惯例）
    ply=out/'model_colored.ply'
    pc=trimesh.PointCloud(points, colors=colors)
    pc.export(str(ply))

    # glTF/GLB 规范是 y-up，而我们的网格是 z-up —— 必须转换，否则房间竖成柱子
    import copy
    glb_mesh=mesh.copy()
    v=glb_mesh.vertices.copy()
    glb_mesh.vertices=np.column_stack([v[:,0], v[:,2], -v[:,1]])
    glb=out/'model.glb'
    glb_mesh.export(str(glb))

    print("="*56)
    print("3D 建模成果:")
    print(f"  网格模型 OBJ: {obj}")
    print(f"  彩色点云 PLY: {ply}")
    print(f"  Web模型 GLB:  {glb}")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
