# Edge flow design and regional review

Start with the angle, lighting and shading that revealed the issue. Preserve the silhouette, the way light travels across the volume and the intended behavior of each joint. Use the [visual atlas](visual-library.md) to identify landmarks and [candidate paths](proposals.md) to explore possible routes.

## Before editing

1. **Separate observation from interpretation.** “The highlight splits in the rear three-quarter view” is an observation. “This might be the inferior angle of the scapula” is an interpretation. Check another view for the bony landmark, soft tissue and where the fold fades. Keep details as subtle as they appear on the character.
2. **Isolate shading causes.** Compare the original material, evaluated corner normals, matte and glossy lighting, wireframe and tessellation at the same camera. If the artifact disappears under recomputed normals, inspect sharp edges, split normals and custom normals first. Check normal maps and material response before moving vertices.
3. **Predict motion.** Mark pivots, skeletal axes, weight transitions, the outside arc of a bend and the compressed inside. Label predictions from a neutral pose as untested. Check the skinning method, corrective keys and clothing clearance.
4. **Compare alternatives when cues disagree.** Hold the rims and budget constant. One route might follow the edge of a volume while another moves a pole into a quieter patch. Use the same cameras, lighting and poses. A small increase in surface distance can be worth a clean highlight or a less severe fold. Record both the gain and the cost.
5. **Join paths in 3D.** Distribute a change of direction across several edges. Preserve an intentional crease or bone angle. After filling faces, compare actual edges with the proposed guides and repeat the light and motion checks. Keep intentional diagonals and fixed joins intact.

| Area | Shape and light | Movement and connection |
|---|---|---|
| Clavicle, shoulder and axilla | Follow the clavicle into the deltoid. Check both axillary folds and the short highlight below the shoulder. | Lower, raise and reach forward. Keep the two sides of the armpit separate when projecting. |
| Scapula and ribs | Follow the medial border around the inferior angle. Trace the rib cage on a separate route across the flank and back. | Check scapular glide during elevation and compression during a side bend. Let the two paths move independently. |
| Chest, flank and abdomen | Check where the lower chest fades into the ribs, where the waist narrows and how the abdominal highlight reaches the pelvis. | Bend, twist and inspect the inside arc for crowding. Preserve the breadth of the opposite side. |
| Pelvis, groin and gluteal region | Follow the iliac rim, the lower abdomen and the two posterior volumes. Inspect oblique highlights for repeated kinks. | Sit, flex and abduct the hip. Protect the central cleft, gluteal fold and transition into the legs. |
| Arm and elbow | Distinguish biceps, triceps and forearm rotation. Watch for rigid rings crossing a turning volume. | Flex and rotate. Check the outer elbow for stretch and the inner fold for pinching. |
| Thigh, knee and calf | Track the patella, hollow behind the knee and unequal calf masses in profile and at oblique angles. | Compare a straight leg with deep flexion. Keep density on the patellar arc and leave space behind the knee. |

## Design and preview

Use the paths in the [run guide](run.md). Draft one record per area that needs its own decision.

```powershell
$env:PYTHONIOENCODING='utf-8'
$design = Join-Path $job 'design.json'
python $rt design --prepared $prep --init $design --regions 'Scapula' 'Ribs and flank' 'Pelvis and gluteal region'
python $rt research --design $design
```

[Inspect sources and decide what transfers](research.md) before selecting the paths. Fill in `scope` and `constraints`, including budget, joins and locked data. Set `pose_required` to true when motion review is a delivery condition. Keep `ply_sha256` from the prepared reference. Use unique region names. The tool adds `Whole body` automatically. Each `bounds` is `[[xmin,ymin,zmin],[xmax,ymax,zmax]]` in working coordinates. Add an optional top-level `crop` in the same format for detail views. Boxes can overlap. Use explicit face assignments when counting a part's polygons.

| Region field | What to record |
|---|---|
| `anatomy` | Visible landmarks and volumes, with uncertain interpretations identified. |
| `references` and `reference_gaps` | Record the [source, decision and test](research.md#record-the-decision) for each inspected example. Describe unavailable evidence separately. |
| `path` | Start, route, endpoint, junctions and pole placement in 3D. |
| `shading` | The light, view and particular highlight, outline or hollow to preserve. |
| `rigging` and `test_pose` | Expected compression, stretch, twist, weighting risks and poses to inspect. |
| `choice` | Why the route was chosen and what the alternative would cost. Explain any disagreement with the metrics. |
| `guides` | An array of paths with a `name`, ordered XYZ `points` and a `closed` flag. Supply distinct coordinates. A closed path needs at least three points, with no repeated first point. |

```powershell
python $rt design --prepared $prep --check $design
python $rt preview --prepared $prep --design $design --output "$job\preview"
```

Open the preview images. Colors locate regions and paths. Empty guide arrays show only the regions. Check any external Blender curves too. Inspect `guides.ends` for points that fail to meet in 3D. Confirm which open ends belong to assembly rims or unfinished work. Use `largest_turn_deg` to find abrupt bends. Verify actual connectivity again on the mesh.

Pass the validated design into [the editing session](run.md#edit-with-quadloom). Its intent accompanies planning, construction and review. Preserve original attributes when incorporating changes from the working OBJ.

## Matched comparison

```powershell
$compare = Join-Path $job 'compare'
python $rt compare --prepared $prep --design $design --candidate "$job\body.blend" --object 'Body Retopology' --baseline '.\earlier.blend' --baseline-object 'Earlier body' --output $compare
```

- Omit both baseline arguments if there is no earlier build. To inspect an editing round, replace the candidate and object arguments with `--run $run --round 1`. Match pose, scale, axes and position. Set `--work` or `--baseline-work` only for files already in working coordinates.
- The eight default directions start at 0° in front and include 180° behind. Add the observed angle with a list such as `--angles 0,45,90,135,143,180,225,270,315`. `--size` sets the long side of each panel in pixels.
- Use `--flow-edge` for a specific Boolean edge attribute. The tool checks `Edge Flow Design`, `Region Boundary` and legacy attributes. Without a usable selection the display falls back to a wireframe. In `flow_*.png` gold marks actual selected edges and pink marks guides.
- `lights_*.png` shows five light positions. `maps_*.png` shows missing and added silhouette, depth, normals, brightness and local brightness differences. Detail views are excluded from aggregate measurements.
- The high-poly PLY uses vertex normals. Evaluated Blender candidates use interpolated corner normals. Use `--smooth` as a controlled comparison with recomputed vertex normals. Check the actual material, normal map and shadows in a separate delivery render.

### Read the images and numbers together

Open `index.html` and switch between view angles and panels. Click an image for its original resolution. Inspect the actual PNG or viewer for every decision.

| Measurement | Interpretation |
|---|---|
| Silhouette mismatch | Area of the symmetric difference of the masks divided by their union. Resolution affects it. Separate real contour changes from occlusion boundaries. |
| Depth and normals | Depth is the difference along the camera axis. The default display range is ±2 work units, adjustable with `--depth-range`. Normal angles retain orientation. A change of visible surface can create a bright narrow band. Use `audit --prepared` for bidirectional surface distance. |
| Lighting RMS | Root mean square of normalized brightness differences across the five lights. Follow the actual highlight through the changing angle. |
| Local contrast RMS | Compare each pixel with its four immediate neighbors, then measure the RMS difference between meshes. Exclude a one-pixel silhouette border. Intended creases, split normals and unwanted ripples can all respond. |
| Visibility and cost | Inspect `per_view`, `measurements.csv` and `report.json`. No shared pixels means no observation. Aggregate by visible sample count. Keep overlapping regions separate. Distinguish `source_counts` from evaluated `counts`. |

Use the color range to locate problems. A global weighted score can hide the exact defect the artist reported. Keep uncalibrated thresholds out of acceptance decisions.

## Motion and decision

Use an existing rig on a copy of the candidate. Supply the rest frame first, then the movements identified in the design.

```powershell
$motion = Join-Path $job 'pose'
python $rt pose --prepared $prep --design $design --candidate "$job\body.blend" --object 'Body Retopology' --frames 1 10 20 --output $motion
```

Inspect the inside and outside arcs, volume, inversion and intersections. Blue shows shorter edges and red shows longer ones. The fifth and 95th percentiles help locate extremes. A region needs both bone movement and local edge-length change for recorded motion. A repeated frame or rigid move alone leaves that test unverified. Without a rig, skip `pose` and record expected risks.

Fill the `review.json` created by `compare`. Where `reference_check` appears, state what the target views showed for each planned test, what you kept or reversed and which checks remain unverified. For the whole body and each region, write `anatomy`, `silhouette`, `shading`, `flow` and `reason`. Put inspected PNG filenames in `evidence`. Set `decision` to `keep`, `revise` or `pending`. For tested movement fill `motion`, `motion_decision` and `motion_evidence` with at least one matching image for each observed frame. Complete `budget`, `preserved` and `untested_motion` at the top level.

```powershell
python $rt review --report "$compare\report.json" --notes "$compare\review.json" --pose-report "$motion\report.json" --output "$job\decision.json"
```

Omit `--pose-report` on a static job. Exit code 2 indicates pending evidence or a required revision. Required pose review remains pending if a region is unverified. The validator checks evidence references, matching reports, structural problems and decisions. The reviewer judges what the images show. Reopen the final file and confirm the artist's constraints separately.
