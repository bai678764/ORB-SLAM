#!/usr/bin/env bash
# ---------------------------------------------------------------
# 05_evaluate.sh
# 用 evo 计算 ATE / RPE，并调用 Python 汇总成表格与图。
# 前置: 03 下载数据、04 生成轨迹、01 中已 pip install evo
# 用法: bash scripts/05_evaluate.sh
# ---------------------------------------------------------------
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EUROC_ROOT="${EUROC_ROOT:-$HOME/Datasets/EuRoC}"
TRAJ_DIR="$REPO_ROOT/results/trajectories"
EVO_DIR="$REPO_ROOT/results/evo"
mkdir -p "$EVO_DIR"

declare -A STAMP=(
  [MH_01_easy]=MH01 [MH_02_easy]=MH02 [MH_03_medium]=MH03
  [MH_04_difficult]=MH04 [V1_01_easy]=V101 [V1_02_medium]=V102
)

echo "========== evo 评估（APE = 绝对轨迹误差）=========="
for traj in "$TRAJ_DIR"/*.txt; do
  [ -e "$traj" ] || { echo "没有轨迹文件，请先运行 04_run_experiments.sh"; exit 1; }
  base="$(basename "$traj" .txt)"

  # 从文件名推断数据集: mono_MH01 / monoi_MH01 -> MH_01_easy
  short="${base#mono_}"; short="${short#monoi_}"
  short="${short#CameraTrajectory_}"; short="${short#KeyFrameTrajectory_}"
  short="${short%%_*}"
  case "$short" in
    MH01) seq="MH_01_easy" ;;
    MH02) seq="MH_02_easy" ;;
    MH03) seq="MH_03_medium" ;;
    MH04) seq="MH_04_difficult" ;;
    V101) seq="V1_01_easy" ;;
    V102) seq="V1_02_medium" ;;
    *) echo "[跳过] 无法从 $base 推断序列"; continue ;;
  esac

  gt="$EUROC_ROOT/$seq/mav0/state_groundtruth_estimate0/data.csv"
  if [ ! -f "$gt" ]; then
    echo "[跳过] 真值文件不存在: $gt"
    continue
  fi

  echo ""
  echo "---- $base  (GT: $seq) ----"
  # 单目尺度不确定，用 -s 做 Sim(3) 对齐；单目+IMU 有尺度，同时给 SE(3) 结果
  evo_ape euroc "$gt" "$traj" -a -s --align --plot \
      --plot_mode xz --plot_names "$base" \
      --save_plot "$EVO_DIR/${base}_ape.png" \
      --save_results "$EVO_DIR/${base}_ape.zip" \
    | tail -18

  # RPE 相对位姿误差（1 秒间隔）
  evo_rpe euroc "$gt" "$traj" -a -s --delta 1 --delta_unit s \
      --save_results "$EVO_DIR/${base}_rpe.zip" \
    | tail -14
done

echo ""
echo "========== 汇总为 CSV 与图 =========="
python3 "$REPO_ROOT/python/evaluate_all.py"
echo ""
echo "结果位于 results/ 与 figures/"
