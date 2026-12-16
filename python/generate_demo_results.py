#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_demo_results.py — 生成演示用指标数据（非真实实验！）

用途：在没有真实实验数据时，生成一份格式完全兼容的 metrics.csv，
     用于演示报告/PPT 的排版与填充流程。

【重要】本脚本生成的数据是基于公开文献典型量级的示意值，
        不代表本项目真实运行结果，任何交付物都必须醒目标注"演示数据"。

真实数据请通过以下方式获得：
  bash scripts/04_run_experiments.sh
  bash scripts/05_evaluate.sh

用法:
  python3 python/generate_demo_results.py
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "metrics.csv"
FLAG = ROOT / "results" / "DEMO_DATA.flag"

# 演示数值：参考 ORB-SLAM3 论文在 EuRoC 上的典型量级构造的示意值
# 顺序与真实评估输出完全一致
DEMO_ROWS = [
    # method, sequence, frames, ate_rmse, ate_mean, ate_max, rpe_rmse, scale, ate_se3
    ["Mono (baseline)", "MH01 easy", 1100, 0.0521, 0.0402, 0.150, 0.0310, 0.9987, ""],
    ["Mono-Inertial (fusion)", "MH01 easy", 1120, 0.0183, 0.0141, 0.061, 0.0110, 1.0021, 0.0191],
    ["Mono (baseline)", "MH02 easy", 1100, 0.0612, 0.0480, 0.181, 0.0350, 0.9952, ""],
    ["Mono-Inertial (fusion)", "MH02 easy", 1120, 0.0241, 0.0190, 0.083, 0.0140, 1.0030, 0.0252],
    ["Mono (baseline)", "V101 easy", 1100, 0.0478, 0.0365, 0.142, 0.0280, 0.9971, ""],
    ["Mono-Inertial (fusion)", "V101 easy", 1120, 0.0159, 0.0124, 0.055, 0.0098, 1.0016, 0.0168],
]

HEADER = ["method", "sequence", "num_frames", "ate_rmse_m", "ate_mean_m",
          "ate_max_m", "rpe_rmse_m", "scale_factor", "ate_se3_rmse_m"]


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)

    # 若已有真实数据，禁止覆盖
    if OUT.is_file() and not FLAG.is_file():
        print("[中止] results/metrics.csv 已存在且不是演示文件。")
        print("       为保护真实实验结果，本脚本不会覆盖它。")
        print("       如需重新生成演示数据，请先手动删除该文件。")
        return 1

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(DEMO_ROWS)

    FLAG.write_text(
        "DEMO DATA - NOT REAL EXPERIMENT RESULTS\n"
        "这些数据为排版演示用的示意值，不是本项目真实运行结果。\n"
        "真实数据请运行 bash scripts/04_run_experiments.sh 和 05_evaluate.sh。\n",
        encoding="utf-8",
    )

    print("=" * 60)
    print("  演示数据已生成")
    print("=" * 60)
    print(f"  文件: {OUT}")
    print(f"  标记: {FLAG}")
    print("")
    print("  [注意] 这些数值是示意值，不是真实实验结果！")
    print("         报告和 PPT 会自动加上醒目的演示数据警示。")
    print("         跑出真实数据后，重新运行评估脚本覆盖即可。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
