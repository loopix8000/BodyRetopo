# Revision and finishing

## Reproduce the symptom

Alternate the sculpt, shaded low-poly mesh and wire view under the same camera and lighting. If the artist marked vertices, recheck the active file and selection, then locate the corresponding 3D points, opposite side and neighboring arcs. Keep the edit local to the indicated feature and its transition.

| Observation | First action | Recheck |
|---|---|---|
| A short reverse bend in the outline | Trace section extrema by height. If the silhouette alternates between columns, adjust the adjacent front and back arcs together. | Front, rear and nearby oblique views. Compare peak width, projection and their heights. |
| Even light but wandering rows | Measure spacing between neighbors along the same path. Slide along the surface. | Row direction, quad angles and adjacent spacing in wire view. |
| A diagonal or blotch with an accurate outline | On a copy, isolate mesh normals, stored normals, triangulation, duplicate faces and sharp edges. | A narrow moving highlight crossing the face boundary. |
| A pinch at the center of a joint | Move poles away from the fold. Allow for outside stretch and inside compression separately. | Neutral and flexed views with the actual rig when available. |

## Even out spacing and preserve volume

1. Mark the midline, joins, protected groups, creases and prominent points. Save positions of locked and out-of-scope vertices. Work one arc at a time even during a full-body cleanup.
2. At a regular valence-four vertex, pair opposite neighbors whose edges share no face corner. Inspect successive length ratios and turning angles. Distinguish deliberate crease density from crowding. Choose the route explicitly at branches and poles.
3. For vertex `p` with same-path neighbors `a` and `b`, compute `d = (a + b) / 2 − p`. For unit normal `n`, take a small step along `d − n * dot(d,n)`, where multiplication by the scalar scales the normal. Use a weighted midpoint for deliberately varying spacing. Fade the displacement toward both ends.
4. For close projection, stay on the original side. Check distance and normal direction. In the axilla, groin, central cleft and under the chest, restrict the search to nearby triangles or the correct region. Reduce the step or pin the point if it jumps to another surface.
5. When the requested target is a smoother outline, preserve endpoint tangents and width and soften the interior arc. Full projection can restore the unwanted ripples. Compare changes in slope, maximum displacement and groove depth. Retain intentional inflections at bones and folds.
6. If a fold, flipped normal, concave quad, overstretched edge, hole or intersection appears, restore that arc and retry with a smaller change. Compare the [gluteal](anatomy/12.png) and [chest](anatomy/07.png) plates with the actual character.

## Transfer a sculpt revision

Distinguish the old sculpt A, revised sculpt B and low-poly asset L. Register them in the same pose, world frame and scale. Preserve the chosen base version and lock any designated reference side.

- Confirm vertex correspondence, transforms and polygon corner order between A and B. With verified correspondence, find the nearest triangle on A for each point on L. Interpolate the three B−A displacements with the barycentric weights at that point. Apply the interpolated delta to L, fade at the boundary and restore coordinates outside the change.
- If the source was remeshed or reordered, use landmarks, sections and surface direction to establish a new correspondence. Index coincidence is insufficient. Separate the inner and outer surfaces of folds.
- For position-only work, keep the original mesh data on a copy. Preserve unchanged coordinates at file precision. Check axes, scale, face order and side correspondence after any OBJ round trip.
- Compare group names, membership, weights, UVs, corner data, seams, sharp flags, material slots and face assignments. Verify key order, relative keys, drivers, the rig and modifier stack. Moving Basis alone changes relative deltas. When preserving them, propagate the same displacement to the affected keys and inspect the result with keys enabled.
- Before changing connectivity, record protected boundaries and an attribute transfer plan. Interpolate weights from corresponding original triangles. Transfer UVs by corner without crossing seams. If shape keys or groups cannot be transferred reliably, investigate a topology-preserving alternative first.
- Keep one assembly rim per join group. Follow the artist's existing names. For new assets, use descriptive groups such as `Join · Neck`, `Join · Wrist.L` and `Path · Popliteal fold`.

## Choose the intended symmetry

- **Editable Mirror** uses a half mesh and a live modifier. Check the local center plane, reference object, axes, Merge, Clipping and merge distance. Preserve the closest intentional pair. The center border should disappear in the evaluated mesh.
- **Applied Mirror** means both halves exist as mesh data. If asked to apply the modifier, protect keys, UVs, groups and modifier ordering on a copy. Inspect the actual base mesh after application.
- **X symmetry editing** changes the editing behavior. It does not create the other half. Clarify only if the intended structural result cannot be inferred and would affect the asset.

## Reduce and redistribute density

1. Capture matched views and lock coordinates, connections, assembly rims and protected groups. Exclude any complete row that crosses a locked patch.
2. On a straight limb with a curved cross-section, retain the circumferential resolution and try removing one intermediate ring along the long axis. Reserve faces around joints, the waist, peak pelvic width and projection.
3. After each removal, record saved triangles and inspect both profiles, the longest-to-shortest edge ratio, extreme angles and inversions. If a long face or pinched highlight appears, restore the row and look for savings elsewhere. A single short edge can dominate a ratio. Inspect that patch directly.
4. Where triangles are permitted, distribute terminations away from active folds and visible silhouettes. For an all-quad requirement, reroute flow through suitable three- and five-valence poles. Preserve intentional triangles unless the scope requires rebuilding them. Report any remaining budget gap.

## Shading and silhouette

- Test both triangulations of a suspect quad. If rotating the start corner, rotate UVs, corner normals and colors with their vertices. Reopen the asset and inspect `loop_triangles`. Repeat the check in the target engine if export changes the triangulation.
- Preserve intentional sharp and split normals. Moving a vertex can alter the reference normals of adjacent faces. Keep unrelated corners intact and reconstruct the original correction against the new tangent plane in the affected patch.
- Capture orthographic front, side, rear and both oblique views at the same scale. Inspect the low-poly wire, sculpt shading and low-poly shading separately. Use matched crops. On a review copy, try a neutral matte material, broad key, weak fill and a rim light only when needed. Use the saved Blender asset to check actual custom normals and materials.
- Preserve requested display settings. Typical working defaults are `show_wire=False`, `show_all_edges=False` and `display_type='TEXTURED'` with Solid shading, overlays, floor, orthographic grid, X and Y axes and selection outlines. Disable forced wireframe overlays. Edit Mode edges are expected.

## Reopen and verify

| Check | Evidence |
|---|---|
| Structure | Base and evaluated counts, triangle equivalents, connected components, boundary loops, loose and multi-face edges, duplicate geometry, degeneracy, orientation, new n-gons and intersections. |
| Assembly | Rim counts, ordered coordinates, matching groups, locked vertices, dimensions, axes and active modifier settings. |
| Shading | Matched views, the originally reported angle, the worst angle and repeated highlights across the edited patch. |
| Animation | Actual requested poses, rig settings and corrective keys on a copy. Restore the pose and identify untested motion. |
| Handoff | Scope, constraints, changed and protected regions, before and after images, unresolved issues, asset paths and input hashes. Link assistant rounds, OBJ and diagnostics separately. |

Use the [regional review](edge-flow.md) for the whole body and each critical area. QuadLoom's angles, poles, coverage and distance checks help find defects in a round. Final acceptance needs evidence of appearance and any required movement. Correct structural errors and state the cost of any deliberate departure from the original surface.
