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

## 从腰部延伸到臀部的高光

保持相机和灯光一致，观察从腰部延伸到臀部上方的亮带。v10 中，亮带下半段的细微起伏有所减少。

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/studio_v8.png" alt="v8 · 相同光照下腰部和臀部上方的高光" width="100%"></td>
    <td><img src="docs/cards/studio_v10.png" alt="v10 · 相同光照下腰部和臀部上方的高光" width="100%"></td>
  </tr>
</table>

<sub>Blender EEVEE · 后侧斜视角 143° · 相对于高模的局部亮度误差（RMS）从 2.82 降至 2.19。采样区域下半部的误差减小，上半部的误差增大。</sub>

## 网格密度如何调整

新版减少了胸部与上背部的面数，在肋骨下缘到骨盆之间增加了布线密度。从正面比较胸廓下方的弧线，以及下腹部的边线如何分向双腿。

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/facev8.png" alt="v8 · 躯干正面的线框与主要布线路径" width="100%"></td>
    <td><img src="docs/cards/facev10.png" alt="v10 · 躯干正面的线框与主要布线路径" width="100%"></td>
  </tr>
</table>

<sub>躯干总面数 2,686 → 2,942 · 8 个方向的平均轮廓误差 0.1345 → 0.0781 mm · 全身折合三角面数 12,660 → 13,056</sub>

<details>
<summary>查看原始对比的测量条件与数据</summary>

图片与数据来自此前制作的躯干拓扑研发图卡。v8 由美术师设计布线，AI 参与辅助。v10 由 AI 提出方案，美术师负责审核并指导调整。对比的对象是当时制作的两个版本，不能据此判断本工具两种输入方式的性能差异。

两个版本均采用静止 T 姿势。躯干面数的统计范围为面中心距身体中线不超过 90 mm、高度在 535 至 805 mm 之间的区域。v10 的躯干包含 2,926 个四边面和 16 个三角面。轮廓测量选取了手臂无遮挡的 421 个高度，每个高度测量 8 个方向。

局部高光对比采用相同的采样区域。整体亮度误差受法线设置影响。按保存时的设置，v8 使用传递法线，v10 使用网格默认法线，8 个视角的平均绝对误差分别为 1.04 和 1.47。两者都使用默认法线时，数值分别为 1.61 和 1.47。本案例未测量绑定后的变形或 GPU 开销。

[v8 局部热力图](docs/cards/ripple_v8.png) · [v10 局部热力图](docs/cards/ripple_v10.png) · [全部 32 项测量数据](docs/cards/measurements.zh-CN.csv)

</details>

## 使用方法

[体表解剖图谱](body-retopology/references/anatomy/index.html)展示了直接绘制在 [Blender 官方素体](https://www.blender.org/download/demo-files/)表面的 3D 曲线。在[可编辑的 Blender 文件](body-retopology/references/anatomy/Body-Surface-Atlas.blend)中选择场景，即可查看对应部位的相机和贝塞尔曲线。[阅读 PDF](body-retopology/references/anatomy/Body-Retopology-Atlas.pdf) · [资料来源与署名](body-retopology/references/anatomy/Sources.md)

[Body Retopology 技能](body-retopology/SKILL.md)负责布线设计和检查。[内置的 QuadLoom 分支](body-retopology/vendor/quadloom/GUIDE.md)辅助移动边线、逐排连接网格面。形状分析、样例拟合、布线设计和分区检查都可以单独运行。

[入门与运行步骤](body-retopology/references/run.md) · [输入方式](body-retopology/references/proposals.md) · [解剖、明暗与变形检查](body-retopology/references/edge-flow.md) · [QuadLoom MIT 许可证](body-retopology/vendor/quadloom/LICENSE)

## 后续计划

下一步计划沿服装裁剪线进行局部重拓扑，只重建受影响的区域，减少同一素体适配不同服装时的重复工作。
