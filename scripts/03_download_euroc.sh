#!/usr/bin/env bash
# ---------------------------------------------------------------
# 03_download_euroc.sh
# 下载 EuRoC MAV 数据集（图像+IMU+真值），解压到统一目录。
# 用法: bash scripts/03_download_euroc.sh [序列名...]
#   不带参数时下载默认 3 个序列: MH_01_easy MH_02_easy V1_01_easy
# ---------------------------------------------------------------
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_ROOT="${EUROC_ROOT:-$HOME/Datasets/EuRoC}"
BASE_URL="http://robotics.ethz.ch/~asl-datasets/ijrr_euroc_mav_dataset"

if [ $# -gt 0 ]; then
  SEQS=("$@")
else
  SEQS=("MH_01_easy" "MH_02_easy" "V1_01_easy")
fi

mkdir -p "$DATA_ROOT"
echo "数据集根目录: $DATA_ROOT"
echo "计划下载序列: ${SEQS[*]}"

url_for() {
  case "$1" in
    MH_01_easy)    echo "$BASE_URL/machine_hall/MH_01_easy/MH_01_easy.zip" ;;
    MH_02_easy)    echo "$BASE_URL/machine_hall/MH_02_easy/MH_02_easy.zip" ;;
    MH_03_medium)  echo "$BASE_URL/machine_hall/MH_03_medium/MH_03_medium.zip" ;;
    MH_04_difficult) echo "$BASE_URL/machine_hall/MH_04_difficult/MH_04_difficult.zip" ;;
    V1_01_easy)    echo "$BASE_URL/vicon_room1/V1_01_easy/V1_01_easy.zip" ;;
    V1_02_medium)  echo "$BASE_URL/vicon_room1/V1_02_medium/V1_02_medium.zip" ;;
    *) echo "" ;;
  esac
}

for seq in "${SEQS[@]}"; do
  url="$(url_for "$seq")"
  if [ -z "$url" ]; then
    echo "跳过未知序列: $seq"
    continue
  fi
  target="$DATA_ROOT/$seq"
  if [ -d "$target/mav0" ]; then
    echo "[跳过] $seq 已存在"
    continue
  fi
  echo "========== 下载 $seq =========="
  echo "  $url"
  wget -c --show-progress -O "$DATA_ROOT/${seq}.zip" "$url"
  echo "========== 解压 $seq =========="
  mkdir -p "$target"
  unzip -q "$DATA_ROOT/${seq}.zip" -d "$target"
  # 兼容解压后多一层目录的情况
  if [ ! -d "$target/mav0" ] && [ -d "$target/$seq/mav0" ]; then
    mv "$target/$seq/mav0" "$target/mav0"
    rmdir "$target/$seq"
  fi
  echo "[完成] $target"
  du -sh "$target"
done

echo ""
echo "========== 已就绪数据集 =========="
ls -d "$DATA_ROOT"/*/ 2>/dev/null || true
echo ""
echo "下一步: bash scripts/04_run_experiments.sh"
