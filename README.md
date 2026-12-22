# Body Retopology

**English** · [한국어](README.ko.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

Design edge flow for a character’s build in Blender. Compare the silhouette, watch highlights travel across the surface, and check how the mesh bends.

<table>
  <tr><th width="50%">v8 · Artist design with AI assistance</th><th width="50%">v10 · AI design with artist review and corrections</th></tr>
  <tr>
    <td><img src="docs/cards/planv8.png" alt="v8 · Edge flow across the shoulder blades, waist and pelvis in a rear three-quarter view" width="100%"></td>
    <td><img src="docs/cards/planv10.png" alt="v10 · Edge flow across the shoulder blades, waist and pelvis in a rear three-quarter view" width="100%"></td>
  </tr>
</table>

<sub>Torso Retopology R&amp;D · 6.3 Astra · Follow the highlighted edges from the lower tip of the shoulder blade to the flank and pelvis on the same base body.</sub>

## Why use it?

Artists know how to route loops around a joint or preserve the volume of a shoulder. The time-consuming part is finding where those loops should turn and how far apart they should sit on each new character.

Body Retopology analyzes curvature, cross-sections and silhouettes from multiple angles to propose 3D paths. You can keep working while the analysis runs. Review the paths against the character’s anatomy, shading and intended movements before connecting faces.

## Two ways to start

**Start from the sculpt**  
Supply a high-poly body. The tool traces changes in width, ridges, valleys and profiles visible from oblique angles. You can also draw the 3D guides yourself.

**Start from an artist’s sample**  
Supply a mesh or guide curves with the flow you want. The tool fits the paths to the new surface while keeping their junctions and connections. It flags large shifts and possible jumps to a neighboring surface for review.

## Highlights across the lower back

Follow the broad highlight from the waist to the top of the hips. With the camera and lighting held fixed, the lower part of the highlight shows less rippling in v10.

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/studio_v8.png" alt="v8 · The highlight across the waist and upper gluteal region under matched lighting" width="100%"></td>
    <td><img src="docs/cards/studio_v10.png" alt="v10 · The highlight across the waist and upper gluteal region under matched lighting" width="100%"></td>
  </tr>
</table>

<sub>Blender EEVEE · Rear three-quarter view, 143° · Local brightness error (RMS) against the sculpt fell from 2.82 to 2.19. Error decreased in the lower half of the sample and increased in the upper half.</sub>

## Where the faces went

The redesign uses fewer faces on the chest and upper back and more between the lower ribs and pelvis. Look at the arch under the rib cage and the split from the lower abdomen into the legs.

<table>
  <tr><th width="50%">v8</th><th width="50%">v10</th></tr>
  <tr>
    <td><img src="docs/cards/facev8.png" alt="v8 · Front view of the torso mesh and its highlighted edge paths" width="100%"></td>
    <td><img src="docs/cards/facev10.png" alt="v10 · Front view of the torso mesh and its highlighted edge paths" width="100%"></td>
  </tr>
</table>

<sub>Torso faces 2,686 → 2,942 · Mean silhouette error across eight directions 0.1345 → 0.0781 mm · Full-body triangle equivalents 12,660 → 13,056</sub>

<details>
<summary>How the original comparison was measured</summary>

These are the original renders and measurements from the torso R&D series. An artist designed the v8 edge flow with AI assistance. For v10, AI proposed the flow and an artist directed the corrections. The comparison documents those two builds. It does not measure the relative performance of the two input modes above.

Both bodies were measured in a static T-pose. Torso counts include faces whose centers lie within 90 mm of the midline at heights of 535–805 mm. The v10 torso contains 2,926 quads and 16 triangles. Silhouette measurements cover eight directions at 421 heights where the arms do not obscure the outline.

The local highlight test used the same region on both models. The wider brightness comparison depends on normals. Across eight views, mean absolute brightness error was 1.04 for v8 with transferred normals and 1.47 for v10 with mesh normals. With mesh normals on both, the values were 1.61 and 1.47. This case study did not measure deformation under a rig or GPU cost.

[v8 local heatmap](docs/cards/ripple_v8.png) · [v10 local heatmap](docs/cards/ripple_v10.png) · [All 32 measurements](docs/cards/measurements.csv)

</details>

## Using the tool

The [surface anatomy atlas](body-retopology/references/anatomy/index.html) shows curves drawn directly on a [Blender reference body](https://www.blender.org/download/demo-files/). Choose a scene in the [editable Blender atlas](body-retopology/references/anatomy/Body-Surface-Atlas.blend) to see its camera and Bézier curves. [Read the PDF](body-retopology/references/anatomy/Body-Retopology-Atlas.pdf) · [Sources and credits](body-retopology/references/anatomy/Sources.md)

The [Body Retopology skill](body-retopology/SKILL.md) handles design and review. The [embedded QuadLoom fork](body-retopology/vendor/quadloom/GUIDE.md) helps move a path or connect one strip of faces at a time. You can run shape analysis, sample fitting, design and regional review separately.

[Getting started](body-retopology/references/run.md) · [Input options](body-retopology/references/proposals.md) · [Anatomy, shading and deformation checks](body-retopology/references/edge-flow.md) · [QuadLoom MIT license](body-retopology/vendor/quadloom/LICENSE)

## Planned work

The next goal is local retopology along garment cut lines. Rebuilding just the affected regions would reduce the repetitive work of adapting one base body to different outfits.
