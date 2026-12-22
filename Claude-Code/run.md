# Running Body Retopology

The [command entry point](../scripts/retopo.py) uses Blender in a separate background process. The `assist` commands load the [embedded local fork](../vendor/quadloom/GUIDE.md). Use Python 3.10 or later with NumPy and Pillow, and a Blender executable. Leave the artist's live Blender window intact. Avoid `--attach` because it initializes the attached scene.

## Set up a working folder

In PowerShell, start in the folder containing the input. Use the active installation path. When running from an extracted archive, set `$root` to the extracted `body-retopology` folder instead. Replace example names, coordinates and budgets with measured values.

```powershell
$env:PYTHONIOENCODING='utf-8'
$skillsRoot = if ($env:CLAUDE_CONFIG_DIR) { Join-Path $env:CLAUDE_CONFIG_DIR 'skills' } else { Join-Path $env:USERPROFILE '.claude\skills' }
$root = Join-Path $skillsRoot 'body-retopology'
$rt = Join-Path $root 'scripts\retopo.py'
python $rt doctor
```

`doctor` verifies the embedded files and prints dependency versions and the Blender path. If necessary, set `$env:BLENDER_BIN` to the full path of the installed executable and run it again. Start each job with an unused folder. Check the exit code and output after each step. A file left by an interrupted process needs verification before reuse.

```powershell
$inputBody = (Resolve-Path -LiteralPath '.\body.blend').Path
$job = Join-Path (Get-Location) 'body-work-01'
New-Item -ItemType Directory -Path $job -ErrorAction Stop | Out-Null
$prep = Join-Path $job 'source'
$run = Join-Path $job 'quadloom'
$design = Join-Path $job 'design.json'
python $rt inspect $inputBody --report "$job\inventory.json"
```

Read the inventory before choosing an object. Use the exact object name, including spaces and case. Use a fresh output path for each revision.

## Prepare the reference

```powershell
python $rt prepare $inputBody --object 'Body' --output $prep --report "$job\high.json"
```

- The default evaluates the current frame with viewport modifiers. Check the pose, shape keys, subdivision levels and Mirror visibility on a copy. Use `--raw` only for a deliberate base mesh inspection.
- `--front 0 -1 0 --up 0 0 1` specifies world directions after import. Adjust both for the actual body. `--origin X Y Z` is in world Blender units (BU) and defaults to the bounding box center. On an asymmetric pose, verify the center from the sternum and pelvis.
- `high.ply` is the triangulated working surface. `frame.json` records the transform, units, extents, opening centers and lengths, and the input hash. Working space uses +Z up and −Y forward. The longest dimension is 1,000 units. Divide working distance by `scale` to recover BU. Use `BU × unit_scale × 1,000` for millimeters only when the metric scale is known.
- Inspect missing areas, internal shells, `multi_face_edges`, `loose_edges` and branched borders. Identify the openings used for assembly. The dense sculpt's border count alone does not specify the target rim.

To continue an existing low-poly mesh, align its position, units and pose to the same reference and convert it through the same `frame.json`.

```powershell
python $rt resume '.\earlier.blend' --object 'Earlier body' --prepared $prep --output "$job\start.obj"
```

## Measure local sections

```powershell
python $rt sections $prep --point 0 0 -65 --normal 0 0 1 --step 10 --count 12 --spacing 10 --report "$job\sections.json"
```

Set `point` and `normal` in working space. The plane advances by `step` along its unit normal for `count` sections. For each connected contour, inspect closure, length, the length-weighted center and coordinate extrema. A plane through a vertex can shift slightly. Use the actual plane reported. Locate tiny islands and open arcs in the scene.

Set each plane perpendicular to the local limb. Compare lengths and spacing before committing to an edge count. Check the transition from two thighs to one pelvis at several levels. For new routing decisions, run `python $rt research shoulder` with the relevant region and [inspect local and external examples](research.md). Use [shape or sample analysis](proposals.md) if useful, then complete the [design and preview](edge-flow.md#design-and-preview) before building faces.

## Edit with QuadLoom

Read the [common instructions](../vendor/quadloom/roles/common.md), [planner](../vendor/quadloom/roles/planner.md), [executor](../vendor/quadloom/roles/executor.md), [critic](../vendor/quadloom/roles/critic.md) and [CLI reference](../vendor/quadloom/references/cli.md) at the relevant stage. In their examples, substitute `python $rt assist` for `rt`. Local planning and review need no external model key.

```powershell
python $rt assist tools
python $rt assist start "$prep\high.ply" --run $run --design $design --faces 6200 --views front,right,back,three_quarter --focus 'Protect the joins and joints before connecting the abdomen to the pelvis'
python $rt assist plan-render --run $run --overlay none
```

For a revision, add `--resume "$job\start.obj"` to the first `start` invocation. Keep one session per run folder. The face count is illustrative. Use the actual budget. Inspect the rendered source and `plan/planner_prompt.md`. Write the requested proposal JSON outside the session folder. Specify the landmarks, directions, counts and first moves in `loops`, `poles`, `density` and `build_steps`. Use `symmetry` of `x` only when constructing a new +X half. Use `none` for an existing full mesh or an asymmetric build. Report `coverage_half` separately.

```powershell
python $rt assist plan-set --run $run "$job\proposal.json"
python $rt assist tool --run $run get_stats
python $rt assist tool --run $run render '{"views":["front","right","back"]}'
```

Run one tool at a time. Check both the return code and the response for `ERROR`. Image coordinates are normalized from the top left of the current render's red grid. Verify `pick_points` from another view when limbs overlap the trunk or each other.

| Operation | Checks |
|---|---|
| Section or fold | `add_contour` finds the section closest to `plane_co`. Bring the point close to the target patch. Use `add_ring` for a closed ellipse, `add_loop` for an arc and `add_strip` for one strip. |
| Extend | Refresh `ref` from `chains`. Check order with `chain_points`. Advance `extrude_chain` in short steps. Use `flip` if the extrusion points inward. |
| Join | Align anchors and winding before `bridge_chains` on equal-length sequences. Try `fill_chain` with `span` and `offset` only on an even closed opening intended for closure. Keep assembly rims open. |
| Refine | Save a `checkpoint`, then use `move_vertex` or a bounded `relax`. Recheck IDs after `rollback`. Avoid projecting a carefully smoothed arc back onto a bumpy patch. |
| Reflect | `symmetrize` replaces the other side. Verify the retained side and plane. Build both sides independently when required by asymmetry or protected data. Check duplicate center vertices. |

The fork adds `slide_path` for one connected path, `rail_strip` for a single row between paired paths, `open_panel` for a verified bounded set of faces and `diagonal` for a permitted split of one quad. Checkpoint first. For `open_panel`, list the boundary once, give a strictly interior seed vertex and supply the expected face count. Set `plane_x` only when the center must remain fixed. Omit `diagonal` on an all-quad job. Use only operations listed by `assist tools`.

## Review a round and recover safely

Use identical `center` and `radius` for `shape_check` before and after a change. Replace the example summary below with actual counts, open rims and remaining work.

```powershell
python $rt assist tool --run $run finish '{"summary":"Describe the edited region, open rims, edge counts and remaining defects."}'
```

Read `roundNN/critic_prompt.md`, images, logs and diagnostics. Use the fork's review procedure. A completed region is only one step in a whole-body build. Write the round verdict in the format specified by the critic prompt.

```powershell
python $rt assist verdict --run $run "$job\review-01.json"
```

Follow the returned instructions. Use `status` and `brief` to resume. Check whether the bridge is running before `revive`, which restores an autosave and loses in-memory checkpoints. Preserve the source, plan and session state. On completion, interruption or exhaustion of rounds, export the working mesh and stop the bridge.

```powershell
python $rt assist export --run $run
```

## Save a new mesh and inspect it

```powershell
python $rt deliver "$run\retopo.obj" --prepared $prep --output "$job\body.blend" --report "$job\saved.json"
python $rt audit "$job\body.blend" --prepared $prep --samples 20000 --report "$job\audit.json"
```

`deliver` creates a new body from a working OBJ in the original world frame. An OBJ cannot preserve a Blender rig, shape keys or all original attributes. Follow [asset preservation](finishing.md) for existing characters. Add `--quads-only` only if required. Pair outputs with the exact preparation that produced the working coordinates.

For an editable half and Mirror, start with a complete symmetric OBJ and add `--mirror positive --plane 0` if the retained side is positive X. The plane uses working X. Verify matched vertices and faces. Resolve crossing faces or reflection error beyond 0.0001 work units on a copy.

`audit` can inspect existing low-poly assets with `--object` when needed. Omitting `--prepared` limits the inspection to structure. Read `source.counts` for the editable source and `evaluated_world_bu` for the viewport result. `distance` gives bidirectional area-sampled distances in BU and the worst samples in working space. Use `prepare` for the high-poly reference.

## Verify fixed joins

```powershell
python $rt audit '.\earlier.blend' --report "$job\baseline.json"
python $rt audit '.\revised.blend' --baseline "$job\baseline.json" --report "$job\revision.json"
```

Compare evaluated meshes in the same pose and world frame. In `rim_comparison`, check the number of rims and the edge count of each. The tool pairs nearby centers. For equal closed rims it tests cyclic shifts and reversed order, then reports the smallest worst-point distance as `max_delta_bu`. Check `ordered_bu` and groups when rims approach each other. Preserve locked coordinates exactly. Report ambiguous pairs and changed counts.

## Inspect face regions

Use the [v10 copy](body-v10.blend) to inspect the result of a design. The [anatomy atlas](anatomy/index.html) supplies the anatomical reference.

| Attribute | Blender domain and type | Meaning |
|---|---|---|
| `Body Region` | FACE / INT | Positive region ID for each face. Left and right components may share an ID. |
| `Region Boundary` | EDGE / BOOLEAN | Edges shared by two different face regions. |
| `Boundary Faces` | FACE / BOOLEAN | All faces containing at least one boundary vertex. |
| `Edge Flow Design` | EDGE / BOOLEAN | Combined selection of implemented flow edges. |
| `Region Colors`, `Adjacent Face Colors` | CORNER / BYTE_COLOR | Inspection colors in the example. |

```powershell
$example = Join-Path $root 'references\body-v10.blend'
python $rt parts $example --report "$job\parts.json"
```

Select `--object` if necessary. The [inspector](../scripts/parts.py) evaluates modifiers including Mirror and checks the first three attributes. Legacy Korean names remain readable. Review `components` for disconnected islands and `rim_ends` for intentional joins. Unassigned faces, malformed edges, mismatched boundary flags and interior ends require attention. Verify anatomical placement visually.

Reopen the saved file and run [regional comparison](edge-flow.md#matched-comparison) and [final checks](finishing.md). Omit `--work` when the saved body is back in world coordinates.
