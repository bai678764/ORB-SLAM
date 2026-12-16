#!/usr/bin/env bash
# ---------------------------------------------------------------
# 01_install_deps.sh
# 在 Ubuntu 22.04 / WSL2 中安装 ORB-SLAM3 的编译依赖。
# 用法: bash scripts/01_install_deps.sh
# ---------------------------------------------------------------
set -euo pipefail

echo "========== [1/5] 系统更新 =========="
sudo apt update && sudo apt upgrade -y

echo "========== [2/5] 基础编译工具 =========="
sudo apt install -y \
  build-essential cmake git pkg-config \
  python3-dev python3-pip python3-numpy \
  libblas-dev liblapack-dev libssl-dev

echo "========== [3/5] 图像与 GUI 依赖 =========="
sudo apt install -y \
  libgtk2.0-dev \
  libavcodec-dev libavformat-dev libswscale-dev \
  libjpeg-dev libpng-dev libtiff-dev \
  libtbb-dev libglew-dev libboost-all-dev \
  libgl1-mesa-dev libglfw3-dev libopengl-dev

echo "========== [4/5] Eigen3 =========="
sudo apt install -y libeigen3-dev

echo "========== [5/5] OpenCV 与可视化/评估工具 =========="
# Ubuntu 22.04 自带 OpenCV 4.5.x，ORB-SLAM3 可直接编译使用
sudo apt install -y libopencv-dev
python3 -m pip install --upgrade pip
python3 -m pip install numpy matplotlib pyyaml tqdm evo

echo ""
echo "========== 安装完成，验证版本 =========="
echo "gcc:     $(gcc --version | head -1)"
echo "cmake:   $(cmake --version | head -1)"
echo "OpenCV:  $(pkg-config --modversion opencv4 2>/dev/null || echo '未找到')"
echo "Eigen:   $(grep -m1 EIGEN_WORLD_VERSION /usr/include/eigen3/Eigen/src/Core/util/Macros.h | cut -d' ' -f3 || echo '未找到')"
echo "下一步: bash scripts/02_build_orb_slam3.sh"
