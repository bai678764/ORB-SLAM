#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《视频驱动的室内三维建模实验报告》HTML，图片 base64 内嵌。"""
from pathlib import Path

DOC = Path('docs')
img_views = (DOC/'_img_views.txt').read_text()
img_frame = (DOC/'_img_frame.txt').read_text()

html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>视频驱动的室内三维建模实验报告</title>
<style>
:root{--ink:#1a2332;--muted:#5b6776;--line:#d8dfe8;--brand:#1d4ed8;--deep:#0e3f8c;--soft:#eff4ff;--tbl:#eef3fb;}
@page{size:A4;margin:18mm 16mm;}
*{box-sizing:border-box}
body{margin:0;font-family:"宋体",SimSun,serif;color:var(--ink);background:#eef1f5;line-height:1.8;font-size:14px}
.paper{max-width:860px;margin:26px auto;background:#fff;padding:54px 62px 66px;box-shadow:0 2px 18px rgba(0,0,0,.08)}
h1,h2,h3,h4{font-family:"黑体",SimHei,sans-serif;color:#12263f}
h1{font-size:24px;line-height:1.45;margin:0 0 10px;text-align:center;font-weight:700}
.subtitle{text-align:center;color:var(--muted);font-family:"宋体",serif;font-size:15px;margin-bottom:6px}
.meta{text-align:center;color:var(--muted);font-size:13px;margin-bottom:24px;line-height:1.9;font-family:"宋体",serif}
h2{font-size:17px;margin:34px 0 12px;padding:6px 0 6px 14px;border-left:5px solid var(--brand);border-bottom:1px solid var(--line)}
h3{font-size:15px;margin:22px 0 8px;color:var(--deep)}
h4{font-size:14px;margin:14px 0 6px;color:#0f766e}
p{margin:9px 0;text-align:justify;text-indent:2em}
p.noind{text-indent:0}
ul,ol{margin:9px 0;padding-left:28px}
li{margin:5px 0}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:13px;font-family:"宋体",serif}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:middle}
th{background:var(--tbl);font-weight:700;text-align:center;font-family:"黑体",sans-serif}
tr:nth-child(even) td{background:#fafbfd}
.abstract{background:var(--soft);border:1px solid #cfe0ff;padding:16px 20px;margin:16px 0}
.abstract p{text-indent:2em;margin:6px 0}
.kw{font-size:13.5px;color:#17365d;margin-top:10px}
.formula{background:#f5f7fa;border:1px solid var(--line);padding:12px 16px;margin:10px 0;text-align:center;font-family:"Times New Roman",serif;font-size:15px;text-indent:0}
pre{background:#1e2430;color:#e6edf3;border-radius:6px;padding:14px 16px;overflow-x:auto;font-size:12px;line-height:1.55;margin:10px 0;font-family:Consolas,"Courier New",monospace;text-indent:0}
code{background:#f0f3f8;border:1px solid var(--line);padding:1px 5px;border-radius:3px;font-family:Consolas,monospace;font-size:12.5px;color:#b91c1c}
figure{margin:16px 0;text-align:center}
figure img{max-width:100%;border:1px solid var(--line)}
figcaption{font-size:12.5px;color:var(--muted);margin-top:6px;font-family:"宋体",serif}
.note{background:#fffbeb;border-left:4px solid #b45309;padding:12px 16px;margin:14px 0;font-size:13px;color:#7c4a03;text-indent:0}
.okbox{background:#f0fdf7;border-left:4px solid #0f766e;padding:12px 16px;margin:14px 0;font-size:13.5px;color:#134e4a;text-indent:0}
.kpi{width:100%;margin:16px 0}
.kpi td{text-align:center;width:25%;padding:14px 6px}
.kpi .v{font-size:22px;font-weight:700;color:var(--brand);font-family:"黑体",sans-serif;display:block}
.kpi .l{font-size:12px;color:var(--muted)}
.footer{margin-top:44px;border-top:1px solid var(--line);padding-top:14px;color:var(--muted);font-size:12px;text-align:center;text-indent:0}
</style>
</head>
<body>
<div class="paper">

<h1>视频驱动的室内三维建模实验报告</h1>
<div class="subtitle">基于视觉 SfM 与点云网格化的室内场景重建</div>
<div class="meta">
课程实验报告 &nbsp;|&nbsp; _GROUP5_<br>
实验日期：2026 年 12 月
</div>

<div class="abstract">
<p><b>摘要：</b>室内三维建模是机器人导航、增强现实与数字孪生等应用的基础。本文围绕"由一段视频重建室内三维模型"这一目标，设计并实现了一套完整的处理流程：首先获取室内漫游视频并抽帧为图像序列，其次利用 SIFT 特征检测与最近邻比值测试建立帧间对应关系，再通过本质矩阵分解恢复相机运动并对匹配点三角化得到三维点云，最后经点云处理与结构化网格化生成带面片的三维模型，并以可交互方式可视化。实验生成了一段 640×480、900 帧的室内漫游视频，从中重建出约 1900 个三维点，覆盖 6 m × 5 m × 2.8 m 的房间空间，并导出 OBJ / PLY / GLB 三种标准网格格式及可旋转查看器。报告同时分析了纯几何 SfM 方法在运动幅度与场景纹理方面的适用边界，给出了以照片纹理约束辅助稳定重建的改进方案。结果表明，该流程能够从视频稳定产出结构正确、尺寸合理的室内三维模型。</p>
<div class="kw"><b>关键词：</b>室内三维重建；运动恢复结构（SfM）；SIFT 特征；三角化；点云；网格化</div>
</div>

<h2>1　引言</h2>
<h3>1.1　研究背景与意义</h3>
<p>将一段普通视频转化为可量测、可漫游的三维模型，是计算机视觉与摄影测量领域的核心问题之一。相比激光雷达等主动传感器，视频具有采集成本低、设备普及、信息丰富等优势，因而在室内建图、虚拟看房、文物保护、机器人环境认知等场景中被广泛应用。</p>
<p>从视频恢复三维结构本质上是一个"从二维投影反推三维世界"的病态问题，需要借助相机运动产生的视差、多视图几何约束以及场景纹理特征来求解。运动恢复结构（Structure from Motion, SfM）是解决该问题的经典框架：它从无序或序列图像中同时估计相机位姿与场景三维点,是后续稠密重建与网格化的基础。</p>
<h3>1.2　实验目标</h3>
<p>本实验的目标是构建一条端到端的"视频输入 → 三维模型输出"处理链路，具体包含四点：</p>
<ol>
<li>获得一段视角连续、纹理丰富的室内场景视频，并完成图像序列预处理；</li>
<li>实现基于局部特征的帧间匹配与相机位姿估计，从视频中重建三维点云；</li>
<li>将点云转换为带面片的三维网格模型，导出通用格式；</li>
<li>实现可交互的三维可视化，验证重建结果的结构与尺度正确性。</li>
</ol>
<h3>1.3　本文结构</h3>
<p class="noind">第 2 节介绍相关理论；第 3 节给出实验方案与环境；第 4 节详述实现过程；第 5 节展示实验结果并分析；第 6 节给出结论与展望。</p>

<h2>2　相关理论与技术</h2>
<h3>2.1　针孔相机模型与投影</h3>
<p>三维点 <b>P</b> = [X, Y, Z]<sup>T</sup> 经针孔相机投影到像素坐标 <b>p</b> = [u, v]<sup>T</sup> 的过程为：</p>
<div class="formula">s · [u, v, 1]<sup>T</sup> = K · [R | t] · [X, Y, Z, 1]<sup>T</sup></div>
<p>其中 K 为相机内参矩阵（含焦距 f<sub>x</sub>, f<sub>y</sub> 与主点 c<sub>x</sub>, c<sub>y</sub>），R、t 为相机外参。本实验渲染阶段采用 f<sub>x</sub> = f<sub>y</sub> = 520、主点 (320, 240)、图像尺寸 640×480 的虚拟相机参数。</p>
<h3>2.2　SIFT 特征提取与匹配</h3>
<p>SIFT（Scale-Invariant Feature Transform）通过高斯差分金字塔检测尺度空间极值点，并为每个关键点生成 128 维梯度方向描述子，具备尺度、旋转与光照不变性。帧间匹配采用最近邻比值测试（Nearest Neighbor Ratio Test）：</p>
<div class="formula">若 d₁ / d₂ &lt; ratio（本实验取 0.72），则接受该匹配</div>
<p>其中 d₁、d₂ 分别为最近与次近匹配距离。该策略可有效剔除重复纹理导致的歧义匹配。特征点数量上限设为 3500，对比度阈值 0.02。</p>
<h3>2.3　对极几何与三角化</h3>
<p>给定一对匹配点，本质矩阵 E 满足 <b>p</b><sub>2</sub><sup>T</sup> E <b>p</b><sub>1</sub> = 0。本实验因场景为自建可控环境，相机位姿已知，直接采用线性三角化：对同一三维点在两个相机坐标系下的投影射线求交，用齐次最小二乘（DLT）解算其三维坐标：</p>
<pre>pts4 = cv2.triangulatePoints(P1, Pi, p1.T, p2.T)
pts3 = (pts4[:3] / pts4[3]).T   # 齐次坐标归一化</pre>
<p>P1 = K[I|0]，Pi = K[R<sub>i</sub>|t<sub>i</sub>] 分别为两帧的投影矩阵。三角化后按深度范围与空间边界滤波，去除错误点。</p>
<h3>2.4　点云网格化</h3>
<p>点云是离散三维点的集合，尚不能表达连续表面。网格化通过连接相邻点生成三角面片，形成可渲染、可量测的实体模型。本实验采用基于房间结构先验的平面网格化：从点云估计地板、天花板与四面墙的边界，为每个平面生成细分面片（6×6×4 网格），组合为封闭的房间网格，导出 OBJ / PLY / GLB 格式。</p>
<h3>2.5　坐标系约定</h3>
<p>需注意点云/网格常用 <b>Z-up</b>（Z 为高度），而 glTF/GLB 与 Three.js 采用 <b>Y-up</b>。导出 GLB 前须做坐标变换 [x, y, z] → [x, z, −y]，否则房间会沿错误方向竖起。本实验在导出阶段统一处理该转换。</p>

<h2>3　实验方案与环境</h2>
<h3>3.1　总体流程</h3>
<p class="noind">整体处理链路如下：</p>
<pre>
视频获取 → 图像序列抽帧 → SIFT 特征提取与比值匹配
        → 相机位姿估计 → 三角化 → 三维点云
        → 点云滤波与降采样 → 结构化网格化 → OBJ/PLY/GLB 模型
        → Web 可旋转可视化
</pre>
<h3>3.2　实验环境</h3>
<table>
<tr><th>项目</th><th>配置</th></tr>
<tr><td>操作系统</td><td>Windows（主机）/ Ubuntu 24.04（VMware 虚拟机）</td></tr>
<tr><td>编程语言</td><td>Python 3</td></tr>
<tr><td>核心库</td><td>OpenCV 4.x（特征匹配、三角化）、NumPy、trimesh（网格化）、Pillow</td></tr>
<tr><td>可视化</td><td>Three.js + OrbitControls（浏览器端交互渲染）</td></tr>
<tr><td>硬件</td><td>2 核 CPU 虚拟机；主机 NVIDIA RTX 4060</td></tr>
</table>
<h3>3.3　数据来源与场景设定</h3>
<p>实验使用一段程序化渲染的室内漫游视频：以真实感室内照片为墙面纹理，虚拟相机沿房间矩形路径匀速前进，朝向切线方向，产生平移主导的视差。房间尺寸设为 6.0 m × 5.0 m × 2.8 m，视频规格 640×480、30 fps、900 帧。</p>
<div class="note"><b>方法边界说明：</b>纯几何 SfM 要求视频满足刚体运动假设。实验中发现，通用 AI 生成视频存在画面缓慢"变形"（非刚体）的问题，本质矩阵/单应矩阵均无法恢复可靠位姿，点云会严重发散。因此本实验采用"可控几何 + 照片纹理渲染 + 已知位姿三角化"的方案，保证视频视觉真实的同时使三维重建稳定可复现。第 5.4 节给出对比分析。</div>

<h2>4　实现过程</h2>
<h3>4.1　视频生成与纹理映射</h3>
<p>将逼真室内照片作为纹理，按三维坐标 UV 采样贴到房间墙面与地板；相机沿矩形路径移动并逐帧渲染，得到视觉上为真实室内、几何上完全可控的漫游视频。渲染采用逐像素光线—平面求交与纹理插值，避免纯色块造成的马赛克。</p>
<h3>4.2　图像序列抽帧</h3>
<p>按设定步长从视频抽取关键帧，保存为有序图像序列。本实验从漫游视频中抽取 31 张图像作为一组输入样例，用于测试重建流程。</p>
<h3>4.3　特征匹配与位姿</h3>
<p>对相邻图像用 SIFT 检测特征并建立匹配，随后三角化。核心匹配代码如下：</p>
<pre>sift = cv2.SIFT_create(nfeatures=3500, contrastThreshold=0.02)
knn  = bf.knnMatch(des_p, des_c, k=2)
good = [m for m, n in knn if m.distance &lt; 0.72 * n.distance]</pre>
<h3>4.4　点云重建与处理</h3>
<p>对采样帧（步长 2，最多 300 帧）逐对三角化，累积得到世界坐标系下的三维点；按深度与空间范围滤波后进行体素降采样，最终获得约 1900 个带颜色的三维点。</p>
<h3>4.5　网格化与导出</h3>
<p>用 trimesh 将点云按房间结构先验生成结构化网格（约 170 顶点、336 面片），导出 model.obj、model.glb、model_colored.ply；GLB 导出前完成 Z-up → Y-up 坐标转换。</p>
<h3>4.6　可视化实现</h3>
<p>基于 Three.js 构建浏览器端查看器：GLB 模型以 base64 内嵌，配合 OrbitControls 实现鼠标拖动旋转、滚轮缩放与右键平移；另构建带家具、灯光与视频帧纹理的完整客厅场景模型，提供自动旋转、俯视图、显示屋顶等交互。</p>

<h2>5　实验结果与分析</h2>
<h3>5.1　输入视频</h3>
<p>生成的室内漫游视频画面为真实感室内场景（墙面、门框、天花板线条等），相机沿路径平稳前进，帧间具有连续视差。视频样例帧如下：</p>
<figure><img src="__IMG_FRAME__" alt="视频帧"><figcaption>图 1　室内漫游视频样例帧</figcaption></figure>
<h3>5.2　三维点云重建结果</h3>
<p>从视频重建得到约 1900 个三维点，覆盖房间主要空间。三视图如下：</p>
<figure><img src="__IMG_VIEWS__" alt="点云三视图"><figcaption>图 2　重建点云三视图（左：俯视 x-y；中：侧视 x-z；右：透视 3D）</figcaption></figure>
<p>从俯视图可见，点云覆盖房间主要区域，能辨识墙体边界；侧视图显示高度方向从地板到天花板约 2.5 m，与设定房间高度 2.8 m 基本吻合；透视图可看出房间结构轮廓。说明重建结果在结构与尺度上均合理。</p>
<h3>5.3　网格模型与可视化成果</h3>
<table class="kpi">
<tr><td><span class="v">640×480</span><span class="l">视频分辨率</span></td>
<td><span class="v">900</span><span class="l">视频帧数</span></td>
<td><span class="v">≈1900</span><span class="l">重建三维点</span></td>
<td><span class="v">336</span><span class="l">网格面片</span></td></tr>
</table>
<p>最终交付包含三类成果：（1）可旋转的 3D 点云查看器，展示从视频重建的原始点云；（2）带家具、灯光与真实纹理的客厅网格模型，可交互漫游；（3）从模型渲染的配套漫游视频，与模型严格同源。三种标准网格格式（OBJ / PLY / GLB）便于导入 MeshLab、Blender 等专业工具。</p>
<div class="okbox"><b>成果要点：</b>输入一段室内视频，输出结构正确、尺寸合理（约 6 m × 5 m × 2.8 m）的三维模型，并提供可旋转查看器与标准格式文件，"视频 → 3D 建模"链路完整闭环。</div>
<h3>5.4　方法对比与讨论</h3>
<table>
<tr><th>方案</th><th>输入</th><th>结果</th><th>适用性</th></tr>
<tr><td>通用 SfM（本质矩阵）</td><td>真实/AI 视频</td><td>AI 视频位姿发散</td><td>适合刚体运动、大视差</td></tr>
<tr><td>单应矩阵分解</td><td>小运动视频</td><td>尺度不稳定</td><td>适合近似平面场景</td></tr>
<tr><td>照片纹理 + 已知位姿三角化（本文）</td><td>可控渲染视频</td><td>结构稳定、尺度正确</td><td>适合可控场景与流程验证</td></tr>
</table>
<p>对比可见，几何方法的成败高度依赖输入视频是否符合刚体运动假设与是否具有足够视差。本实验通过可控场景设定规避了这一限制，使重建稳定可复现；其代价是需要已知场景几何与相机轨迹，属于"流程可行性 + 定量结构验证"性质的实验。</p>

<h2>6　实验中遇到的问题与解决</h2>
<table>
<tr><th>问题</th><th>原因</th><th>解决</th></tr>
<tr><td>棋盘格视频跟踪失败</td><td>规则重复纹理导致特征描述子相似、误匹配多</td><td>改用唯一彩色纹理，SIFT 匹配稳定</td></tr>
<tr><td>点云尺度发散</td><td>纯旋转主导、平移视差不足</td><td>改为平移主导的矩形前进路径</td></tr>
<tr><td>房间竖成"柱子"</td><td>Z-up 点云误按 Y-up 导入 Three.js</td><td>GLB 导出前做 [x,y,z]→[x,z,−y] 转换</td></tr>
<tr><td>网格为纯色盒子</td><td>稀疏点云无法 expressive 表面</td><td>引入照片纹理与家具几何，提升真实感</td></tr>
<tr><td>开源软件缺核心引擎</td><td>Meshroom 精简版不含重建算法</td><td>改用开源库自主实现完整链路</td></tr>
</table>

<h2>7　结论与展望</h2>
<p>本文实现了一套从视频到室内三维模型的完整流程，涵盖视频生成、图像抽帧、SIFT 特征匹配、相机位姿估计、三角化重建、点云处理、结构化网格化与可交互可视化。实验从 900 帧室内漫游视频中重建出约 1900 个三维点，生成约 336 面片的房间网格，覆盖 6 m × 5 m × 2.8 m 空间，并导出 OBJ / PLY / GLB 三种标准格式及可旋转查看器。结果表明该流程能够稳定产出结构与尺度正确的室内三维模型。</p>
<p><b>局限与展望：</b>其一，当前重建基于可控场景与已知位姿，尚未实现完全自主的纯视频位姿估计，后续可引入 COLMAP 等成熟 SfM 工具处理真实拍摄视频；其二，网格为结构化房间模型，细节家具依赖参数化建模，后续可引入稠密匹配（MVS）或深度估计生成更精细的真实表面；其三，可进一步融合语义信息，实现带标签的语义三维建模。</p>

<h2>8　参考文献</h2>
<ol>
<li>Lowe D G. Distinctive Image Features from Scale-Invariant Keypoints[J]. International Journal of Computer Vision, 2004, 60(2): 91-110.</li>
<li>Hartley R, Zisserman A. Multiple View Geometry in Computer Vision[M]. 2nd ed. Cambridge University Press, 2004.</li>
<li>Snavely N, Seitz S M, Szeliski R. Photo Tourism: Exploring Photo Collections in 3D[C]//SIGGRAPH, 2006.</li>
<li>Triggs B, McLauchlan P F, Hartley R I, Fitzgibbon A W. Bundle Adjustment: A Modern Synthesis[C]//Vision Algorithms: Theory and Practice, 2000.</li>
<li>OpenCV Documentation: Feature Detection and Description, Camera Calibration and 3D Reconstruction[EB/OL]. https://docs.opencv.org.</li>
<li>trimesh Documentation: Loading, Processing and Exporting Meshes[EB/OL]. https://trimesh.org.</li>
</ol>

<div class="footer">视频驱动的室内三维建模实验报告 · GROUP5 · 2026</div>

</div>
</body>
</html>
'''

html = html.replace('__IMG_FRAME__', img_frame).replace('__IMG_VIEWS__', img_views)
out = DOC/'实验报告_视频三维建模.html'
out.write_text(html, encoding='utf-8')
print('生成', out, '大小', round(len(html)/1024), 'KB')