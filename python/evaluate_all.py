#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
evaluate_all.py — 轨迹精度评估（不依赖 evo，直接计算）

对 results/trajectories/ 下每条轨迹：
  1. 读取 ORB-SLAM3 输出的相机轨迹 (t tx ty tz qx qy qz qw)
  2. 读取 EuRoC 真值 data.csv (t,px,py,pz,qx,qy,qz,qw,...)
  3. 按时间戳最近邻配对
  4. Umeyama 相似变换对齐（单目无尺度 -> Sim(3)；带 IMU -> 也给 SE(3)）
  5. 计算 ATE / RPE 的 RMSE、均值、中位数、最大值
  6. 输出 results/metrics.csv + figures/*.png

用法:
  python3 python/evaluate_all.py
  EUROC_ROOT=/path/to/EuRoC python3 python/evaluate_all.py
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TRAJ_DIR = ROOT / "results" / "trajectories"
RESULTS_DIR = ROOT / "results"
FIG_DIR = ROOT / "figures"
EUROC_ROOT = Path(os.environ.get("EUROC_ROOT", str(Path.home() / "Datasets" / "EuRoC")))

# 序列短名 -> (目录名, 中文标签)
SEQ_MAP: Dict[str, Tuple[str, str]] = {
    "MH01": ("MH_01_easy", "MH01 easy"),
    "MH02": ("MH_02_easy", "MH02 easy"),
    "MH03": ("MH_03_medium", "MH03 medium"),
    "MH04": ("MH_04_difficult", "MH04 difficult"),
    "V101": ("V1_01_easy", "V101 easy"),
    "V102": ("V1_02_medium", "V102 medium"),
}


# ------------------------------------------------------------------ #
# 基础几何
# ------------------------------------------------------------------ #
def quat_to_rot(qw: float, qx: float, qy: float, qz: float) -> np.ndarray:
    """四元数 (w,x,y,z) -> 旋转矩阵 3x3。"""
    n = np.sqrt(qw * qw + qx * qx + qy * qy + qz * qz)
    if n < 1e-12:
        return np.eye(3)
    qw, qx, qy, qz = qw / n, qx / n, qy / n, qz / n
    return np.array([
        [1 - 2 * (qy*qy + qz*qz), 2 * (qx*qy - qz*qw), 2 * (qx*qz + qy*qw)],
        [2 * (qx*qy + qz*qw), 1 - 2 * (qx*qx + qz*qz), 2 * (qy*qz - qx*qw)],
        [2 * (qx*qz - qy*qw), 2 * (qy*qz + qx*qw), 1 - 2 * (qx*qx + qy*qy)],
    ])


def umeyama(src: np.ndarray, dst: np.ndarray, with_scale: bool = True
            ) -> Tuple[float, np.ndarray, np.ndarray]:
    """Umeyama 对齐: dst ≈ s * R @ src + t。

    src, dst: (N,3) 按行排列的点。返回 (s, R, t)。
    """
    mu_s = src.mean(axis=0)
    mu_d = dst.mean(axis=0)
    sc = src - mu_s
    dc = dst - mu_d
    cov = dc.T @ sc / len(src)
    U, S, Vt = np.linalg.svd(cov)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1
        R = U @ Vt
    # cov = dc.T @ sc / N，其 trace = 各维度方差之和 = mean(||sc_i||^2)
    # Umeyama: s = Σσ_i / variance，其中 Σσ_i = trace(S) = trace(cov)（纯相似变换时）
    variance = float(np.mean(np.sum(sc ** 2, axis=1)))
    s = (S.sum() / variance) if (with_scale and variance > 1e-12) else 1.0
    t = mu_d - s * R @ mu_s
    return float(s), R, t


def read_trajectory(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    """读 ORB-SLAM3 轨迹: 't tx ty tz qx qy qz qw' 或逗号分隔。
    返回 (时间戳 float, 相机中心 Nx3)。相机中心 C = -R^T t。"""
    ts: List[float] = []
    centers: List[np.ndarray] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.replace(",", " ").split()
            if len(parts) < 8:
                continue
            try:
                vals = [float(x) for x in parts[:8]]
            except ValueError:
                continue
            t, tx, ty, tz, qx, qy, qz, qw = vals
            R = quat_to_rot(qw, qx, qy, qz)     # 世界 -> 相机
            C = -R.T @ np.array([tx, ty, tz])   # 相机中心（世界系）
            ts.append(t)
            centers.append(C)
    return np.asarray(ts), np.asarray(centers)


def read_groundtruth(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    """读 EuRoC 真值 CSV: timestamp, px,py,pz, qw,qx,qy,qz, ...
    返回 (时间戳 float, 位置 Nx3)。"""
    ts: List[float] = []
    pos: List[np.ndarray] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            if not row or row[0].startswith("#"):
                continue
            try:
                ts.append(float(row[0]))
                pos.append([float(row[1]), float(row[2]), float(row[3])])
            except (ValueError, IndexError):
                continue
    return np.asarray(ts), np.asarray(pos)


def match_by_time(est_t: np.ndarray, est_p: np.ndarray,
                  gt_t: np.ndarray, gt_p: np.ndarray,
                  tol_ns: float = 5e7) -> Tuple[np.ndarray, np.ndarray]:
    """最近邻时间戳配对，返回 (估计位置, 真值位置)。tol_ns 默认 50ms。"""
    e, g = [], []
    for t, p in zip(est_t, est_p):
        idx = int(np.argmin(np.abs(gt_t - t)))
        if abs(gt_t[idx] - t) <= tol_ns:
            e.append(p)
            g.append(gt_p[idx])
    return np.asarray(e), np.asarray(g)


def compute_errors(est: np.ndarray, gt: np.ndarray, with_scale: bool
                   ) -> Dict[str, float]:
    """对齐后逐点误差统计。"""
    s, R, t = umeyama(est, gt, with_scale=with_scale)
    aligned = (s * (R @ est.T)).T + t
    err = np.linalg.norm(aligned - gt, axis=1)
    return {
        "rmse": float(np.sqrt((err ** 2).mean())),
        "mean": float(err.mean()),
        "median": float(np.median(err)),
        "max": float(err.max()),
        "scale": float(s),
    }


def compute_rpe(est: np.ndarray, gt: np.ndarray, step: int = 30
                ) -> Dict[str, float]:
    """相对位姿误差（按帧间隔近似固定时间间隔）。"""
    if len(est) <= step:
        return {"rmse": float("nan")}
    de = est[step:] - est[:-step]
    dg = gt[step:] - gt[:-step]
    e = np.linalg.norm(de - dg, axis=1)
    return {"rmse": float(np.sqrt((e ** 2).mean()))}


# ------------------------------------------------------------------ #
# 主流程
# ------------------------------------------------------------------ #
def infer_seq(name: str) -> Optional[str]:
    for key in SEQ_MAP:
        if key in name:
            return key
    return None


def main() -> int:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    trajs = sorted(TRAJ_DIR.glob("*.txt"))
    if not trajs:
        print(f"[错误] {TRAJ_DIR} 下没有轨迹文件。请先运行 04_run_experiments.sh")
        return 1

    rows: List[Dict[str, object]] = []
    plot_data: Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    for traj in trajs:
        name = traj.stem                       # 例如 monoi_MH01_KeyFrameTrajectory
        seq = infer_seq(name)
        if seq is None:
            print(f"[跳过] 无法识别序列: {name}")
            continue
        gt_path = EUROC_ROOT / SEQ_MAP[seq][0] / "mav0" / "state_groundtruth_estimate0" / "data.csv"
        if not gt_path.is_file():
            print(f"[跳过] 真值不存在: {gt_path}  (可设置 EUROC_ROOT 环境变量)")
            continue

        et, ep = read_trajectory(traj)
        gt_t, gt_p = read_groundtruth(gt_path)
        if len(ep) < 3:
            print(f"[跳过] 轨迹点太少: {name}")
            continue
        e, g = match_by_time(et, ep, gt_t, gt_p)
        if len(e) < 3:
            print(f"[跳过] 配对点太少: {name}")
            continue

        is_fusion = name.startswith("monoi")
        ate = compute_errors(e, g, with_scale=not is_fusion)
        # 融合方案有绝对尺度，额外给 SE(3) 结果
        ate_se3 = compute_errors(e, g, with_scale=False) if is_fusion else None
        rpe = compute_rpe(e, g, step=30)

        row = {
            "method": "Mono-Inertial(融合)" if is_fusion else "Mono(基线)",
            "sequence": SEQ_MAP[seq][1],
            "num_frames": len(e),
            "ate_rmse_m": round(ate["rmse"], 4),
            "ate_mean_m": round(ate["mean"], 4),
            "ate_max_m": round(ate["max"], 4),
            "rpe_rmse_m": round(rpe["rmse"], 4) if not np.isnan(rpe["rmse"]) else "",
            "scale_factor": round(ate["scale"], 4),
            "ate_se3_rmse_m": round(ate_se3["rmse"], 4) if ate_se3 else "",
        }
        rows.append(row)
        plot_data[name] = (e, g, g)  # 估计轨迹 + 真值（对齐在图内另算）

        print(f"[{name}] ATE-RMSE={ate['rmse']:.4f} m  "
              f"RPE-RMSE={row['rpe_rmse_m']} m  帧数={len(e)}")

    if not rows:
        print("[错误] 没有任何可用结果。")
        return 1

    # 写 CSV
    csv_path = RESULTS_DIR / "metrics.csv"
    fields = ["method", "sequence", "num_frames", "ate_rmse_m",
              "ate_mean_m", "ate_max_m", "rpe_rmse_m",
              "scale_factor", "ate_se3_rmse_m"]
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"\n指标表已保存: {csv_path}")

    # 汇总对标：同一序列 mono vs monoi
    summary = []
    base = {r["sequence"]: r for r in rows if r["method"].startswith("Mono(")}
    for r in rows:
        if r["method"].startswith("Mono-Inertial"):
            b = base.get(r["sequence"])
            if b and float(b["ate_rmse_m"]) > 0:
                imp = (float(b["ate_rmse_m"]) - float(r["ate_rmse_m"])) / float(b["ate_rmse_m"]) * 100
                summary.append((r["sequence"], float(b["ate_rmse_m"]),
                                float(r["ate_rmse_m"]), imp))
    if summary:
        print("\n===== 融合方案 vs 纯单目基线（ATE-RMSE, m）=====")
        for s, b, v, imp in summary:
            print(f"  {s:<16} 单目 {b:.4f}  融合 {v:.4f}  提升 {imp:+.1f}%")

    make_figures(rows, plot_data)
    return 0


def make_figures(rows: List[Dict[str, object]],
                 plot_data: Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]]) -> None:
    """生成对比柱状图与轨迹俯视图。"""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("[提示] 未安装 matplotlib，跳过绘图。")
        return

    # 1) ATE 对比柱状图
    seqs = sorted({str(r["sequence"]) for r in rows})
    mono = [next((float(r["ate_rmse_m"]) for r in rows
                  if r["sequence"] == s and r["method"].startswith("Mono(")), 0) for s in seqs]
    fus = [next((float(r["ate_rmse_m"]) for r in rows
                 if r["sequence"] == s and r["method"].startswith("Mono-Inertial")), 0) for s in seqs]

    x = np.arange(len(seqs))
    w = 0.35
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(x - w/2, mono, w, label="Mono (baseline)", color="#4C78A8")
    ax.bar(x + w/2, fus, w, label="Mono-Inertial (ours)", color="#E45756")
    ax.set_ylabel("ATE RMSE (m)")
    ax.set_title("Visual vs Visual-Inertial SLAM on EuRoC")
    ax.set_xticks(x)
    ax.set_xticklabels(seqs)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    p = FIG_DIR / "ate_comparison.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    print(f"图已保存: {p}")

    # 2) 轨迹俯视图（每个序列画一张）
    for name, (est, gt, _) in plot_data.items():
        fig, ax = plt.subplots(figsize=(6, 6))
        s, R, t = umeyama(est, gt, with_scale=True)
        aligned = (s * (R @ est.T)).T + t
        ax.plot(gt[:, 0], gt[:, 1], "k-", lw=1.6, label="Ground truth")
        ax.plot(aligned[:, 0], aligned[:, 1], "--", lw=1.3,
                color="#E45756", label="Estimated (aligned)")
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
        ax.set_ylabel("z (m)")
        ax.set_title(name)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        p = FIG_DIR / f"traj_{name}.png"
        fig.savefig(p, dpi=130)
        plt.close(fig)
    print(f"轨迹图已保存到 {FIG_DIR}")


if __name__ == "__main__":
    sys.exit(main())
