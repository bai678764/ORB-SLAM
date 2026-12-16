#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py — 不依赖数据集，验证评估核心算法正确性。

用法: python3 python/selftest.py
"""
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate_all import umeyama, compute_errors, match_by_time, read_trajectory, read_groundtruth

rng = np.random.default_rng(42)
N = 120
ang = np.linspace(0, 2 * np.pi, N)
gt = np.column_stack([2*np.cos(ang), np.zeros(N), 2*np.sin(ang)])
ts = np.arange(N) * 1e8  # 100ms 间隔，单位 ns

passed = 0
total = 0

def check(name, cond, detail=""):
    global passed, total
    total += 1
    if cond:
        passed += 1
        print(f"  [PASS] {name} {detail}")
    else:
        print(f"  [FAIL] {name} {detail}")

print("=" * 60)
print("测试 1: Umeyama 能否从相似变换中恢复尺度与平移")
print("=" * 60)
sc_true = 2.5
t_true = np.array([1.0, 2.0, 3.0])
dst = (sc_true * gt.T).T + t_true
s_est, R_est, t_est = umeyama(gt, dst, with_scale=True)
check("尺度恢复", abs(s_est - sc_true) < 1e-4, f"估计={s_est:.4f} 真值={sc_true}")
check("平移恢复", np.allclose(t_est, t_true, atol=1e-4), f"估计={np.round(t_est,3)}")

print("=" * 60)
print("测试 2: 无尺度对齐（SE(3)）应保持 s=1")
print("=" * 60)
s2, _, t2 = umeyama(gt, gt + t_true, with_scale=False)
check("s=1", abs(s2 - 1.0) < 1e-6, f"估计={s2}")
check("平移", np.allclose(t2, t_true, atol=1e-4), f"估计={np.round(t2,3)}")

print("=" * 60)
print("测试 3: ATE 计算 —— 完美轨迹应≈0，加噪后应增大")
print("=" * 60)
e_perfect, g_perfect = match_by_time(ts, gt, ts, gt)
err0 = compute_errors(e_perfect, g_perfect, with_scale=False)
noisy = gt + rng.normal(0, 0.05, gt.shape)
e_noisy, g_noisy = match_by_time(ts, noisy, ts, gt)
err1 = compute_errors(e_noisy, g_noisy, with_scale=False)
check("完美轨迹ATE≈0", err0["rmse"] < 1e-6, f"RMSE={err0['rmse']:.6f}")
check("噪声轨迹ATE>0", 0.03 < err1["rmse"] < 0.12, f"RMSE={err1['rmse']:.4f}")

print("=" * 60)
print("测试 4: 单目尺度错误能用 Sim(3) 消除，SE(3) 不能")
print("=" * 60)
scaled = 1.6 * gt
es, gs = match_by_time(ts, scaled, ts, gt)
e_sim3 = compute_errors(es, gs, with_scale=True)
e_se3 = compute_errors(es, gs, with_scale=False)
check("Sim(3)消除尺度误差", e_sim3["rmse"] < 1e-6, f"Sim3-RMSE={e_sim3['rmse']:.6f}")
check("SE(3)保留尺度误差", e_se3["rmse"] > 1.0, f"SE3-RMSE={e_se3['rmse']:.4f}")

print("=" * 60)
print(f"结果: {passed}/{total} 通过")
print("=" * 60)
sys.exit(0 if passed == total else 1)
