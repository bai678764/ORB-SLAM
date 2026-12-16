#!/usr/bin/env bash
# ---------------------------------------------------------------
# 00_check_env_vm.sh
# 虚拟机 Ubuntu 环境体检：检查编译 ORB-SLAM3 所需的全部组件。
# 只读、安全，不会修改任何东西。
# 用法: bash scripts/00_check_env_vm.sh
# ---------------------------------------------------------------
echo ""
echo "########## 1. 系统信息 ##########"
lsb_release -d 2>/dev/null || cat /etc/os-release | head -3
echo "CPU 核数: $(nproc)"
echo "内存:"; free -h | grep Mem
echo "磁盘:"; df -h "$HOME" | tail -1

echo ""
echo "########## 2. 编译工具 ##########"
if command -v g++ >/dev/null 2>&1; then g++ --version | head -1; else echo "g++: 未安装"; fi
if command -v cmake >/dev/null 2>&1; then cmake --version | head -1; else echo "cmake: 未安装"; fi
if command -v git >/dev/null 2>&1; then git --version; else echo "git: 未安装"; fi

echo ""
echo "########## 3. OpenCV ##########"
if command -v pkg-config >/dev/null 2>&1 && pkg-config --modversion opencv4 >/dev/null 2>&1; then
  echo "OpenCV4: $(pkg-config --modversion opencv4)"
else
  echo "OpenCV4: 未找到"
fi

echo ""
echo "########## 4. Eigen3 ##########"
if [ -f /usr/include/eigen3/Eigen/src/Core/util/Macros.h ]; then
  V=$(grep -m1 EIGEN_WORLD_VERSION /usr/include/eigen3/Eigen/src/Core/util/Macros.h | grep -o '[0-9]*')
  echo "Eigen3: $V.x"
else
  echo "Eigen3: 未安装"
fi

echo ""
echo "########## 5. Pangolin ##########"
CFG=$(find /usr/local -name "PangolinConfig.cmake" 2>/dev/null | head -1)
if [ -n "$CFG" ]; then
  echo "已安装: $CFG"
else
  echo "Pangolin: 未在 /usr/local 找到"
fi
for d in "$HOME/Dev/Pangolin" "$HOME/Pangolin"; do
  if [ -d "$d/.git" ]; then
    echo "源码目录: $d"
    echo -n "版本: "; (cd "$d" && git describe --tags 2>/dev/null || git rev-parse --short HEAD 2>/dev/null || echo unknown)
  fi
done

echo ""
echo "########## 6. boost / ssl ##########"
for p in libboost-serialization-dev libssl-dev libboost-all-dev; do
  if dpkg -l 2>/dev/null | grep -q "^ii  $p "; then echo "$p: 已安装"; else echo "$p: 未安装"; fi
done

echo ""
echo "########## 7. Python 包 ##########"
python3 - <<'PY' 2>/dev/null || echo "Python3 或相关包不可用"
try:
    import numpy, matplotlib, yaml
    print("numpy", numpy.__version__, "| matplotlib", matplotlib.__version__, "| pyyaml", yaml.__version__)
except Exception as e:
    print("缺少包:", e)
PY

echo ""
echo "########## 8. ORB-SLAM3 ##########"
SLAM=""
for d in "$HOME/Dev/ORB_SLAM3" "$HOME/ORB_SLAM3" "$HOME/Desktop/ORB_SLAM3"; do
  if [ -d "$d/.git" ]; then SLAM="$d"; break; fi
done
if [ -n "$SLAM" ]; then
  echo "源码目录: $SLAM"
  if [ -f "$SLAM/lib/libORB_SLAM3.so" ]; then
    echo "编译产物: 已存在"; ls -lh "$SLAM/lib/libORB_SLAM3.so"
  else
    echo "编译产物: 未编译"
  fi
  echo -n "C++ 标准: "; grep -o 'std=c++[0-9]*' "$SLAM/CMakeLists.txt" | head -2 | tr '\n' ' '; echo ""
  [ -f "$SLAM/Vocabulary/ORBvoc.txt" ] && echo "词袋 ORBvoc.txt: 已解压" || echo "词袋 ORBvoc.txt: 未解压"
  [ -f "$SLAM/Examples/Monocular-Inertial/mono_inertial_euroc" ] && echo "示例程序: 已生成" || echo "示例程序: 未生成"
else
  echo "ORB_SLAM3: 未找到源码"
fi

echo ""
echo "########## 9. EuRoC 数据集 ##########"
if [ -d "$HOME/Datasets/EuRoC" ]; then
  du -sh "$HOME/Datasets/EuRoC"/* 2>/dev/null
else
  echo "未找到 ~/Datasets/EuRoC"
fi

echo ""
echo "########## 10. 本实验仓库 ##########"
FOUND=$(find "$HOME" -maxdepth 4 -name "VMware分步实验指南.md" 2>/dev/null | head -1)
if [ -n "$FOUND" ]; then echo "仓库位置: $(dirname $(dirname "$FOUND"))"; else echo "未找到实验仓库（不影响后续，命令可直接粘贴）"; fi

echo ""
echo "########## 体检结束 ##########"
echo "请把以上全部输出截图发我。"
