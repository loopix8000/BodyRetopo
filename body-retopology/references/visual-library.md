# Reading the surface atlas

[Browse 18 plates](anatomy/index.html) · [PDF](anatomy/Body-Retopology-Atlas.pdf) · [Blender scenes with editable curves](anatomy/Body-Surface-Atlas.blend) · [Sources](anatomy/Sources.md)

Open the plate for the working area and its closest neighbor as images. Match the angle on the current sculpt. A Markdown link or image description alone cannot establish which forms are visible. If a view is missing, record the gap.

```powershell
$env:PYTHONIOENCODING='utf-8'
python $rt refs --list
python $rt refs 'shoulder blade' 'rib cage' --stage design
python $rt refs 'gluteal' --stage shading
python $rt refs 'back of the knee' --stage pose --json
```

Set `$rt` as shown in the [run guide](run.md). Search by a region, a plate number or a stage. Region aliases include Korean, Japanese and Simplified Chinese. `--json` returns image paths, Blender scene names and observation prompts. Use the number printed on the plate to locate its scene. The PNG filenames are offset by one.

## Read each pair

![The anatomical scapula and independent curves on a realistic Blender body](anatomy/08.png)

1. In **A**, find the inferior angle of the scapula and its position relative to the spine. Some overlapping tissue has been hidden in the adult male BodyParts3D specimen.
2. In **B**, compare the turn around the scapula with the long plane beside the spine. The adult female Blender model differs in pose, proportion and soft tissue. The colored marks identify places to inspect.
3. Locate those features on the target. If the bony edge is barely visible, keep that transition soft. Check the highlight as the arm rises. Allow the path around the rib cage and the scapular path to follow different movements.
4. In Blender, choose the numbered scene and alternate between its camera and free rotation. Each scene shares the same body. Hide the collection ending in `Surface curves` to see the untouched surface. Make edits on a copy.

Run `python $rt research elbow` to pair a plate with its [connectivity study](research.md#paired-studies). The plate number matches its scene and connectivity file. Anatomy image filenames have an offset of one for the book cover. Use the returned paths.

## Plate index

| Area | Plates |
|---|---|
| Orientation | [01 Body proportions](anatomy/02.png) · [02 Neck](anatomy/03.png) · [03 Clavicle](anatomy/04.png) |
| Shoulder and chest | [04 Shoulder](anatomy/05.png) · [05 Axilla](anatomy/06.png) · [06 Chest and rib cage](anatomy/07.png) |
| Back and trunk | [07 Back and scapula](anatomy/08.png) · [08 Abdomen](anatomy/09.png) · [09 Waist and flank](anatomy/10.png) |
| Pelvis | [10 Pelvis](anatomy/11.png) · [11 Gluteal region](anatomy/12.png) |
| Arm | [12 Upper arm](anatomy/13.png) · [13 Elbow](anatomy/14.png) · [14 Forearm and wrist](anatomy/15.png) |
| Leg | [15 Thigh](anatomy/16.png) · [16 Knee](anatomy/17.png) · [17 Back of the knee](anatomy/18.png) · [18 Calf](anatomy/19.png) |

## From observations to mesh edges

![Reference under two lights, section loops, oblique profiles, ridges and valleys](examples/analysis.png)

Compare the section loops with the oblique silhouette, ridges and valleys. A horizontal section crossing a fold can be tilted or moved. [Shape and sample candidates](proposals.md) may stop short, overlap or cross only in projection. Join selected paths at common 3D points. Check continuity again on the actual mesh.

Open the [v10 overview](atlas.md) for the front, back and matched reflections. The front and rear overview images show the torso through the upper thighs. Use the separate regional studies for knees and lower legs. Rebuild local decisions from the current character.

## A control for pose review

![Test cylinder in the same pose at frames 1 and 5](examples/still.png)

![Test cylinder bent by its rig at frame 10 with an edge strain map](examples/pose.png)

The first pair repeats the rest pose. The second shows a real hinge bend. Blue means shorter edges and red means longer edges. Verify that the inside and outside arcs respond as expected. This cylinder demonstrates the measurement. Test the actual character with its own skinning before judging deformation.
