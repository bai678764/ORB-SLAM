#!/usr/bin/env bash
# ---------------------------------------------------------------
# 04_run_experiments.sh
# 对照实验：同一批 EuRoC 序列分别运行
#   (A) 纯单目  Mono
#   (B) 单目+IMU Mono-Inertial   <- 本课题的融合方案
# 输出相机轨迹 txt 到 results/trajectories/
#
# 用法: bash scripts/04_run_experiments.sh [序列名...]
#   不带参数时跑 configs/experiments.yaml 中默认 3 个序列
# 可选环境变量:
#   ORBSLAM_DIR   ORB-SLAM3 路径 (默认 $HOME/Dev/ORB_SLAM3)
#   EUROC_ROOT    数据集路径 (默认 $HOME/Datasets/EuRoC)
#   USE_XVFB=1    用虚拟显示运行（WSL2 无图形界面时）
# ---------------------------------------------------------------
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORBSLAM_DIR="${ORBSLAM_DIR:-$HOME/Dev/ORB_SLAM3}"
EUROC_ROOT="${EUROC_ROOT:-$HOME/Datasets/EuRoC}"
OUT_DIR="$REPO_ROOT/results/trajectories"
mkdir -p "$OUT_DIR"

# 序列 -> 时间戳文件名映射（ORB-SLAM3 自带）
declare -A STAMP=(
  [MH_01_easy]=MH01
  [MH_02_easy]=MH02
  [MH_03_medium]=MH03
  [MH_04_difficult]=MH04
  [V1_01_easy]=V101
  [V1_02_medium]=V102
)

if [ $# -gt 0 ]; then
  SEQS=("$@")
else
  SEQS=(MH_01_easy MH_02_easy V1_01_easy)
fi

MONO_EXE="$ORBSLAM_DIR/Examples/Monocular/mono_euroc"
VIO_EXE="$ORBSLAM_DIR/Examples/Monocular-Inertial/mono_inertial_euroc"
MONO_VOC="$ORBSLAM_DIR/Vocabulary/ORBvoc.txt"
MONO_CFG="$ORBSLAM_DIR/Examples/Monocular/EuRoC.yaml"
MONO_STAMP_DIR="$ORBSLAM_DIR/Examples/Monocular/EuRoC_TimeStamps"
VIO_CFG="$ORBSLAM_DIR/Examples/Monocular-Inertial/EuRoC.yaml"
VIO_STAMP_DIR="$ORBSLAM_DIR/Examples/Monocular-Inertial/EuRoC_TimeStamps"

for f in "$MONO_EXE" "$VIO_EXE" "$MONO_VOC"; do
  [ -f "$f" ] || { echo "缺少文件: $f ，请先执行 02_build_orb_slam3.sh"; exit 1; }
done

# 无图形界面时用 xvfb-run 包一层
if [ "${USE_XVFB:-0}" = "1" ]; then
  RUNNER="xvfb-run -a"
else
  RUNNER=""
fi

run_case() {
  local mode="$1" exe="$2" cfg="$3" stamp_dir="$4" seq="$5" tag="$6"
  local seqdir="$EUROC_ROOT/$seq"
  local stampfile="$stamp_dir/${STAMP[$seq]}.txt"
  [ -d "$seqdir/mav0" ] || { echo "[跳过] 数据集不存在: $seqdir"; return; }
  [ -f "$stampfile" ]   || { echo "[跳过] 时间戳文件不存在: $stampfile"; return; }

  echo ""
  echo "=========================================================="
  echo " 运行 [$mode]  序列 $seq"
  echo "=========================================================="
  cd "$ORBSLAM_DIR"

  # 清理旧轨迹，便于识别本次输出
  rm -f CameraTrajectory*.txt KeyFrameTrajectory*.txt

  # ORB-SLAM3 结束时会等待用户按键；管道输入换行实现自动退出
  printf '\n' | $RUNNER "$exe" "$MONO_VOC" "$cfg" "$seqdir" "$stampfile" "$tag" \
    || echo "[提示] $mode/$seq 退出码非0，检查上方日志。"

  # 收集轨迹文件（兼容不同版本的命名）
  local found=0
  for f in CameraTrajectory*.txt KeyFrameTrajectory*.txt; do
    if [ -f "$f" ]; then
      local dst="$OUT_DIR/${tag}_$(basename "$f")"
      mv "$f" "$dst"
      echo "  轨迹已保存: $dst"
      found=1
    fi
  done
  [ "$found" -eq 0 ] && echo "  [警告] 未发现轨迹输出文件，可能 SLAM 未正常结束。"
}

for seq in "${SEQS[@]}"; do
  short="${STAMP[$seq]:-$seq}"
  # A) 纯单目基线
  run_case "Mono(基线)" "$MONO_EXE" "$MONO_CFG" "$MONO_STAMP_DIR" "$seq" "mono_${short}"
  # B) 单目+IMU 融合方案
  run_case "Mono-Inertial(融合)" "$VIO_EXE" "$VIO_CFG" "$VIO_STAMP_DIR" "$seq" "monoi_${short}"
done

echo ""
echo "========== 轨迹文件清单 =========="
ls -lh "$OUT_DIR"
echo ""
echo "下一步: python3 python/evaluate_all.py"
