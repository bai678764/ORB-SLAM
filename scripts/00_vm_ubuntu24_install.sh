#!/usr/bin/env bash
# ---------------------------------------------------------------
# 00_vm_ubuntu24_install.sh
# Ubuntu 24.04 (VMware 虚拟机) 一键安装 ORB-SLAM3 的全部依赖并编译。
# 已针对 24.04 的已知兼容性问题打补丁：
#   - C++14（decay_t 报错）
#   - Pangolin v0.6 + 关闭 Python 绑定（Python 3.12 不兼容）
#   - 补 boost-serialization / ssl
#   - make -j2（虚拟机内存有限，避免 Killed）
#
# 用法: bash scripts/00_vm_ubuntu24_install.sh
# 预计耗时: 30-60 分钟（视虚拟机性能）
# ---------------------------------------------------------------
set -euo pipefail

DEV_DIR="$HOME/Dev"
mkdir -p "$DEV_DIR"
cd "$DEV_DIR"

echo "============================================================"
echo " 步骤 1/6：安装系统依赖"
echo "============================================================"
sudo apt update && sudo apt upgrade -y
sudo apt install -y \
  build-essential cmake git pkg-config \
  python3-dev python3-pip python3-numpy \
  libgtk2.0-dev libavcodec-dev libavformat-dev libswscale-dev \
  libjpeg-dev libpng-dev libtiff-dev libtbb-dev \
  libglew-dev libboost-all-dev libboost-serialization-dev libssl-dev \
  libeigen3-dev libgl1-mesa-dev libglfw3-dev libopengl-dev \
  libdc1394-dev wget unzip

# OpenCV 4.x（24.04 源里自带）
sudo apt install -y libopencv-dev
python3 -m pip install --upgrade pip
python3 -m pip install numpy matplotlib pyyaml tqdm

echo "OpenCV 版本: $(pkg-config --modversion opencv4)"
echo "g++ 版本:    $(g++ --version | head -1)"

echo "============================================================"
echo " 步骤 2/6：编译 Pangolin v0.6（关键！最新版在24.04会报错）"
echo "============================================================"
# 若已存在旧版 Pangolin，先移走避免冲突
if [ -d /usr/local/include/pangolin ]; then
  echo "检测到已安装的 Pangolin，先备份移走..."
  sudo mkdir -p /usr/local/pangolin_backup
  sudo mv /usr/local/include/pangolin /usr/local/pangolin_backup/ 2>/dev/null || true
  sudo mv /usr/local/include/sigslot /usr/local/pangolin_backup/ 2>/dev/null || true
  sudo mv /usr/local/lib/libpango* /usr/local/pangolin_backup/ 2>/dev/null || true
  sudo mv /usr/local/lib/cmake/Pangolin /usr/local/pangolin_backup/ 2>/dev/null || true
  sudo ldconfig
fi

if [ ! -d "$DEV_DIR/Pangolin/.git" ]; then
  git clone --recursive https://github.com/stevenlovegrove/Pangolin.git "$DEV_DIR/Pangolin"
fi
cd "$DEV_DIR/Pangolin"
git checkout v0.6

# 补丁：Python 3.12 不兼容旧 pybind11 -> 关闭 Python 绑定
# 补丁：新编译器缺 <cstdint> -> 补三个头文件
sed -i '10i #include <cstdint>' src/image/image_io_jpg.cpp 2>/dev/null || true
sed -i '1i #include <cstdint>' include/pangolin/log/packetstream_tags.h 2>/dev/null || true
sed -i '1i #include <cstdint>' src/log/packetstream.cpp 2>/dev/null || true

rm -rf build && mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_PANGOLIN_PYTHON=OFF
make -j2
sudo make install
sudo ldconfig
echo "Pangolin v0.6 安装完成。"

echo "============================================================"
echo " 步骤 3/6：克隆 ORB-SLAM3"
echo "============================================================"
cd "$DEV_DIR"
if [ ! -d "$DEV_DIR/ORB_SLAM3/.git" ]; then
  git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git "$DEV_DIR/ORB_SLAM3"
else
  echo "ORB_SLAM3 已存在，跳过克隆。"
fi
cd "$DEV_DIR/ORB_SLAM3"

# 补丁 1：C++11 -> C++14（否则 decay_t 报错）
sed -i 's/++11/++14/g' CMakeLists.txt

# 补丁 2：OpenCV 版本匹配（24.04 是 4.6+，去掉具体版本号限制）
sed -i 's/find_package(OpenCV 4.4 REQUIRED)/find_package(OpenCV REQUIRED)/g' CMakeLists.txt 2>/dev/null || true
sed -i 's/find_package(OpenCV 3 REQUIRED)/find_package(OpenCV REQUIRED)/g' CMakeLists.txt 2>/dev/null || true
sed -i 's/find_package(OpenCV 4.4 QUIET)/find_package(OpenCV QUIET)/g' Thirdparty/DBoW2/CMakeLists.txt 2>/dev/null || true

# 补丁 3：Eigen aligned_allocator const 兼容
if [ -f include/LoopClosing.h ]; then
  sed -i 's/Eigen::aligned_allocator<std::pair<KeyFrame\*,g2o::SE3Quat> >/Eigen::aligned_allocator<std::pair<const KeyFrame*,g2o::SE3Quat> >/g' include/LoopClosing.h || true
fi

echo "补丁已应用。"

echo "============================================================"
echo " 步骤 4/6：编译第三方库（DBoW2 + g2o，make -j2 防内存不足）"
echo "============================================================"
cd "$DEV_DIR/ORB_SLAM3/Thirdparty/DBoW2"
rm -rf build && mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j2

cd "$DEV_DIR/ORB_SLAM3/Thirdparty/g2o"
rm -rf build && mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j2

echo "============================================================"
echo " 步骤 5/6：编译 ORB-SLAM3 本体"
echo "============================================================"
cd "$DEV_DIR/ORB_SLAM3"
rm -rf build && mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j2

echo "============================================================"
echo " 步骤 6/6：解压词袋 + 编译示例 + 验证"
echo "============================================================"
cd "$DEV_DIR/ORB_SLAM3"
if [ -f Vocabulary/ORBvoc.txt.tar.gz ] && [ ! -f Vocabulary/ORBvoc.txt ]; then
  tar -xf Vocabulary/ORBvoc.txt.tar.gz -C Vocabulary/
fi
chmod +x build.sh

# 设置动态库路径
echo 'export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$HOME/Dev/ORB_SLAM3/lib' >> ~/.bashrc
source ~/.bashrc

echo ""
echo "============================================================"
echo "  安装完成！验证："
echo "============================================================"
ls -lh lib/libORB_SLAM3.so
ls Examples/Monocular-Inertial/mono_inertial_euroc && echo "单目惯性示例程序就绪"
echo ""
echo "ORB-SLAM3 目录: $DEV_DIR/ORB_SLAM3"
echo "下一步: 下载 EuRoC 数据集并运行实验（见手册）"
