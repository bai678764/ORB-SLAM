# VMware Ubuntu 24.04 分步实验指南

> 目标：在你的 VMware 虚拟机里，一步一步把 ORB-SLAM3 实验跑出真实结果。
> 用法：**一步一步来**，每步执行完、确认输出正常，再做下一步。卡住就停下来问。

---

## 开始前的检查

在虚拟机里打开终端（Ctrl+Alt+T），先确认是 24.04：

```bash
lsb_release -a
```

应显示 `Description: Ubuntu 24.04.x LTS`。

⚠️ **虚拟机配置建议**（VMware 菜单 → 虚拟机 → 设置）：
- 内存：**≥ 4 GB**（编译 ORB-SLAM3 需要，太小会被 Killed）
- 处理器：**≥ 2 核**
- 硬盘：**≥ 40 GB** 可用

如果没达到，先关机调整配置再开机。

---

## 第 1 步：安装依赖（约 10 分钟）

复制下面**整段**粘贴到终端，回车执行：

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y build-essential cmake git pkg-config python3-dev python3-pip python3-numpy libgtk2.0-dev libavcodec-dev libavformat-dev libswscale-dev libjpeg-dev libpng-dev libtiff-dev libtbb-dev libglew-dev libboost-all-dev libboost-serialization-dev libssl-dev libeigen3-dev libgl1-mesa-dev libglfw3-dev libopengl-dev libdc1394-dev wget unzip
sudo apt install -y libopencv-dev
python3 -m pip install --upgrade pip
python3 -m pip install numpy matplotlib pyyaml tqdm
```

**预期**：一路滚动，最后回到命令提示符。若提示 `Y/n` 输入 `Y` 回车。

**验证**（执行后应输出版本号）：

```bash
pkg-config --modversion opencv4 && g++ --version | head -1
```

看到类似 `4.6.0` 和 `g++ (Ubuntu 13.x...)` 即成功。

✅ 成功后告诉我，我给你第 2 步。

---

## 第 2 步：编译 Pangolin v0.6（约 10 分钟）

这是**关键一步**，Ubuntu 24.04 必须用 v0.6 版，否则后面报错。

```bash
mkdir -p ~/Dev && cd ~/Dev
git clone --recursive https://github.com/stevenlovegrove/Pangolin.git
cd ~/Dev/Pangolin && git checkout v0.6
sed -i '10i #include <cstdint>' src/image/image_io_jpg.cpp
sed -i '1i #include <cstdint>' include/pangolin/log/packetstream_tags.h
sed -i '1i #include <cstdint>' src/log/packetstream.cpp
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_PANGOLIN_PYTHON=OFF
make -j2
sudo make install
sudo ldconfig
```

**预期**：`make -j2` 会编译几分钟，最后 `sudo make install` 完成。

**验证**：

```bash
find /usr/local -name "PangolinConfig.cmake"
```

有输出即成功。

✅ 成功后告诉我，我给你第 3 步。

---

## 第 3 步：克隆并编译 ORB-SLAM3（约 20-30 分钟）

这一步最耗时，耐心等。`-j2` 是防止虚拟机内存不足被杀掉。

```bash
cd ~/Dev
git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git
cd ~/Dev/ORB_SLAM3
sed -i 's/++11/++14/g' CMakeLists.txt
sed -i 's/find_package(OpenCV 4.4 REQUIRED)/find_package(OpenCV REQUIRED)/g' CMakeLists.txt
sed -i 's/find_package(OpenCV 4.4 QUIET)/find_package(OpenCV QUIET)/g' Thirdparty/DBoW2/CMakeLists.txt
```

先编译 DBoW2：

```bash
cd ~/Dev/ORB_SLAM3/Thirdparty/DBoW2 && mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release && make -j2
```

再编译 g2o：

```bash
cd ~/Dev/ORB_SLAM3/Thirdparty/g2o && mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release && make -j2
```

最后编译本体：

```bash
cd ~/Dev/ORB_SLAM3 && mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release && make -j2
```

**验证**（三项都要有输出）：

```bash
cd ~/Dev/ORB_SLAM3
ls -lh lib/libORB_SLAM3.so
ls Examples/Monocular-Inertial/mono_inertial_euroc
ls Examples/Monocular/mono_euroc
tar -xf Vocabulary/ORBvoc.txt.tar.gz -C Vocabulary/
echo 'export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$HOME/Dev/ORB_SLAM3/lib' >> ~/.bashrc
source ~/.bashrc
```

✅ 成功后告诉我，我给你第 4 步（下载数据集）。

---

## 第 4 步：下载 EuRoC 数据集（约 1.5 GB，看网速）

先下一个序列试试水（MH01）：

```bash
mkdir -p ~/Datasets/EuRoC && cd ~/Datasets/EuRoC
wget -c http://robotics.ethz.ch/~asl-datasets/ijrr_euroc_mav_dataset/machine_hall/MH_01_easy/MH_01_easy.zip
unzip -q MH_01_easy.zip -d MH_01_easy
ls MH_01_easy/mav0
```

**预期**：最后一行显示 `cam0 cam1 imu0 state_groundtruth_estimate0 ...` 等目录。

⚠️ 如果 `wget` 很慢或失败，告诉我，我给你备用下载源。

✅ 成功后告诉我，我给你第 5 步（跑实验）。

---

## 第 5 步：运行实验 + 出结果

这一步我会在你完成前面步骤后，给你**针对虚拟机优化过的运行脚本**
（去掉 GPU 相关的稠密重建，只跑定位——这不影响 ATE 精度这个核心指标）。

---

## 遇到问题怎么办

| 报错 | 原因 | 解决 |
|---|---|---|
| `cc1plus: Killed signal terminated` | 虚拟机内存不足 | 关掉其他程序；确认 `make -j2`；内存调到 4GB+ |
| `decay_t is not a member of std` | C++ 标准没改 | 重做第 3 步的 `sed -i 's/++11/++14/g'` |
| Pangolin 的 `glCopyImageSubDataNV` 报错 | Pangolin 版本太高 | 确认已 `git checkout v0.6` |
| `boost/serialization` 找不到 | 缺库 | `sudo apt install libboost-serialization-dev` |
| wget 下载失败 | 网络问题 | 告诉我，给备用链接 |

---

## 进度记录

- [ ] 第 1 步：依赖安装
- [ ] 第 2 步：Pangolin v0.6
- [ ] 第 3 步：ORB-SLAM3 编译
- [ ] 第 4 步：下载数据集
- [ ] 第 5 步：运行实验出结果
