#!/usr/bin/env bash
# ---------------------------------------------------------------
# 02_build_orb_slam3.sh
# 克隆并编译 ORB-SLAM3（含 Ubuntu 22.04 的 C++14 兼容补丁）。
# 用法: bash scripts/02_build_orb_slam3.sh
# ---------------------------------------------------------------
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORBSLAM_DIR="${ORBSLAM_DIR:-$HOME/Dev/ORB_SLAM3}"

echo "ORB-SLAM3 目标目录: $ORBSLAM_DIR"
mkdir -p "$(dirname "$ORBSLAM_DIR")"

if [ ! -d "$ORBSLAM_DIR/.git" ]; then
  echo "========== 克隆 ORB-SLAM3 =========="
  git clone --recursive https://github.com/UZ-SLAMLab/ORB_SLAM3.git "$ORBSLAM_DIR"
else
  echo "已存在，跳过克隆。"
fi

cd "$ORBSLAM_DIR"

# --- 关键补丁 1: C++11 -> C++14（新版 Pangolin/OpenCV 需要） ---
echo "========== 应用 C++14 补丁 =========="
sed -i 's/++11/++14/g' CMakeLists.txt
grep -n "CXX_STANDARD" CMakeLists.txt | head -3 || true

# --- 关键补丁 2: LoopClosing.h 的 Eigen aligned_allocator 兼容 ---
# 老版本该行缺少 const，新版 Eigen 会编译失败
LOOPCLOSING="include/LoopClosing.h"
if [ -f "$LOOPCLOSING" ]; then
  sed -i 's/Eigen::aligned_allocator<std::pair<KeyFrame\*,g2o::SE3Quat> >/Eigen::aligned_allocator<std::pair<const KeyFrame*,g2o::SE3Quat> >/g' "$LOOPCLOSING" || true
  echo "LoopClosing.h 补丁已检查。"
fi

# --- 编译 ---
echo "========== 编译 ORB-SLAM3（可能耗时 10-20 分钟）=========="
chmod +x build.sh
./build.sh

echo ""
echo "========== 编译完成验证 =========="
ls -lh lib/libORB_SLAM3.so
ls Examples/Monocular-Inertial/ | grep -E "mono_inertial_euroc" && echo "单目惯性示例程序就绪"
echo ""
echo "下一步: bash scripts/03_download_euroc.sh"
