# Two ways to propose edge flow

The default analysis starts with the sculpt. When an artist supplies a preferred layout, fit that sample and compare its paths with independent observations. Either route produces guides for review before face construction. For a fully manual design, proceed directly to [design and preview](edge-flow.md#design-and-preview).

## Start from the surface

Set the working paths as described in the [run guide](run.md). For a saved body facing −Y with +Z up, run the analysis directly.

```powershell
$env:PYTHONIOENCODING='utf-8'
python $rt suggest --input '.\body.blend' --object 'Body' --output "$job\from-shape"
```

Use the resulting `source` folder inside the output for the next stage. If the axes differ, set them during `prepare` and use the prepared surface instead.

```powershell
python $rt suggest --prepared $prep --output "$job\from-shape-02" --faces 6500
```

- The longest working dimension is 1,000. Use `--spacing 10` to set a search interval or `--faces` to estimate spacing from the total surface area. The final face count depends on the design.
- Three section sweeps locate normal changes and continuous ridges and valleys. The analysis also checks changes in circumference and the silhouette from eight directions by default. It groups candidates by kind, reduces duplicates and projects them back onto the surface. `--limit` caps new candidates. Results depend on pose, overlap and spacing.
- Set `--axis X Y Z` along the local length of a part, for instance from shoulder toward elbow. `--bounds xmin ymin zmin xmax ymax zmax` restricts the search and view in working coordinates. Keep arcs clipped by this box open until their continuation is known.
- The analysis uses local Python and an independent background Blender process. The artist can continue working in a separate file. Keep the input snapshot stable until the run ends.

## Fit a supplied sample

```powershell
$example = (Resolve-Path -LiteralPath '.\artist-sample.blend').Path
python $rt suggest --prepared $prep --sample $example --sample-edge 'Region Boundary' --output "$job\from-sample"
```

The example selects a Boolean edge attribute. Supply the actual attribute and `--sample-object` when needed. Verify the pose, forward direction, up axis and coverage before fitting. The tool reads the sample separately and does not load a bundled example by default.

| Input or option | Interpretation |
|---|---|
| Blender mesh, 3D curve, OBJ or guide JSON | JSON accepts `guides` or `regions[].guides` in working coordinates. Use `--sample-work` for a mesh already in that frame. |
| `--sample-mode auto` | Prefer a recognized Boolean edge attribute. Fall back to all edges if there is no applicable annotation. Inspect the resulting count. |
| `marked`, `selected`, `all` | Read marked edges, the saved selection or every edge respectively. Use `--sample-edge` for a particular Boolean attribute. |
| `--sample-only` | Fit the supplied layout and skip independent shape proposals. |
| `--fit registered` | Preserve the registered position. Align a partial sample to the body before selecting this option. |
| `--fit bounds` | Match centers and per-axis extents when the two inputs cover the same anatomy. |
| `--fit auto` | Prefer the registered position for full surfaces of similar extent. Inspect the reported alignment before adoption. |

The mesh reader accepts up to 60,000 selected edges. On a dense sample, mark only the intended paths. Shared vertices are fitted once. Compare branches, closed paths and connections before and after fitting. The solver checks distance and normal direction and shares some displacement between neighbors. Gold shows the artist's layout. Red marks places to inspect for a long move, a turn, compression or stretch. Unmarked areas still need visual review. Check thin gaps such as the axilla and the inner thigh from both sides.

For a large pose or proportion difference, align the poses first. Optional `--landmarks pairs.json` accepts an array such as `[{"source":[12,18,45],"target":[15,20,42]}]`. Each pair identifies the same landmark on the two surfaces. Express both in the current `world_to_work` frame. The residual displacement after alignment uses inverse-square distance weighting. Recheck the deformation between landmarks.

For a screenshot, record only visible routes and junctions. Recover depth by inspecting the target body from several angles. Draw and verify 3D paths before supplying guide JSON. Leave the hidden side undecided until observed.

## Select paths

Each output contains `index.html`, view PNGs, `report.json` and a line-only `guides.obj` in the original scale. The report prefixes are `A` for artist paths, `R` for rings, `S` for silhouette paths, `C` for ridges and `V` for valleys. IDs belong to that run. An apparent crossing in one view can occur at different depths.

```powershell
python $rt design --prepared $prep --init "$job\draft.json" --regions 'Back' 'Flank'
python $rt adopt --design "$job\draft.json" --report "$job\from-sample\report.json" --region 'Back' --ids A001 A002 --output "$job\picked.json"
```

Replace the example IDs with paths you inspected. In `picked.json`, reconcile endpoints in 3D and fill in bounds, rationale and pose risks for each region. Check the [visual examples](visual-library.md). Run `design --check` and `preview` on the completed design before passing it to `assist start --design`.
