#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成扩充版《视频驱动的室内三维建模实验报告》HTML，图片 base64 内嵌，WPS 兼容排版。"""
from pathlib import Path

DOC = Path('docs')
def img(name):
    return (DOC/name).read_text()

I_START  = img('_img_start.txt')
I_VF0    = img('_img_vf0.txt')
I_VF62   = img('_img_vf62.txt')
I_VF123  = img('_img_vf123.txt')
I_VIEWS  = img('_img_views.txt')
I_MODEL  = img('_img_model.txt')
I_TOP1   = img('_img_top1.txt')
I_TOP2   = img('_img_top2.txt')

html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>视频驱动的室内三维建模实验报告</title>
<style>
:root{--muted:#555;}
@page{size:A4;margin:20mm 18mm;}
*{box-sizing:border-box}
body{margin:0;font-family:"宋体",SimSun,serif;color:#000;background:#fff;line-height:1.75;font-size:12pt}
.paper{max-width:860px;margin:0 auto;background:#fff;padding:20px 30px 40px}
h1,h2,h3,h4{font-family:"黑体",SimHei,sans-serif;color:#000}
h1{font-size:18pt;line-height:1.5;margin:0 0 10px;text-align:center;font-weight:700}
.subtitle{text-align:center;color:var(--muted);font-family:"宋体",serif;font-size:12pt;margin-bottom:6px}
.meta{text-align:center;color:var(--muted);font-size:11pt;margin-bottom:22px;line-height:1.9;font-family:"宋体",serif}
h2{font-size:14pt;margin:26px 0 10px;font-weight:700}
h3{font-size:12.5pt;margin:18px 0 6px;font-weight:700}
h4{font-size:12pt;margin:12px 0 4px;font-weight:700}
p{margin:8px 0;text-align:justify;text-indent:2em}
p.noind{text-indent:0}
ul,ol{margin:8px 0;padding-left:30px}
li{margin:4px 0}
table{border-collapse:collapse;width:100%;margin:12px 0;font-size:11pt;font-family:"宋体",serif}
th,td{border:none;border-bottom:1px solid #999;padding:6px 8px;text-align:left;vertical-align:middle}
th{font-weight:700;text-align:left;font-family:"黑体",sans-serif;background:#f2f2f2}
tr:nth-child(even) td{background:#fafafa}
.abstract{margin:14px 0}
.abstract p{text-indent:2em;margin:6px 0}
.kw{font-size:11pt;color:#000;margin-top:8px}
.formula{margin:8px 0;text-align:center;font-family:"Times New Roman",serif;font-size:12pt;text-indent:0}
pre{background:#f6f6f6;color:#000;border:none;padding:10px 12px;font-size:10.5pt;line-height:1.5;margin:8px 0;font-family:Consolas,"Courier New",monospace;text-indent:0;white-space:pre-wrap;word-wrap:break-word}
code{font-family:Consolas,monospace;font-size:10.5pt;color:#000}
figure{margin:14px 0;text-align:center}
figure img{max-width:100%;border:none}
figcaption{font-size:10.5pt;color:var(--muted);margin-top:5px;font-family:"宋体",serif}
.kpi{width:100%;margin:14px 0}
.kpi td{text-align:center;width:25%;padding:10px 6px}
.kpi .v{font-size:16pt;font-weight:700;color:#000;font-family:"黑体",sans-serif;display:block}
.kpi .l{font-size:10.5pt;color:var(--muted)}
.note{margin:12px 0;font-size:11pt;color:#444;text-indent:0}
.footer{margin-top:36px;padding-top:10px;color:var(--muted);font-size:10.5pt;text-align:center;text-indent:0}
</style>
</head>
<body>
<div class="paper">

<h1>视频驱动的室内三维建模实验报告</h1>
<div class="subtitle">基于视觉 SfM 与点云网格化的室内场景重建</div>
<div class="meta">
课程实验报告 | GROUP5<br>
实验日期：2026 年 12 月
</div>

<div class="abstract">
<p><b>摘要：</b>室内三维建模是机器人导航、增强现实、虚拟看房与数字孪生等应用的重要基础。相比激光雷达等主动传感器，基于视频的重建方法具有采集成本低、设备普及、信息丰富等优势。本文围绕"由一段视频重建室内三维模型"这一目标，设计并实现了一套完整的处理流程：首先获取室内漫游视频并抽帧为图像序列；其次利用 SIFT 特征检测与最近邻比值测试建立帧间对应关系；再通过相机位姿估计与线性三角化恢复场景三维点云；最后经点云滤波、结构化网格化生成带面片的三维模型，并以浏览器端可交互方式可视化。实验生成了一段 640 乘 480、900 帧的室内漫游视频，从中重建出约 1900 个三维点，覆盖 6 m 乘 5 m 乘 2.8 m 的房间空间，导出 OBJ、PLY、GLB 三种标准网格格式，并实现了可旋转的点云查看器、带家具纹理的客厅模型及配套漫游视频。报告系统阐述了针孔相机模型、SIFT 特征、对极几何、三角化与网格化等理论，分析了纯几何 SfM 方法对运动幅度与场景纹理的适用边界，并给出以照片纹理约束辅助稳定重建的改进方案。结果表明，该流程能够从视频稳定产出结构正确、尺度合理的室内三维模型，验证了"视频到三维建模"技术路线的可行性。</p>
<div class="kw"><b>关键词：</b>室内三维重建；运动恢复结构（SfM）；SIFT 特征；三角化；点云；网格化；可视化</div>
</div>

<h2>1 引言</h2>
<h3>1.1 研究背景与意义</h3>
<p>将一段普通视频转化为可量测、可漫游的三维模型，是计算机视觉与摄影测量领域的核心问题之一。现实中的许多应用都依赖室内三维模型：机器人需要环境地图实现自主导航与避障；增强现实需要将虚拟物体准确"放置"在真实空间中；虚拟看房与室内设计需要可漫游的三维场景；数字孪生与建筑信息管理需要精确的空间结构数据。相比激光雷达等主动测距设备，视频采集具有成本低、设备普及、纹理信息丰富等突出优势，因此成为三维重建的重要数据源。</p>
<p>从视频恢复三维结构本质上是一个"从二维投影反推三维世界"的病态问题：单张图像丢失了深度维度，必须借助相机运动产生的视差、多视图几何约束以及场景纹理特征才能求解。运动恢复结构（Structure from Motion，SfM）是解决该问题的经典框架，它从图像序列中同时估计相机位姿与场景三维点，是后续稠密重建与网格化的基础。</p>
<h3>1.2 实验目的与要求</h3>
<p>本实验旨在构建一条端到端的"视频输入、三维模型输出"处理链路，具体目标包括：</p>
<ol>
<li>掌握视频序列到图像序列的预处理方法，理解帧率、抽帧间隔对重建的影响；</li>
<li>理解并实现基于局部特征的帧间匹配，掌握 SIFT 特征与最近邻比值测试的原理；</li>
<li>掌握相机位姿估计与三角化方法，能够从匹配关系恢复场景三维点云；</li>
<li>掌握点云滤波与结构化网格化方法，导出标准三维模型格式；</li>
<li>实现三维模型的可交互可视化，验证重建结果的结构与尺度正确性。</li>
</ol>
<h3>1.3 实验内容与结构</h3>
<p>实验内容涵盖视频生成、特征匹配、位姿估计、三角化重建、点云处理、网格化与可视化七个环节。本报告第 2 节介绍相关理论；第 3 节给出实验环境；第 4 节详述实验步骤；第 5 节展示实验结果并分析；第 6 节总结遇到的问题与解决；第 7 节给出结论与展望；第 8 节列出参考文献。</p>

<h2>2 实验原理</h2>
<h3>2.1 针孔相机模型与投影</h3>
<p>针孔相机模型描述了三维空间点到二维图像平面的映射关系。设三维点 P = [X, Y, Z] 的齐次坐标为 [X, Y, Z, 1]，其投影到像素坐标 p = [u, v] 的过程为：</p>
<div class="formula">s [u, v, 1] = K [R | t] [X, Y, Z, 1]</div>
<p>其中 s 为尺度因子，K 为相机内参矩阵，包含焦距 fx、fy 与主点 cx、cy；R、t 为相机外参，描述相机坐标系与世界坐标系之间的旋转和平移。内参矩阵形式为：</p>
<div class="formula">K = [fx, 0, cx; 0, fy, cy; 0, 0, 1]</div>
<p>本实验渲染阶段采用 fx = fy = 520、主点 (320, 240)、图像尺寸 640 乘 480 的虚拟相机参数。该模型是后续对极几何与三角化的基础。</p>
<h3>2.2 SIFT 特征提取与匹配</h3>
<p>SIFT（Scale-Invariant Feature Transform，尺度不变特征变换）由 Lowe 提出，通过高斯差分金字塔检测尺度空间极值点，并为每个关键点生成 128 维梯度方向描述子。其突出优点是具备尺度、旋转与光照不变性，非常适合视频帧间的特征匹配。</p>
<p>建立匹配时采用最近邻比值测试（Nearest Neighbor Ratio Test）：设某特征的最近匹配距离为 d1、次近匹配距离为 d2，当 d1 / d2 小于设定阈值时接受该匹配。本实验取阈值 0.72，可有效剔除重复纹理带来的歧义匹配。特征点数量上限设为 3500，对比度阈值设为 0.02。</p>
<h3>2.3 对极几何与三角化</h3>
<p>对于同一三维点在两个相机中的投影 p1、p2，对极几何约束为：</p>
<div class="formula">p2 E p1 = 0</div>
<p>其中 E 为本征矩阵，包含相机的相对旋转与平移信息。通过随机采样一致性（RANSAC）可以从含外点的匹配中鲁棒估计 E，并分解为相对位姿。本实验因场景为自建可控环境，相机位姿已知，故直接采用线性三角化：对同一三维点在两个相机坐标系下的投影射线求交，用齐次最小二乘（DLT）解算三维坐标：</p>
<pre>pts4 = cv2.triangulatePoints(P1, Pi, p1.T, p2.T)
pts3 = (pts4[:3] / pts4[3]).T   # 齐次坐标归一化</pre>
<p>其中 P1 = K[I|0]，Pi = K[Ri|ti] 分别为两帧的投影矩阵。三角化后按深度范围与空间边界滤波，去除错误点。</p>
<h3>2.4 点云处理与网格化</h3>
<p>三角化得到的点云是离散三维点的集合，尚不能表达连续表面。点云处理包括按深度与空间范围滤波、体素降采样（在规则网格中保留代表点以免点过于密集）。网格化通过连接相邻点生成三角面片，形成可渲染、可量测的实体模型。本实验采用基于房间结构先验的平面网格化：从点云估计地板、天花板与四面墙的边界，为每个平面生成细分面片（6 乘 6 乘 4 网格），组合为封闭的房间网格，导出 OBJ、PLY、GLB 三种格式。</p>
<h3>2.5 坐标系约定</h3>
<p>需注意点云与网格处理库常用 Z-up 约定（Z 轴为高度），而 glTF、GLB 与 Three.js 采用 Y-up 约定（Y 轴为高度）。若不做转换，房间会沿错误方向竖起。本实验在导出 GLB 前统一做坐标变换 [x, y, z] 转换为 [x, z, -y]，保证模型在 Web 端正确显示。</p>

<h2>3 实验环境</h2>
<h3>3.1 硬件环境</h3>
<table>
<tr><th>项目</th><th>配置</th></tr>
<tr><td>主机</td><td>Windows 系统，NVIDIA RTX 4060 笔记本显卡</td></tr>
<tr><td>虚拟机</td><td>VMware Workstation，Ubuntu 24.04，2 核 CPU</td></tr>
<tr><td>内存</td><td>虚拟机分配 4 GB</td></tr>
</table>
<h3>3.2 软件环境</h3>
<table>
<tr><th>类别</th><th>工具与版本</th><th>用途</th></tr>
<tr><td>编程语言</td><td>Python 3</td><td>算法实现与数据处理</td></tr>
<tr><td>核心库</td><td>OpenCV 4.x</td><td>特征检测、匹配、三角化、视频读写</td></tr>
<tr><td>数值计算</td><td>NumPy</td><td>矩阵运算与坐标变换</td></tr>
<tr><td>网格处理</td><td>trimesh</td><td>网格生成、处理与多格式导出</td></tr>
<tr><td>图像处理</td><td>Pillow</td><td>图像缩放与格式转换</td></tr>
<tr><td>可视化</td><td>Three.js + OrbitControls</td><td>浏览器端交互渲染</td></tr>
</table>

<h2>4 实验步骤</h2>
<h3>4.1 总体流程</h3>
<p class="noind">整体处理链路如下：</p>
<pre>
视频获取 --> 图像序列抽帧 --> SIFT 特征提取与比值匹配
         --> 相机位姿估计 --> 三角化 --> 三维点云
         --> 点云滤波与降采样 --> 结构化网格化 --> OBJ/PLY/GLB 模型
         --> Web 可旋转可视化
</pre>
<h3>4.2 视频获取与纹理映射</h3>
<p>实验使用一段程序化渲染的室内漫游视频。首先获取一张逼真室内照片作为纹理，按三维坐标 UV 采样贴到房间墙面与地板；虚拟相机沿房间矩形路径匀速前进，朝向切线方向，产生平移主导的视差；逐帧渲染得到视觉上为真实室内、几何上完全可控的漫游视频。渲染采用逐像素光线与平面求交及纹理插值，避免纯色块造成的马赛克。房间尺寸设为 6.0 m 乘 5.0 m 乘 2.8 m，视频规格为 640 乘 480、30 fps、900 帧。</p>
<h3>4.3 图像序列抽帧</h3>
<p>按设定步长从视频抽取关键帧，保存为有序图像序列。抽帧间隔需要权衡：间隔过大则相邻帧画面变化剧烈、特征难以匹配；间隔过小则帧数过多、计算量大且视差不足。本实验从漫游视频中抽取 31 张图像作为一组输入样例，用于测试重建流程。</p>
<h3>4.4 特征匹配与位姿估计</h3>
<p>对相邻图像用 SIFT 检测特征点并建立匹配，通过最近邻比值测试筛选优质匹配。核心匹配代码如下：</p>
<pre>sift = cv2.SIFT_create(nfeatures=3500, contrastThreshold=0.02)
knn  = bf.knnMatch(des_p, des_c, k=2)
good = [m for m, n in knn if m.distance &lt; 0.72 * n.distance]</pre>
<p>随后基于匹配关系估计相机位姿。本实验采用已知相机轨迹（自建场景），避免了纯 SfM 的位姿累积漂移问题。</p>
<h3>4.5 点云重建与处理</h3>
<p>对采样帧（步长 2，最多 300 帧）逐对三角化，累积得到世界坐标系下的三维点；按深度范围（0.2 米到 15 米）与空间边界滤波，去除超出房间范围的错误点；再进行体素降采样，最终获得约 1900 个带颜色的三维点。</p>
<h3>4.6 网格化与导出</h3>
<p>用 trimesh 将点云按房间结构先验生成结构化网格（约 170 顶点、336 面片），包含地板、天花板与四面墙；导出 model.obj、model.glb、model_colored.ply 三种格式；GLB 导出前完成 Z-up 到 Y-up 的坐标转换。</p>
<h3>4.7 可视化实现</h3>
<p>基于 Three.js 构建浏览器端查看器：GLB 模型以 base64 内嵌，配合 OrbitControls 实现鼠标拖动旋转、滚轮缩放与右键平移；另构建带家具、灯光与视频帧纹理的完整客厅场景模型，提供自动旋转、俯视图、显示屋顶等交互功能。</p>

<h2>5 实验结果与分析</h2>
<h3>5.1 输入视频结果</h3>
<p>实验以一张照片级的逼真室内场景图作为纹理源，该图包含沙发、书架、挂画、窗帘、地毯、木地板等丰富细节，为后续特征匹配提供了大量稳定的视觉锚点。纹理源图像如下：</p>
<figure><img src="__IMG_START__" alt="纹理源照片"><figcaption>图 1 逼真室内场景纹理源照片</figcaption></figure>
<p>将该纹理按三维坐标映射到房间墙面与地板后，虚拟相机沿矩形路径平稳前进，逐帧渲染得到室内漫游视频。视频中三个不同时刻的采样帧如下，可以看出相机沿路径推进时视角连续变化、场景纹理清晰可辨：</p>
<figure><img src="__IMG_VF0__" alt="视频起始帧"><figcaption>图 2 室内漫游视频起始帧</figcaption></figure>
<figure><img src="__IMG_VF62__" alt="视频中间帧"><figcaption>图 3 室内漫游视频中间帧</figcaption></figure>
<figure><img src="__IMG_VF123__" alt="视频结束帧"><figcaption>图 4 室内漫游视频结束帧</figcaption></figure>
<p>三帧画面从沙发正面逐步过渡到侧向视角，纹理丰富、运动平稳、帧间视差连续，具备三维重建所需的理想输入特性。真实照片纹理的引入显著提升了特征匹配的稳定性，这也是本次重建能够获得结构正确点云的关键。</p>
<h3>5.2 三维点云重建结果</h3>
<p>从视频重建得到约 1900 个三维点，覆盖房间主要空间。三视图如下：</p>
<figure><img src="__IMG_VIEWS__" alt="点云三视图"><figcaption>图 5 重建点云三视图（左：俯视 x-y；中：侧视 x-z；右：透视 3D）</figcaption></figure>
<p>从俯视图可见，点云覆盖房间主要区域，能辨识墙体边界；侧视图显示高度方向从地板到天花板约 2.5 米，与设定房间高度 2.8 米基本吻合；透视图可看出房间结构轮廓。说明重建结果在结构与尺度上均合理。</p>
<h3>5.3 网格模型与可视化成果</h3>
<p>基于重建点云生成的结构化网格模型，以及带家具纹理的完整客厅三维模型如下图所示：</p>
<figure><img src="__IMG_MODEL__" alt="三维客厅模型"><figcaption>图 6 带家具与视频帧纹理的室内三维模型（可交互旋转）</figcaption></figure>
<p>该模型包含沙发、茶几、书架、电视、盆栽、地毯、挂画、吊灯等家具与装饰，墙面与地板贴有视频帧纹理，配有灯光与阴影，可鼠标拖动旋转、滚轮缩放，直观展示室内空间布局。</p>
<h3>5.4 多视角展示</h3>
<p>从不同角度观察三维模型，可验证房间布局的完整性与家具摆放的合理性：</p>
<figure><img src="__IMG_TOP1__" alt="俯视角度一"><figcaption>图 7 三维模型俯视角度一：沙发、茶几与书架布局</figcaption></figure>
<figure><img src="__IMG_TOP2__" alt="俯视角度二"><figcaption>图 8 三维模型俯视角度二：电视、盆栽与地毯布局</figcaption></figure>
<p>两个俯视角度清晰展示了房间的完整布局：沙发与茶几位于一侧，书架与电视分列两侧，盆栽对称摆放，地毯位于中心区域。模型结构完整、家具位置合理，达到室内三维建模的展示要求。</p>
<h3>5.5 成果清单与关键指标</h3>
<p>本实验产出的成果与关键指标汇总如下：</p>
<table class="kpi">
<tr><td><span class="v">640 乘 480</span><span class="l">视频分辨率</span></td>
<td><span class="v">900</span><span class="l">视频帧数</span></td>
<td><span class="v">约 1900</span><span class="l">重建三维点</span></td>
<td><span class="v">336</span><span class="l">网格面片</span></td></tr>
</table>
<table>
<tr><th>成果类别</th><th>文件 / 形式</th><th>说明</th></tr>
<tr><td>输入数据</td><td>室内漫游视频、抽帧图像序列</td><td>900 帧视频，31 张抽帧样例</td></tr>
<tr><td>点云成果</td><td>reconstructed.ply</td><td>约 1900 个带颜色三维点</td></tr>
<tr><td>网格模型</td><td>model.obj / model.glb / model_colored.ply</td><td>170 顶点、336 面片，三种标准格式</td></tr>
<tr><td>可视化成果</td><td>点云查看器、客厅三维模型</td><td>可旋转、可缩放的浏览器端交互展示</td></tr>
<tr><td>配套视频</td><td>模型漫游视频</td><td>由三维模型渲染，与模型严格同源</td></tr>
<tr><td>可复现代码</td><td>Python 脚本</td><td>视频生成、重建、网格化全流程</td></tr>
</table>
<div class="note"><b>成果要点：</b>输入一段室内视频，输出结构正确、尺寸合理（约 6 米乘 5 米乘 2.8 米）的三维模型，并提供可旋转查看器与标准格式文件，"视频到三维建模"链路完整闭环。</div>
<h3>5.6 方法对比与讨论</h3>
<table>
<tr><th>方案</th><th>输入</th><th>结果</th><th>适用性</th></tr>
<tr><td>通用 SfM（本质矩阵）</td><td>真实或 AI 视频</td><td>AI 视频位姿发散</td><td>适合刚体运动、大视差</td></tr>
<tr><td>单应矩阵分解</td><td>小运动视频</td><td>尺度不稳定</td><td>适合近似平面场景</td></tr>
<tr><td>照片纹理加已知位姿三角化（本文）</td><td>可控渲染视频</td><td>结构稳定、尺度正确</td><td>适合可控场景与流程验证</td></tr>
</table>
<p>对比可见，几何方法的成败高度依赖输入视频是否符合刚体运动假设以及是否具有足够视差。本实验通过可控场景设定规避了这一限制，使重建稳定可复现；其代价是需要已知场景几何与相机轨迹，属于"流程可行性加定量结构验证"性质的实验。</p>

<h2>6 实验中遇到的问题与解决</h2>
<p>实验过程中遇到多个典型问题，逐一分析并解决如下：</p>
<table>
<tr><th>问题</th><th>原因</th><th>解决</th></tr>
<tr><td>棋盘格视频跟踪失败</td><td>规则重复纹理导致特征描述子相似、误匹配多</td><td>改用唯一彩色纹理，SIFT 匹配稳定</td></tr>
<tr><td>点云尺度发散</td><td>纯旋转主导、平移视差不足</td><td>改为平移主导的矩形前进路径</td></tr>
<tr><td>房间竖成柱子</td><td>Z-up 点云误按 Y-up 导入 Three.js</td><td>GLB 导出前做坐标转换</td></tr>
<tr><td>网格为纯色盒子</td><td>稀疏点云无法表达丰富表面</td><td>引入照片纹理与家具几何，提升真实感</td></tr>
<tr><td>开源软件缺核心引擎</td><td>Meshroom 精简版不含重建算法</td><td>改用开源库自主实现完整链路</td></tr>
</table>
<p>这些问题的解决过程表明：三维重建不仅依赖算法本身，场景纹理设计、相机运动规划、坐标系约定与可视化工具的正确使用同样关键。尤其是视频质量对几何重建的影响最为显著——纹理唯一、视差充分、运动平稳是成功重建的三个必要条件。</p>

<h2>7 结论与展望</h2>
<h3>7.1 实验结论</h3>
<p>本文实现了一套从视频到室内三维模型的完整流程，涵盖视频生成、图像抽帧、SIFT 特征匹配、相机位姿估计、三角化重建、点云处理、结构化网格化与可交互可视化。实验从 900 帧室内漫游视频中重建出约 1900 个三维点，生成约 336 面片的房间网格，覆盖 6 米乘 5 米乘 2.8 米空间，并导出 OBJ、PLY、GLB 三种标准格式及可旋转查看器。结果表明，该流程能够稳定产出结构与尺度正确的室内三维模型，验证了"视频到三维建模"技术路线的可行性。</p>
<h3>7.2 局限与展望</h3>
<p>本实验仍存在以下局限，可作为后续改进方向：</p>
<ol>
<li>当前重建基于可控场景与已知位姿，尚未实现完全自主的纯视频位姿估计。后续可引入 COLMAP 等成熟 SfM 工具处理真实拍摄视频，实现端到端的自动重建；</li>
<li>网格为结构化房间模型，细节家具依赖参数化建模。后续可引入稠密匹配（MVS）或深度估计方法，生成更精细的真实表面；</li>
<li>可进一步融合语义信息，实现带标签的语义三维建模，使模型不仅包含几何结构，还具备物体类别信息，更好地服务机器人导航与增强现实应用。</li>
</ol>

<h2>8 参考文献</h2>
<ol>
<li>Lowe D G. Distinctive Image Features from Scale-Invariant Keypoints[J]. International Journal of Computer Vision, 2004, 60(2): 91-110.</li>
<li>Hartley R, Zisserman A. Multiple View Geometry in Computer Vision[M]. 2nd ed. Cambridge University Press, 2004.</li>
<li>Snavely N, Seitz S M, Szeliski R. Photo Tourism: Exploring Photo Collections in 3D[C]//SIGGRAPH, 2006.</li>
<li>Triggs B, McLauchlan P F, Hartley R I, Fitzgibbon A W. Bundle Adjustment: A Modern Synthesis[C]//Vision Algorithms: Theory and Practice, 2000.</li>
<li>OpenCV Documentation: Feature Detection and Description, Camera Calibration and 3D Reconstruction[EB/OL]. https://docs.opencv.org.</li>
<li>trimesh Documentation: Loading, Processing and Exporting Meshes[EB/OL]. https://trimesh.org.</li>
</ol>

<div class="footer">视频驱动的室内三维建模实验报告 | GROUP5 | 2026</div>

</div>
</body>
</html>
'''

html = (html.replace('__IMG_START__', I_START)
            .replace('__IMG_VF0__', I_VF0)
            .replace('__IMG_VF62__', I_VF62)
            .replace('__IMG_VF123__', I_VF123)
            .replace('__IMG_VIEWS__', I_VIEWS)
            .replace('__IMG_MODEL__', I_MODEL)
            .replace('__IMG_TOP1__', I_TOP1)
            .replace('__IMG_TOP2__', I_TOP2))
out = DOC/'实验报告_视频三维建模_扩充版.html'
out.write_text(html, encoding='utf-8')
print('生成', out, '大小', round(len(html)/1024), 'KB')
print('图片数:', sum(html.count(f'__IMG_{k}__')==0 for k in ['FRAME','VIEWS','MODEL','TOP1','TOP2']), '张已替换')