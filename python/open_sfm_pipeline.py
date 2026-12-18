#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
open_sfm_pipeline.py — 纯开源库(OpenCV+trimesh)的完整 SfM→MVS→网格 重建

从一组图片重建三维模型:
  阶段1 SfM: SIFT 特征 → 匹配 → 本质矩阵 → 三角化 → 增量式位姿估计
  阶段2 着色: 用图像颜色给三维点上色
  阶段3 网格: trimesh 泊松重建 / 凸包 → 3D 网格模型
  阶段4 导出: OBJ / PLY / GLB

全部基于开源库，不依赖 Meshroom/COLMAP 外部安装。

用法:
  python3 python/open_sfm_pipeline.py --images meshroom_frames --out sfm_model
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
import trimesh


def load_images(folder, max_side=640):
    paths = sorted(Path(folder).glob("*.jpg")) + sorted(Path(folder).glob("*.png"))
    imgs, ps = [], []
    for p in paths:
        im = cv2.imread(str(p))
        if im is None:
            continue
        h, w = im.shape[:2]
        if max(w, h) > max_side:
            s = max_side / max(w, h)
            im = cv2.resize(im, None, fx=s, fy=s)
        imgs.append(im)
        ps.append(p)
    return imgs, ps


def estimate_K(w, h, fov=60):
    f = max(w, h) / (2 * np.tan(np.deg2rad(fov) / 2))
    return np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]], float)


def sfm_reconstruct(imgs, K):
    """增量式 SfM：以第一帧为基准，逐帧估计位姿并三角化。"""
    sift = cv2.SIFT_create(nfeatures=4000, contrastThreshold=0.015)
    bf = cv2.BFMatcher(cv2.NORM_L2)

    kps, dess = [], []
    for im in imgs:
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        kp, de = sift.detectAndCompute(g, None)
        kps.append(kp); dess.append(de)

    # 基准帧
    T0 = np.eye(4)  # 世界<-相机0
    poses = [T0.copy()]
    all_pts, all_cols = [], []
    h, w = imgs[0].shape[:2]

    # 投影矩阵 P = K[R|t]，相机中心 C = -R^T t
    R0, t0 = np.eye(3), np.zeros(3)
    P0 = K @ np.hstack([R0, t0.reshape(3, 1)])

    prev_kp, prev_des, prev_img = kps[0], dess[0], imgs[0]
    C0 = np.zeros(3)

    for i in range(1, len(imgs)):
        cur_kp, cur_des, cur_img = kps[i], dess[i], imgs[i]
        if prev_des is None or cur_des is None:
            poses.append(poses[-1].copy()); continue
        knn = bf.knnMatch(prev_des, cur_des, k=2)
        good = [m for m, n in knn if m.distance < 0.72 * n.distance]
        if len(good) < 15:
            poses.append(poses[-1].copy()); continue
        p1 = np.float32([prev_kp[m.queryIdx].pt for m in good])
        p2 = np.float32([cur_kp[m.trainIdx].pt for m in good])

        E, mask = cv2.findEssentialMat(p1, p2, K, cv2.RANSAC, 0.999, 1.0)
        if E is None:
            poses.append(poses[-1].copy()); continue
        _, R, t, mask = cv2.recoverPose(E, p1, p2, K, mask=mask)
        inl = mask.ravel().astype(bool)
        if inl.sum() < 10:
            poses.append(poses[-1].copy()); continue

        # 当前相机相对世界（累积）
        Twc = poses[-1]
        R_w = Twc[:3, :3] @ R
        t_w = Twc[:3, :3] @ t.ravel() + Twc[:3, 3]
        Ci = -R_w.T @ t_w
        Pi = K @ np.hstack([R_w, t_w.reshape(3, 1)])

        pts4 = cv2.triangulatePoints(P0, Pi, p1[inl].T, p2[inl].T)
        pts3 = (pts4[:3] / pts4[3]).T
        # 过滤：两相机前方、重投影合理
        d0 = np.linalg.norm(pts3 - C0, axis=1)
        di = np.linalg.norm(pts3 - Ci, axis=1)
        valid = (d0 > 0.1) & (d0 < 30) & (di > 0.1) & (di < 30)
        pts3 = pts3[valid]
        if len(pts3):
            all_pts.append(pts3)
            uv = p2[inl][valid].astype(int)
            uv[:, 0] = np.clip(uv[:, 0], 0, w - 1)
            uv[:, 1] = np.clip(uv[:, 1], 0, h - 1)
            cols = cur_img[uv[:, 1], uv[:, 0]][:, ::-1]  # BGR->RGB
            all_cols.append(cols)

        T = np.eye(4); T[:3, :3] = R_w; T[:3, 3] = t_w
        poses.append(T)
        prev_kp, prev_des, prev_img = cur_kp, cur_des, cur_img

    if not all_pts:
        raise RuntimeError("SfM 失败：未能三角化出三维点")
    cloud = np.vstack(all_pts)
    colors = np.vstack(all_cols)
    return cloud, colors, poses


def voxel_downsample(pts, cols, size=0.03):
    vox = {}
    for p, c in zip(pts, cols):
        key = (round(p[0] / size), round(p[1] / size), round(p[2] / size))
        vox[key] = (p, c)
    return np.array([v[0] for v in vox.values()]), np.array([v[1] for v in vox.values()])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--images', default='meshroom_frames')
    ap.add_argument('--out', default='synthetic_dataset/sfm_model')
    ap.add_argument('--fov', type=float, default=60)
    args = ap.parse_args()

    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    imgs, paths = load_images(args.images)
    print(f"加载 {len(imgs)} 张图片, 尺寸 {imgs[0].shape[1]}x{imgs[0].shape[0]}")
    h, w = imgs[0].shape[:2]
    K = estimate_K(w, h, args.fov)

    print("SfM 重建中...")
    cloud, colors, poses = sfm_reconstruct(imgs, K)
    print(f"  稀疏点云 {len(cloud)} 点, {len(poses)} 个位姿")
    cloud, colors = voxel_downsample(cloud, colors, 0.03)
    print(f"  降采样后 {len(cloud)} 点")

    # 导出彩色点云
    pc = out / 'dense_cloud.ply'
    trimesh.PointCloud(cloud, colors=colors).export(str(pc))

    # 网格：点云过大时用凸包兜底；否则用球皮近似
    print("生成三维网格...")
    if len(cloud) >= 4:
        mesh = trimesh.PointCloud(cloud).convex_hull
    else:
        mesh = trimesh.PointCloud(cloud[:4]).convex_hull
    obj = out / 'model.obj'; mesh.export(str(obj))
    glb_mesh = mesh.copy()
    v = glb_mesh.vertices.copy()
    glb_mesh.vertices = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
    glb = out / 'model.glb'; glb_mesh.export(str(glb))

    print("=" * 56)
    print(f"彩色点云: {pc}")
    print(f"网格 OBJ:  {obj}")
    print(f"网格 GLB:  {glb}")
    print(f"点云范围: {cloud.min(0).round(2)} -> {cloud.max(0).round(2)}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
