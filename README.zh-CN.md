# Body Retopology

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md) · **简体中文**

在 Blender 中根据角色体型设计布线，比较不同视角下的轮廓、高光走势和关节弯曲时的变形。

<table>
  <tr><th width="50%">v8 · 美术师设计，AI 辅助</th><th width="50%">v10 · AI 设计，美术师审核并指导调整</th></tr>
  <tr>
    <td><img src="docs/cards/planv8.png" alt="v8 · 从后侧斜视角观察肩胛骨、腰部和骨盆周围的布线" width="100%"></td>
    <td><img src="docs/cards/planv10.png" alt="v10 · 从后侧斜视角观察肩胛骨、腰部和骨盆周围的布线" width="100%"></td>
  </tr>
</table>

<sub>Torso Retopology R&amp;D · 6.3 Astra · 两个版本使用同一素体。请沿着标色的边线，从肩胛骨下角一直看到侧腰和骨盆。</sub>

## 为什么使用这款工具？

经过长期实践，美术师们已经总结出许多布线原则，帮助关节自然弯曲、保持身体的体积感。但每换一种体型，仍要花不少时间重新确定边线在哪里转向、间距多大、如何衔接。

Body Retopology 会分析素体的曲率、横截面和多个方向的轮廓，自动生成一组 3D 布线方案。计算时可以继续处理其他工作。结果出来后，再结合角色的解剖结构、表面明暗和绑定后的变形，挑选并调整合适的路径。

## 两种起步方式

**从高模开始**  
只需提供高模素体。工具会沿着身体宽窄变化的位置、表面的凸脊与凹谷，以及斜视角下的轮廓寻找候选路径。也可以手动绘制 3D 引导曲线。

**从美术师的布线样例开始**  
指定希望沿用的网格或引导曲线。工具会保留路径的分支与汇合关系，将它们贴合到新素体表面，并标出位移过大或可能误贴到邻近表面的部分，方便优先检查。

**没有参考样例也能开始**

AI 会主动查找相关部位的解剖资料和体型相近的模型布线案例，结合当前角色的曲面起伏、明暗变化和关节运动，记录采纳或放弃每种方案的原因。无法联网时，也可以通过 [18 张分区对照图](body-retopology/references/research.md#paired-studies)，从同一角度对照解剖标志与实际网格走线。

## 躯干布线重设计 · v8 与 v10

两个版本都以同一高模为基准。我们重点比较了**表面明暗的细微起伏**和**轮廓与高模的吻合程度**。v8 由美术师设计布线，AI 辅助完成。v10 由 AI 提出方案，美术师审核并指导调整。

### 减少腰臀过渡处的高光波纹

在 v8 中，从腰部延伸下来的高光在臀沟上方出现了细小的波纹。v10 沿脊柱两侧布置了两层 U 形边线，另外用独立的边线勾勒骨盆边缘和左右两侧臀部的弧度。

![从高模起伏、表面曲率、3D 引导曲线到网格连接，再对比 v8 和 v10 的高光和误差图，共六步。](docs/workflow/shade-zh-CN.png)

05 和 06 中的虚线椭圆标出了同一测量区域。热力图越接近红色，表示与高模的亮度差越大。下半部的波纹减少了，上半部的误差有所增加。

<details>
<summary>查看相同灯光下 v8 和 v10 的原始渲染图</summary>

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/studio_v8.png" alt="v8 · 相同光照下腰部和臀部上方的高光" width="100%"></td>
    <td><img src="docs/cards/studio_v10.png" alt="v10 · 相同光照下腰部和臀部上方的高光" width="100%"></td>
  </tr>
</table>

<sub>Blender EEVEE · 后侧斜视角 143° · 相对于高模的局部亮度误差（RMS）从 2.82 降至 2.19。采样区域下半部的误差减小，上半部的误差增大。</sub>

</details>

### 为什么在腰部和骨盆周围增加面数

从腰部最细处到骨盆，身体轮廓逐渐变宽。为了从斜侧面看也能保留这段弧度，我们缩小了这里的边线间距。胸部与上背部减少了 36 个面，肋骨周围与腰部增加了 110 个面，腹部与骨盆增加了 182 个面。

![各区域的面数与 8 个方向的轮廓误差。黄色带标出平均误差降幅最大的高度区间。](docs/workflow/budget-zh-CN.png)

躯干面数增加了 9.5%，8 个方向的平均轮廓误差降低了 42.0%。黄色带标出了误差降幅最大的骨盆区域，高度为 580–585 mm。

<details>
<summary>查看正面布线原图</summary>

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/facev8.png" alt="v8 · 躯干正面的线框与主要布线路径" width="100%"></td>
    <td><img src="docs/cards/facev10.png" alt="v10 · 躯干正面的线框与主要布线路径" width="100%"></td>
  </tr>
</table>

<sub>躯干总面数 2,686 → 2,942 · 8 个方向的平均轮廓误差 0.1345 → 0.0781 mm · 全身折合三角面数 12,660 → 13,056</sub>

</details>

<details>
<summary>查看原始对比的测量条件与数据</summary>

图片与数据来自躯干拓扑研发图卡。这里比较的是当时的两个作品版本，两种输入方式的性能差异尚未单独测试。

图 03 的引导曲线根据 v10 的实际边线坐标重建。轮廓测量从 535 mm 到 745 mm，每隔 0.5 mm 采样。图表按 5 mm 区间取均值，黄色区间内的平均误差从 0.420 mm 降至 0.185 mm。

两个版本均采用静止 T 姿势。躯干面数的统计范围为面中心距身体中线不超过 90 mm、高度在 535 至 805 mm 之间的区域。v10 的躯干包含 2,926 个四边面和 16 个三角面。轮廓测量选取了手臂无遮挡的 421 个高度，每个高度测量 8 个方向。

局部高光对比采用相同的采样区域。整体亮度误差受法线设置影响。按保存时的设置，v8 使用传递法线，v10 使用网格默认法线，8 个视角的平均绝对误差分别为 1.04 和 1.47。两者都使用默认法线时，数值分别为 1.61 和 1.47。本案例未测量绑定后的变形或 GPU 开销。

[v8 局部热力图](docs/cards/ripple_v8.png) · [v10 局部热力图](docs/cards/ripple_v10.png) · [全部 32 项测量数据](docs/cards/measurements.zh-CN.csv) · [全部 3,368 个轮廓采样点](docs/workflow/silhouette.csv)

</details>

## 关节应用实例 · v11 的肘部

肘部后侧的骨性突起称为尺骨鹰嘴，周围有一圈浅沟。v11 保留了沿浅沟走向的原有边线，并在内侧增加了一圈环绕鹰嘴的边线。

![从定位尺骨鹰嘴和周围浅沟，到连接内外两圈边线并从后方检查法线的六个步骤。](docs/workflow/elbow-zh-CN.png)

<sub>每侧肘部增加了 14 个四边面。静止姿势下，从后方测得的平均法线误差从 2.60° 降至 1.90°。仅修改双肘后，全身网格折合 13,112 个三角面。v11 进一步调整双膝后，全身网格折合 13,184 个三角面。</sub>

## 使用方法

[体表解剖图谱](body-retopology/references/anatomy/index.html)展示了直接绘制在 [Blender 官方素体](https://www.blender.org/download/demo-files/)表面的 3D 曲线。在[可编辑的 Blender 文件](body-retopology/references/anatomy/Body-Surface-Atlas.blend)中选择场景，即可查看对应部位的相机和贝塞尔曲线。[阅读 PDF](body-retopology/references/anatomy/Body-Retopology-Atlas.pdf) · [资料来源与署名](body-retopology/references/anatomy/Sources.md)

[Body Retopology 技能](body-retopology/SKILL.md)负责布线设计和检查。[内置的 QuadLoom 分支](body-retopology/vendor/quadloom/GUIDE.md)辅助移动边线、逐排连接网格面。形状分析、样例拟合、布线设计和分区检查都可以单独运行。

[入门与运行步骤](body-retopology/references/run.md) · [输入方式](body-retopology/references/proposals.md) · [解剖、明暗与变形检查](body-retopology/references/edge-flow.md) · [QuadLoom MIT 许可证](body-retopology/vendor/quadloom/LICENSE)

## 后续计划

下一步计划沿服装裁剪线进行局部重拓扑，只重建受影响的区域，减少同一素体适配不同服装时的重复工作。
