#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
real_video_to_3d.py — 从一段"真实感"室内视频做纯 SfM 三维重建

与 video_to_3d.py 的区别：真实视频没有相机真值位姿，
因此完全靠 SfM 从图像自身估计：
  SIFT 特征 → BFMatcher+ratio test → 本质矩阵(RANSAC) → recoverPose
  → 累积相机轨迹 → 三角化 → 尺度归一化 → 点云 PLY

输出：
  reconstructed.ply      点云
  reconstruction_views.png  三视图
  camera_trajectory.png  相机轨迹

用法:
  python3 python/real_video_to_3d.py --video synthetic_dataset/real/室内漫游.mp4 \
          --out synthetic_dataset/real/recon
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def estimate_K(w, h):
    """由图像尺寸估算内参（假设水平 FOV≈60°）。"""
    fx = fy = w / (2 * np.tan(np.deg2rad(60) / 2))
    return np.array([[fx, 0, w/2],[0, fy, h/2],[0, 0, 1]], dtype=np.float64)


def reconstruct(video_path, K, max_frames=200, min_matches=20):
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok: break
        frames.append(f)
    cap.release()
    if not frames: raise RuntimeError("视频无法读取")

    h, w = frames[0].shape[:2]
    sift = cv2.SIFT_create(nfeatures=4000, contrastThreshold=0.02)
    bf = cv2.BFMatcher(cv2.NORM_L2)

    # 累积位姿：世界 <- 相机。第一帧为基准
    poses = [np.eye(4)]
    all_points = []
    prev = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    kp_prev, des_prev = sift.detectAndCompute(prev, None)

    for i in range(1, min(len(frames), max_frames)):
        gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
        kp_cur, des_cur = sift.detectAndCompute(gray, None)
        if des_prev is None or des_cur is None:
            continue
        knn = bf.knnMatch(des_prev, des_cur, k=2)
        good = [m for m, n in knn if m.distance < 0.7 * n.distance]
        if len(good) < min_matches:
            continue
        p1 = np.float32([kp_prev[m.queryIdx].pt for m in good])
        p2 = np.float32([kp_cur[m.trainIdx].pt for m in good])

        # 同时尝试本质矩阵与单应矩阵，选内点更多的模型
        E, maskE = cv2.findEssentialMat(p1, p2, K, method=cv2.RANSAC,
                                        prob=0.999, threshold=1.0)
        H, maskH = cv2.findHomography(p1, p2, cv2.RANSAC, 4.0)
        use_h = H is not None and (maskE is None or
                (maskH is not None and maskH.sum() > maskE.sum() * 1.1))
        if use_h:
            # 单应分解：4 组 (R,t,n) 假设，选深度都为正的一组
            okH, Rs, ts, ns = cv2.decomposeHomographyMat(H, K)
            best = None
            if okH:
                for R_h, t_h, n_h in zip(Rs, ts, ns):
                    pts_h = cv2.perspectiveTransform(p1.reshape(-1,1,2), H).reshape(-1,2)
                    # 用三角化深度判断
                    P1 = K @ np.hstack([np.eye(3), np.zeros((3,1))])
                    P2 = K @ np.hstack([R_h, t_h.reshape(3,1)])
                    p4 = cv2.triangulatePoints(P1, P2, p1.T, p2.T)
                    p3 = (p4[:3]/p4[3]).T
                    z1, z2 = p3[:,2], (R_h[2,0]*p3[:,0]+R_h[2,1]*p3[:,1]+R_h[2,2]*p3[:,2]+t_h[2])
                    positive = ((z1>0)&(z2>0)).mean()
                    if best is None or positive > best[0]:
                        best = (positive, R_h, t_h)
            if best is not None and best[0] > 0.5:
                R, t = best[1], best[2]
                mask = maskH
            elif E is not None:
                _, R, t, mask = cv2.recoverPose(E, p1, p2, K, mask=maskE)
            else:
                continue
        elif E is not None:
            _, R, t, mask = cv2.recoverPose(E, p1, p2, K, mask=maskE)
        else:
            continue
        inl = mask.ravel().astype(bool)
        if inl.sum() < 12:
            continue

        # 累积位姿（世界 <- 当前相机）；限制单帧平移量级避免尺度发散
        t_vec = t.ravel()
        tn = np.linalg.norm(t_vec)
        if tn > 1e-6 and tn > 0.08:
            t_vec = t_vec / tn * 0.08  # 每步平移上限
        Twc = poses[-1]
        R_w = Twc[:3,:3] @ R
        t_w = Twc[:3,:3] @ t_vec + Twc[:3,3]
        P1 = K @ np.hstack([np.eye(3), np.zeros((3,1))])
        P2 = K @ np.hstack([R_w, t_w.reshape(3,1)])
        pts4 = cv2.triangulatePoints(P1, P2, p1[inl].T, p2[inl].T)
        pts3 = (pts4[:3] / pts4[3]).T

        # 过滤：两相机前方 + 深度合理
        C1 = np.zeros(3); C2 = -R_w.T @ t_w
        d1 = np.linalg.norm(pts3 - C1, axis=1)
        d2 = np.linalg.norm(pts3 - C2, axis=1)
        cheir = (pts3[:,2] > 0)
        valid = cheir & (d1 > 0.1) & (d1 < 100) & (d2 > 0.1) & (d2 < 100)
        pts3 = pts3[valid]
        if len(pts3) > 0:
            all_points.append(pts3)

        T = np.eye(4); T[:3,:3] = R_w; T[:3,3] = t_w
        poses.append(T)
        kp_prev, des_prev = kp_cur, des_cur

    if not all_points:
        raise RuntimeError("未能三角化出三维点（视频帧间匹配不足，可能运动过大或纹理不足）")

    cloud = np.vstack(all_points)
    # 尺度归一化：把点云主轴缩放到约 5 米（真实房间量级），并记录尺度因子
    span = np.percentile(cloud, 95, axis=0) - np.percentile(cloud, 5, axis=0)
    main_span = max(span)
    scale = 5.0 / main_span if main_span > 1e-6 else 1.0
    cloud = cloud * scale
    traj = np.array([p[:3,3] for p in poses]) * scale
    return cloud, traj, len(poses), scale, (w, h)


def save_ply(points, path):
    with open(path,'w') as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(points)}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
        f.write("end_header\n")
        z = points[:,2]
        zn = (z - z.min()) / max(z.max()-z.min(), 1e-6)
        for p, c in zip(points, zn):
            r = int(40 + 180*c); g = int(90 + 120*c); b = int(200 - 100*c)
            f.write(f"{p[0]:.4f} {p[1]:.4f} {p[2]:.4f} {r} {g} {b}\n")


def plot_results(cloud, traj, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(15, 4.8))
    # 俯视 x-y
    ax1 = fig.add_subplot(1,3,1)
    ax1.scatter(cloud[:,0], cloud[:,1], s=1, c=cloud[:,2], cmap='viridis', alpha=0.5)
    ax1.plot(traj[:,0], traj[:,1], 'r-', lw=2, label='camera')
    ax1.set_xlabel('x (m)'); ax1.set_ylabel('y (m)'); ax1.set_title('Top view (x-y)')
    ax1.set_aspect('equal'); ax1.legend(fontsize=8)
    # 侧视 x-z
    ax2 = fig.add_subplot(1,3,2)
    ax2.scatter(cloud[:,0], cloud[:,2], s=1, c=cloud[:,2], cmap='viridis', alpha=0.5)
    ax2.plot(traj[:,0], traj[:,2], 'r-', lw=2)
    ax2.set_xlabel('x (m)'); ax2.set_ylabel('z (m)'); ax2.set_title('Side view (x-z)')
    ax2.set_aspect('equal')
    # 透视 3D
    ax3 = fig.add_subplot(1,3,3, projection='3d')
    ax3.scatter(cloud[:,0], cloud[:,1], cloud[:,2], s=1, c=cloud[:,2], cmap='viridis', alpha=0.6)
    ax3.plot(traj[:,0], traj[:,1], traj[:,2], 'r-', lw=2)
    ax3.set_xlabel('x (m)'); ax3.set_ylabel('y (m)'); ax3.set_zlabel('z (m)')
    ax3.set_title('Perspective 3D')
    fig.suptitle('Indoor 3D Reconstruction from Video (SfM)', fontsize=14)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--out', default='synthetic_dataset/real/recon')
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    # 估算内参
    cap = cv2.VideoCapture(args.video)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    K = estimate_K(w, h)
    print(f"图像 {w}x{h}, 估算内参 fx={K[0,0]:.1f}")

    print("SfM 重建中（SIFT + 本质矩阵 + 三角化）...")
    cloud, traj, npose, scale, _ = reconstruct(args.video, K)
    print(f"  三维点: {len(cloud)}, 位姿: {npose}, 尺度因子: {scale:.3f}")

    ply = out/'reconstructed.ply'
    save_ply(cloud, ply)
    img = out/'reconstruction_views.png'
    plot_results(cloud, traj, img)
    print("="*56)
    print(f"点云: {ply}")
    print(f"三视图: {img}")
    return 0


if __name__=='__main__':
    raise SystemExit(main())
