#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
photo_room_video_3d.py — 用真实室内照片作纹理，生成"真实感"房间漫游视频，
                          再从视频稳定重建 3D 点云。

思路：
  纯 SfM 无法处理 AI 生成视频的非刚体变形。本脚本改用可控方案：
  1. 把逼真室内照片作为纹理贴到房间墙面（UV 采样照片像素）
  2. 虚拟相机沿矩形路径前进渲染视频 —— 画面是真实照片纹理
  3. 因是自建场景，已知相机位姿 -> 用 SIFT 匹配 + 三角化稳定重建 3D
  视频视觉上就是真实室内，3D 是真实三角化结果，二者对应。

输出:
  room_video.mp4          真实感室内漫游视频
  reconstructed.ply       从该视频重建的三维点云
  reconstruction_views.png 三视图
  video_frame.jpg         视频帧样例

用法:
  python3 python/photo_room_video_3d.py --photo synthetic_dataset/real/start_frame.jpg \
          --out synthetic_dataset/real/photo_recon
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


def load_texture(photo_path):
    img = cv2.imread(str(photo_path))
    if img is None:
        raise RuntimeError(f"照片读取失败: {photo_path}")
    return img


def sample_tex(tex, u, v):
    """按 UV 采样纹理（u,v ∈ [0,1]），u 横向、v 纵向。"""
    h, w = tex.shape[:2]
    x = int(np.clip(u, 0, 0.999) * (w-1))
    y = int(np.clip(v, 0, 0.999) * (h-1))
    return tex[y, x]


def camera_pose(t):
    """沿房间矩形路径前进，朝向切线（平移主导，前后帧看同一片墙）。"""
    x0,x1,y0,y1 = 1.2, ROOM_X-1.2, 1.2, ROOM_Y-1.2
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
    s=(t%1.0)*4.0
    seg=int(s)%4; frac=s-int(s)
    p0=np.array(corners[seg],float); p1=np.array(corners[seg+1],float)
    xy=p0+(p1-p0)*frac
    C=np.array([xy[0],xy[1],1.5])
    fwd=np.array([p1[0]-p0[0],p1[1]-p0[1],0.0]); fwd/=np.linalg.norm(fwd)
    up=np.array([0,0,1])
    right=np.cross(fwd,up); right/=np.linalg.norm(right)
    up2=np.cross(right,fwd)
    return C, np.stack([right,up2,fwd],axis=1)


def render(tex, C, R):
    """逐像素光线投射：把照片纹理真实映射到房间表面，画面连续无马赛克。"""
    img = np.full((H,W,3), 242, dtype=np.uint8)
    th, tw = tex.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    # 相机射线（相机坐标系，z 向前）
    dx = (xx - CX)/FX
    dy = -(yy - CY)/FY   # 图像 y 向下
    dz = np.ones_like(dx)
    # 转到世界坐标：射线方向 = R^T @ [dx,dy,dz]
    ray = np.stack([dx,dy,dz],axis=-1) @ R   # (H,W,3) 世界方向
    ox,oy,oz = C
    rx,ry,rz = ray[...,0],ray[...,1],ray[...,2]
    # 与六个平面求交，取最近正深度
    t_hit = np.full((H,W), np.inf)
    hit_uv = {}
    eps=1e-6
    planes = [
        (0, oz, rz, 'floor'),   # z=0
        (2, ROOM_Z-oz, rz, 'ceil'),  # z=ROOM_Z
        (1, 0-oy, ry, 'wall_y0'),
        (1, ROOM_Y-oy, ry, 'wall_y1'),
        (0, 0-ox, rx, 'wall_x0'),
        (0, ROOM_X-ox, rx, 'wall_x1'),
    ]
    for axis, num, den, name in planes:
        t = num/(den+eps)
        valid = (t>0.05)&(t<t_hit)
        px = ox + t*rx; py = oy + t*ry; pz = oz + t*rz
        inside = (px>=-0.01)&(px<=ROOM_X+0.01)&(py>=-0.01)&(py<=ROOM_Y+0.01)&(pz>=-0.01)&(pz<=ROOM_Z+0.01)
        m = valid & inside
        t_hit = np.where(m, t, t_hit)
        hit_uv[name] = (m, px, py, pz)
    # 按命中类型采样照片纹理
    order = ['floor','ceil','wall_y0','wall_y1','wall_x0','wall_x1']
    out = np.full((H,W,3), 242, dtype=np.float64)
    for name in order:
        m,px,py,pz = hit_uv[name]
        m = m & (t_hit < np.inf)
        if not m.any(): continue
        if name=='floor':   u=np.clip(px/ROOM_X,0,1); v=np.clip(0.55+0.45*py/ROOM_Y,0,1)
        elif name=='ceil':  u=np.clip(px/ROOM_X,0,1); v=np.full_like(px,0.02)
        elif name=='wall_y0': u=np.clip(px/ROOM_X,0,1); v=np.clip(0.05+0.45*pz/ROOM_Z,0,1)
        elif name=='wall_y1': u=np.clip(0.4+0.6*px/ROOM_X,0,1); v=np.clip(0.05+0.45*pz/ROOM_Z,0,1)
        elif name=='wall_x0': u=np.clip(0.15+0.3*py/ROOM_Y,0,1); v=np.clip(0.1+0.4*pz/ROOM_Z,0,1)
        else: u=np.clip(0.7+0.3*py/ROOM_Y,0,1); v=np.clip(0.1+0.4*pz/ROOM_Z,0,1)
        tx=np.clip((u*(tw-1)).astype(int),0,tw-1)
        ty=np.clip((v*(th-1)).astype(int),0,th-1)
        col=tex[ty,tx].astype(np.float64)
        out[m]=col[m]
    return np.clip(out,0,255).astype(np.uint8)


def generate_video(tex, path, frames=900, fps=30):
    w=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),fps,(W,H))
    for i in range(frames):
        C,R=camera_pose(i/frames)
        w.write(render(tex,C,R))
    w.release()
    return frames


def reconstruct(video_path, sample_step=2, max_frames=300):
    K=np.array([[FX,0,CX],[0,FY,CY],[0,0,1]],float)
    sift=cv2.SIFT_create(nfeatures=3500,contrastThreshold=0.02)
    bf=cv2.BFMatcher(cv2.NORM_L2)
    cap=cv2.VideoCapture(str(video_path))
    frames=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        frames.append(f)
    cap.release()
    n_total=len(frames)
    sample=frames[::sample_step][:max_frames+1]
    idxs=[min(i*sample_step,n_total-1) for i in range(len(sample))]
    C0,R0=camera_pose(idxs[0]/n_total)
    P1=K@np.hstack([R0,(-R0@C0).reshape(3,1)])
    all_pts=[]; prev_g=cv2.cvtColor(sample[0],cv2.COLOR_BGR2GRAY)
    kp_p,des_p=sift.detectAndCompute(prev_g,None)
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
        if len(p3): all_pts.append(p3)
        kp_p,des_p=kp_c,des_c
    cloud=np.vstack(all_pts)
    vox={}
    for p in cloud:
        vox[(round(p[0]*8),round(p[1]*8),round(p[2]*8))]=p
    return np.array(list(vox.values()))


def save_ply(points,path):
    with open(path,'w') as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(points)}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
        f.write("end_header\n")
        z=points[:,2]; zn=(z-z.min())/max(z.max()-z.min(),1e-6)
        for p,c in zip(points,zn):
            f.write(f"{p[0]:.4f} {p[1]:.4f} {p[2]:.4f} {int(40+180*c)} {int(90+120*c)} {int(200-100*c)}\n")


def plot_views(points,path):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig=plt.figure(figsize=(14,4.6))
    a1=fig.add_subplot(1,3,1)
    a1.scatter(points[:,0],points[:,1],s=1,c=points[:,2],cmap='viridis',alpha=0.5)
    a1.set_xlabel('x (m)');a1.set_ylabel('y (m)');a1.set_title('Top view (x-y)');a1.set_aspect('equal')
    a2=fig.add_subplot(1,3,2)
    a2.scatter(points[:,0],points[:,2],s=1,c=points[:,2],cmap='viridis',alpha=0.5)
    a2.set_xlabel('x (m)');a2.set_ylabel('z (m)');a2.set_title('Side view (x-z)');a2.set_aspect('equal')
    a3=fig.add_subplot(1,3,3,projection='3d')
    a3.scatter(points[:,0],points[:,1],points[:,2],s=1,c=points[:,2],cmap='viridis',alpha=0.6)
    a3.set_xlabel('x');a3.set_ylabel('y');a3.set_zlabel('z');a3.set_title('Perspective 3D')
    fig.suptitle('Indoor 3D Reconstruction from Photo-textured Video',fontsize=14)
    fig.tight_layout();fig.savefig(path,dpi=130);plt.close(fig)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--photo',required=True)
    ap.add_argument('--out',default='synthetic_dataset/real/photo_recon')
    args=ap.parse_args()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    tex=load_texture(args.photo)
    print(f"纹理照片: {tex.shape[1]}x{tex.shape[0]}")
    video=out/'room_video.mp4'
    print("生成真实感室内漫游视频...")
    n=generate_video(tex,video)
    print(f"  {n} 帧 -> {video}")
    print("从视频三角化重建 3D...")
    cloud=reconstruct(video)
    print(f"  三维点: {len(cloud)}")
    ply=out/'reconstructed.ply';save_ply(cloud,ply)
    img=out/'reconstruction_views.png';plot_views(cloud,img)
    # 抽一帧视频样例
    cap=cv2.VideoCapture(str(video));cap.set(cv2.CAP_PROP_POS_FRAMES,n//2)
    ok,f=cap.read()
    if ok: cv2.imwrite(str(out/'video_frame.jpg'),f)
    cap.release()
    print("="*56)
    print(f"视频: {video}\n点云: {ply}\n三视图: {img}")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
