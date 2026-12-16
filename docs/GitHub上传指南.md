# GitHub 上传指南

本仓库已完成本地初始化（含 24 个文件，已 `git add`）。当前环境未登录 GitHub，
请在你自己的电脑上按下面步骤执行即可推送。

---

## 方式一：命令行（推荐）

### 1. 安装 Git 并登录

- 安装 Git：https://git-scm.com/download/win
- 配置身份：

```bash
git config --global user.name "你的GitHub用户名"
git config --global user.email "你的邮箱"
```

### 2. 在 GitHub 网页创建空仓库

打开 https://github.com/new ，填写：

- Repository name：`indoor-vi-slam-3d-reconstruction`
- 选 Public（课程作业建议公开，方便老师查看）
- **不要**勾选 "Add a README file"（保持仓库为空）
- 点击 Create repository

### 3. 进入本仓库目录，执行推送

```bash
cd D:\virecon\vi_slam_lab

# 关联远程仓库（把 <用户名> 换成你的）
git remote add origin https://github.com/<用户名>/indoor-vi-slam-3d-reconstruction.git

# 确认分支名并推送
git branch -M main
git push -u origin main
```

首次推送会弹出 GitHub 登录窗口，用浏览器完成授权即可。

> 如果弹出的是密码输入框：现在 GitHub 已不支持账号密码，需要用 Personal Access Token。
> 生成方法：GitHub 右上角头像 → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token，
> 勾选 `repo` 权限，生成后把 token 当作密码粘贴（只显示一次，妥善保存）。

---

## 方式二：GitHub Desktop（图形界面，最省事）

1. 下载安装 https://desktop.github.com/
2. 用 GitHub 账号登录
3. 菜单栏 `File` → `Add Local Repository` → 选择本仓库目录 `vi_slam_lab`
4. 点右上角 `Publish repository`，填写仓库名，选 Public，点击发布

---

## 推送后检查

打开 `https://github.com/<用户名>/indoor-vi-slam-3d-reconstruction`，确认：

- [ ] README.md 正常显示
- [ ] `docs/实验报告.html` 存在
- [ ] `docs/答辩PPT/答辩PPT.pptx` 存在
- [ ] `scripts/` 下 5 个脚本齐全
- [ ] `python/` 下 4 个脚本齐全

---

## 跑出真实结果后的增量提交

实验跑完后，结果会更新到 `metrics.csv` 和三件套文档，重新提交：

```bash
git add results/metrics.csv docs/实验报告.html docs/答辩PPT/答辩PPT.pptx
git commit -m "add: 真实实验数据与更新后的报告PPT"
git push
```

---

## 仓库内容说明

| 路径 | 内容 |
|---|---|
| `README.md` | 项目总览、实验设计、运行步骤 |
| `configs/experiments.yaml` | 实验配置（唯一权威设置） |
| `scripts/` | 5 个阶段化 Shell 脚本 |
| `python/evaluate_all.py` | ATE/RPE 计算核心 |
| `python/selftest.py` | 算法自测（8 项） |
| `python/fill_report.py` | 报告自动填充 |
| `python/fill_ppt.py` | PPT 自动填充 |
| `docs/实验报告.html` | 完整实验报告 |
| `docs/答辩PPT/` | 10 页答辩稿 |
| `results/` | 实验产物（空目录占位，运行后生成） |
| `figures/` | 图表产物（运行后生成） |

> 大数据集与轨迹文件已在 `.gitignore` 中排除，不会上传到 GitHub。
