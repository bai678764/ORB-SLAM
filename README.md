# 基于视觉-惯性紧耦合 SLAM 的室内定位与三维重建

> 课程课题：**基于手机视觉-惯性多模态融合的室内场景三维建模系统设计**
> 本仓库是重做后的实验实现：采用 **ORB-SLAM3** 的 Mono-Inertial 模式，
> 在 **EuRoC MAV** 公开数据集上做「纯单目 vs 视觉惯性融合」对照实验，
> 用绝对轨迹误差（ATE）定量证明 IMU 融合对精度与尺度恢复的价值。

---

## 一、实验设计思路

| 项目 | 内容 |
|---|---|
| 科学问题 | 惯性信息能否改善纯视觉 SLAM 的精度并恢复绝对尺度？ |
| 基线方法 | ORB-SLAM3 Monocular（纯单目，无尺度） |
| 改进方法 | ORB-SLAM3 Monocular-Inertial（视觉+IMU 紧耦合） |
| 控制变量 | 相同数据集、相同序列、相同词袋与配置 |
| 评价指标 | ATE-RMSE（m）、RPE-RMSE（m）、尺度因子 |
| 数据集 | EuRoC MAV：MH01/MH02/V101 三个室内序列 |

**为什么这样设计**：单目视觉存在尺度二义性，必须用 Sim(3) 对齐才能算误差；
而视觉-惯性融合借助 IMU 恢复了米制尺度，可以用更严格的 SE(3) 对齐。
通过对比，能量化"融合 IMU 后精度提升多少"。

---

## 二、目录结构

```
vi_slam_lab/
├── README.md                 本文件
├── configs/
│   └── experiments.yaml      实验配置（唯一权威设置记录）
├── scripts/
│   ├── 01_install_deps.sh    Ubuntu/WSL2 依赖安装
│   ├── 02_build_orb_slam3.sh 克隆+编译 ORB-SLAM3（含 C++14 补丁）
│   ├── 03_download_euroc.sh  下载 EuRoC 数据集
│   ├── 04_run_experiments.sh 跑对照实验，生成轨迹
│   └── 05_evaluate.sh        evo 评估 + Python 汇总
├── python/
│   ├── evaluate_all.py       ATE/RPE 计算核心（Umeyama 对齐）
│   └── selftest.py           算法自测（8 项，无需数据集）
├── results/
│   ├── trajectories/         运行产生的轨迹（git 忽略）
│   ├── metrics.csv           ← 实验产出：指标表
│   └── evo/                  evo 原始结果
├── figures/                  ← 实验产出：对比图与轨迹图
└── docs/
    ├── 实验报告.html          完整实验报告（打印即 PDF）
    └── 答辩PPT.pptx           课程答辩幻灯片
```

---

## 三、快速开始（Windows 用户：先装 WSL2 Ubuntu 22.04）

### 0. 准备 WSL2

在 Windows PowerShell（管理员）执行：

```powershell
wsl --install -d Ubuntu-22.04
```

装完重启，设置 Linux 用户名密码，进入 Ubuntu 终端后从下面开始。

### 1. 一键顺序执行

```bash
cd ~/vi_slam_lab
bash scripts/01_install_deps.sh      # 装依赖（约 10 分钟）
bash scripts/02_build_orb_slam3.sh   # 编译 ORB-SLAM3（约 15 分钟）
bash scripts/03_download_euroc.sh    # 下数据集（约 3-5 GB，看网速）
bash scripts/04_run_experiments.sh   # 跑实验（约 20-40 分钟）
bash scripts/05_evaluate.sh          # 评估出表出图
```

### 2. 无图形界面（纯命令行 WSL2）

WSL2 默认没有可视化，运行时用虚拟显示：

```bash
export USE_XVFB=1
sudo apt install -y xvfb
bash scripts/04_run_experiments.sh
```

### 3. 只验证代码正确性（不需要数据集）

```bash
python3 python/selftest.py
# 应输出 8/8 通过
```

---

## 四、自定义实验

```bash
# 只跑指定序列
bash scripts/03_download_euroc.sh MH_01_easy MH_02_easy
bash scripts/04_run_experiments.sh MH_01_easy MH_02_easy

# 指定路径（若数据集/ORB-SLAM3 不在默认位置）
export EUROC_ROOT=/path/to/EuRoC
export ORBSLAM_DIR=/path/to/ORB_SLAM3
python3 python/evaluate_all.py
```

---

## 五、实验结果与三件套交付

运行 `scripts/05_evaluate.sh` 后生成：

- `results/metrics.csv`：每个序列、每种方法的 ATE/RPE 指标
- `figures/ate_comparison.png`：单目 vs 融合的 ATE 柱状对比图
- `figures/traj_*.png`：估计轨迹与真值轨迹的俯视对比

本仓库交付三件套：

| 交付物 | 文件 | 说明 |
|---|---|---|
| 实验报告 | `docs/实验报告.html` | 浏览器 Ctrl+P 另存为 PDF |
| 答辩 PPT | `docs/答辩PPT/答辩PPT.pptx` | 10 页课程答辩稿 |
| 代码 + 成果 | 本仓库全部 | 可复现实验代码与结果 |

### 没有真实数据时：演示模式

还没跑实验、想先看三件套的完整排版效果：

- **Windows**：双击项目根目录的 `一键生成演示版.bat`

它会生成演示数据并自动填满报告和 PPT。**注意**：演示数据在报告顶部和 PPT 结果页
都带有醒目的红色"演示数据警示"，不会被误认为真实结果。跑出真实数据后，
重新运行评估脚本（会覆盖演示数据并移除标记），再填充一次即可得到干净的正式版。

### 把实测数据填入报告和 PPT

实验跑完后，一条命令同时更新两份文档：

**Windows 用户**：直接双击项目根目录的 `一键填充报告.bat` 和 `一键填充PPT.bat`，
或在命令行（注意用 `python`，Windows 没有 `python3`）：

```cmd
cd /d D:\virecon\vi_slam_lab
python python\fill_report.py
python python\fill_ppt.py
```

**Linux / Mac 用户**：

```bash
python3 python/fill_report.py
python3 python/fill_ppt.py
```

填充脚本仅用标准库，无需额外依赖。报告中的图片以 base64 内嵌，打印成 PDF 时不会丢失。

---

## 六、环境要求

| 组件 | 版本 |
|---|---|
| OS | Ubuntu 22.04（WSL2 或原生） |
| C++ | C++14（脚本自动打补丁） |
| OpenCV | 4.5+ （apt `libopencv-dev`） |
| Eigen3 | 3.3+ |
| Pangolin | 最新版（build.sh 自动处理） |
| Python | 3.8+，numpy / matplotlib / evo |

---

## 七、常见问题

**Q: 编译报 `static_assert` / Pangolin 相关错误**
→ 确认 `02_build_orb_slam3.sh` 已把 CMakeLists.txt 的 `++11` 替换成 `++14`。

**Q: 运行时报找不到 `libORB_SLAM3.so`**
→ `export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:~/Dev/ORB_SLAM3/lib`

**Q: `mono_inertial_euroc` 一闪而过没有轨迹**
→ 检查数据集路径是否包含 `mav0/` 子目录、时间戳文件名是否正确（MH01.txt 等）。

**Q: 评估时提示真值不存在**
→ 设置 `EUROC_ROOT` 指向 EuRoC 根目录，其中应有 `<序列>/mav0/state_groundtruth_estimate0/data.csv`。

---

## 八、参考

- Campos et al., ORB-SLAM3: An Accurate Open-Source Library for Visual, Visual-Inertial and Multi-Map SLAM, IEEE TRO 2021.
- Burri et al., The EuRoC Micro Aerial Vehicle Datasets, IJRR 2016.

许可证：GPL-3.0（与 ORB-SLAM3 一致，仅本仓库自有代码部分）。
