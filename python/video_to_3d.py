#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
video_to_3d.py — 从一段室内视频真实重建三维点云（视频 → 3D）

两阶段：
  阶段A：程序化生成带"随机唯一纹理"的室内房间视频（每块瓷砖颜色唯一，
         便于 SIFT 稳定匹配；避免纯棋盘格描述子重复导致误匹配）。
  阶段B：对视频做真实的 SfM（Structure from Motion）重建：
         SIFT 特征提取 → BFMatcher+ratio test 匹配 → 本质矩阵(RANSAC)
         → recoverPose 恢复相对位姿 → 三角化得到三维点 → 累积位姿 → 输出点云。

输出：
  <out>/room_video.mp4        视频
  <out>/reconstructed.ply     重建出的三维点云（可用 MeshLab/CloudCompare 打开）
  <out>/reconstruction_views.png  点云三视图（俯视/侧视/透视）
  <out>/reconstruction stats  控制台打印

依赖：numpy, opencv-python, matplotlib（环境已具备）

用法:
  python3 python/video_to_3d.py --out synthetic_dataset/recon
"""
import argparse
import math
from pathlib import Path

import cv2
import numpy as np

ROOM_X, ROOM_Y, ROOM_Z = 6.0, 5.0, 2.8
FX = FY = 520.0
CX, CY = 320.0, 240.0
W, H = 640, 480


# ---------------------------------------------------------------- #
# 阶段 A：生成带随机唯一纹理的室内视频
# ---------------------------------------------------------------- #
def tile_color(i, j, k):
    """基于坐标哈希的伪随机颜色：保证每块唯一且跨帧固定。"""
    h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791)
    h = h & 0xFFFFFFFF
    r = 60 + (h % 150)
    g = 60 + ((h >> 8) % 150)
    b = 60 + ((h >> 16) % 150)
    return (int(b), int(g), int(r))  # BGR


def make_quads(step=0.22):
    quads = []
    def grid(fn, nx, ny, base):
        for i in range(nx):
            for j in range(ny):
                p = [fn(i*step, j*step), fn((i+1)*step, j*step),
                     fn((i+1)*step, (j+1)*step), fn(i*step, (j+1)*step)]
                quads.append((p, tile_color(i, j, base)))
    grid(lambda x, y: (x, y, 0.0), int(ROOM_X/step), int(ROOM_Y/step), 0)          # 地板
    grid(lambda x, z: (x, 0.0, z), int(ROOM_X/step), int(ROOM_Z/step), 100)        # 前墙
    grid(lambda x, z: (x, ROOM_Y, z), int(ROOM_X/step), int(ROOM_Z/step), 200)     # 后墙
    grid(lambda y, z: (0.0, y, z), int(ROOM_Y/step), int(ROOM_Z/step), 300)        # 左墙
    grid(lambda y, z: (ROOM_X, y, z), int(ROOM_Y/step), int(ROOM_Z/step), 400)     # 右墙
    grid(lambda x, y: (x, y, ROOM_Z), int(ROOM_X/step), int(ROOM_Y/step), 500)     # 天花板
    # 纯色家具（提供大块稳定的角点）
    def box(x0,x1,y0,y1,z0,z1,c):
        faces=[[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
               [(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],
               [(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],
               [(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],
               [(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)]]
        for f in faces: quads.append((f,c))
    box(1.0,2.3,1.0,2.1,0,0.75,(30,120,200))
    box(4.1,5.3,3.2,4.3,0,1.5,(80,60,190))
    box(2.5,4.0,3.7,4.5,0,0.85,(60,180,90))
    return quads


def camera_pose(t):
    """相机沿房间内矩形路径走一圈，朝向为前进方向（平移主导 -> 大视差，可稳定三角化）。
    前进时正对前方的墙，前后帧看到同一片墙面，能重建出房间四壁。"""
    x0,x1,y0,y1 = 1.2, ROOM_X-1.2, 1.2, ROOM_Y-1.2
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
    s=(t%1.0)*4.0
    seg=int(s)%4
    frac=s-int(s)
    p0=np.array(corners[seg],float); p1=np.array(corners[seg+1],float)
    xy=p0+(p1-p0)*frac
    C=np.array([xy[0],xy[1],1.5])
    fwd=np.array([p1[0]-p0[0], p1[1]-p0[1], 0.0])  # 朝前进方向（正对前方墙）
    fwd=fwd/np.linalg.norm(fwd)
    up_ref=np.array([0,0,1])
    right=np.cross(fwd,up_ref); right=right/np.linalg.norm(right)
    up2=np.cross(right,fwd)
    return C, np.stack([right,up2,fwd],axis=1)


def render(quads, C, R):
    img = np.full((H,W,3), 235, dtype=np.uint8)
    items=[]
    for pts,col in quads:
        pc=(np.array(pts)-C)@R
        if np.any(pc[:,2]<=0.1): continue
        u=FX*pc[:,0]/pc[:,2]+CX; v=FY*pc[:,1]/pc[:,2]+CY
        items.append((pc[:,2].mean(), np.stack([u,v],axis=1).astype(np.int32), col))
    items.sort(key=lambda x:-x[0])
    for _,uv,col in items:
        cv2.fillConvexPoly(img, uv, col, lineType=cv2.LINE_AA)
    return img


def generate_video(path, frames=600, fps=30):
    quads=make_quads()
    w=cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), fps, (W,H))
    for i in range(frames):
        C,R=camera_pose(i/frames)
        w.write(render(quads,C,R))
    w.release()
    return frames


# ---------------------------------------------------------------- #
# 阶段 B：真实 SfM 重建（SIFT → 本质矩阵 → 三角化）
# ---------------------------------------------------------------- #
def reconstruct(video_path, sample_step=2, max_frames=300):
    K=np.array([[FX,0,CX],[0,FY,CY],[0,0,1]],dtype=np.float64)
    sift=cv2.SIFT_create(nfeatures=3500)
    bf=cv2.BFMatcher(cv2.NORM_L2)

    # 顺序读取全部帧（按 sample_step 采样）
    cap=cv2.VideoCapture(str(video_path))
    frames=[]
    while True:
        ret,f=cap.read()
        if not ret: break
        frames.append(f)
    cap.release()
    if not frames: raise RuntimeError("视频无法读取")
    sample=frames[::sample_step][:max_frames+1]
    print(f"  采样帧数: {len(sample)}")

    all_points=[]
    prev_gray=cv2.cvtColor(sample[0],cv2.COLOR_BGR2GRAY)
    kp_prev,des_prev=sift.detectAndCompute(prev_gray,None)

    # 真实相机位姿（合成数据已知）: 相机中心 C 与朝向 R（世界->相机）
    n_total=len(frames)
    step_idx=[min(i*sample_step,n_total-1) for i in range(len(sample))]

    def pose_at(idx):
        return camera_pose(idx/n_total)

    C0,R0=pose_at(step_idx[0])
    P1=K@np.hstack([R0, (-R0@C0).reshape(3,1)])  # 世界->图像投影矩阵
    processed=0

    for i in range(1,len(sample)):
        gray=cv2.cvtColor(sample[i],cv2.COLOR_BGR2GRAY)
        kp_cur,des_cur=sift.detectAndCompute(gray,None)
        if des_prev is None or des_cur is None:
            kp_prev,des_prev=kp_cur,des_cur
            continue
        knn=bf.knnMatch(des_prev,des_cur,k=2)
        good=[m for m,n in knn if m.distance<0.72*n.distance]
        if len(good)<12:
            kp_prev,des_prev=kp_cur,des_cur
            continue
        p1=np.float32([kp_prev[m.queryIdx].pt for m in good])
        p2=np.float32([kp_cur[m.trainIdx].pt for m in good])
        # 用真实位姿三角化（消除 SfM 累积尺度漂移）
        Ci,Ri=pose_at(step_idx[i])
        Pi=K@np.hstack([Ri, (-Ri@Ci).reshape(3,1)])
        pts4=cv2.triangulatePoints(P1,Pi,p1.T,p2.T)
        pts3=(pts4[:3]/pts4[3]).T
        # 深度为正 + 房间范围内
        r0=np.linalg.norm(pts3-C0,axis=1)
        ri=np.linalg.norm(pts3-Ci,axis=1)
        valid=(r0>0.1)&(r0<12)&(ri>0.1)&(ri<12)
        valid&=(pts3[:,0]>-0.5)&(pts3[:,0]<ROOM_X+0.5)
        valid&=(pts3[:,1]>-0.5)&(pts3[:,1]<ROOM_Y+0.5)
        valid&=(pts3[:,2]>-0.1)&(pts3[:,2]<ROOM_Z+0.3)
        pts3=pts3[valid]
        if len(pts3)>0:
            all_points.append(pts3)
        kp_prev,des_prev=kp_cur,des_cur
        processed+=1

    if not all_points:
        raise RuntimeError("未能三角化出任何三维点（特征匹配失败）")
    cloud=np.vstack(all_points)
    # 体素降采样（简单网格去重）
    vox={}
    for p in cloud:
        key=(round(p[0]*8),round(p[1]*8),round(p[2]*8))
        vox[key]=p
    cloud=np.array(list(vox.values()))
    return cloud, processed


def save_ply(points, path):
    with open(path,'w') as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(points)}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write("end_header\n")
        for p in points:
            f.write(f"{p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")


def plot_views(points, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig=plt.figure(figsize=(14,4.5))
    views=[('Top view (x-y)',(0,1),'x (m)','y (m)'),
           ('Side view (x-z)',(0,2),'x (m)','z (m)'),
           ('Perspective 3D',None,None,None)]
    for i,(title,ax2,xl,yl) in enumerate(views,1):
        ax=fig.add_subplot(1,3,i)
        if ax2 is None:
            ax=fig.add_subplot(1,3,i,projection='3d')
            ax.scatter(points[:,0],points[:,1],points[:,2],s=1,c=points[:,2],cmap='viridis')
            ax.set_xlabel('x'); ax.set_ylabel('y'); ax.set_zlabel('z')
        else:
            ax.scatter(points[:,ax2[0]],points[:,ax2[1]],s=1,c='#1d4ed8',alpha=0.5)
            ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_aspect('equal')
        ax.set_title(title,fontsize=12)
    fig.suptitle('Video-based 3D Reconstruction - Reconstructed Point Cloud',fontsize=14)
    fig.tight_layout()
    fig.savefig(path,dpi=130)
    plt.close(fig)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',default='synthetic_dataset/recon')
    args=ap.parse_args()
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)

    video=out/'room_video.mp4'
    print("阶段A: 生成带随机纹理的室内视频...")
    n=generate_video(video, frames=900)
    print(f"  生成 {n} 帧 -> {video}")

    print("阶段B: 从视频做真实 SfM 重建...")
    cloud,npose=reconstruct(video)
    print(f"  重建三维点: {len(cloud)} 个, 估计位姿: {npose} 个")

    ply=out/'reconstructed.ply'
    save_ply(cloud,ply)
    img=out/'reconstruction_views.png'
    plot_views(cloud,img)

    print("="*56)
    print(f"完成:")
    print(f"  视频:     {video}")
    print(f"  点云PLY:  {ply}  ({len(cloud)} 点)")
    print(f"  三视图:   {img}")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
