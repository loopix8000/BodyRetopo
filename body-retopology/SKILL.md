---
name: body-retopology
description: Design edge flow for character bodies in Blender. Use for body retopology, joint loops, shading ripples, silhouette cleanup, regional heatmaps, pose checks, sculpt revisions and polygon reduction. Work from a high-poly body or an optional artist sample. Includes a local QuadLoom editing assistant.
---

# Body Retopology

Preserve the character's shape, the movement of highlights and the intended behavior of joints. Call this process **edge flow design**. Refer to paths on the proposed surface as **3D guides** and to connections on the built mesh as **mesh edges**. The [embedded QuadLoom fork](vendor/quadloom/GUIDE.md) edits a working copy and diagnoses individual rounds. This skill directs design, review and delivery. The embedded tools run locally without a separate QuadLoom installation or model API.

## Start with the right evidence

Open the [visual guide](references/visual-library.md) and run `python scripts/retopo.py refs scapula --stage design` with the relevant region and stage. **Open the actual plate in an image viewer.** Match its view on the target body and identify the same landmarks. Record differences in proportions and soft tissue, the highlight to preserve and the expected compression and stretch. If an image is unavailable, say which observation remains unverified.

![Independent surface curves on the shoulder of the realistic Blender reference body](references/anatomy/05.png)

Use the Blender reference for anatomy and the [v10 case study](references/atlas.md) for a broad view of an implemented design. Keep illustrations on separate surface curves. Preserve the anatomy model's original faces.

## Choose a starting point

- **New sculpt.** Establish which body parts are included. Use [shape analysis](references/proposals.md) or measure sections and draw guides directly. Start without a sample by default.
- **Artist sample.** When supplied, use `suggest --sample` to fit its connected paths to the new surface. Compare the fit with independent shape candidates. Use `adopt` to select specific paths. Use bundled examples as input only when asked.
- **Existing mesh.** Reproduce the reported issue from the indicated angle and light. Identify the selected elements, protected data and nearest relevant arcs. Follow [revision and finishing](references/finishing.md).
- **Revised sculpt or tighter budget.** Transfer verified changes from the old sculpt onto the retained mesh. For reduction, record the triangle budget and locked areas first.

Respect the requested stopping point for a design, analysis or review. If the task concerns cleaning or cutting the sculpt itself, check for the separate `body-highpoly-cleanup` skill.

## Work sequence

1. **Identify the source.** Check the active file, unsaved work, object, selection, mode, visibility, units, transforms, data users, shape keys, groups, UVs, normals and modifiers. If the user specifies an open session, capture its current state safely. Keep the source and unsaved changes intact. Use a fresh output path for work on saved files.
2. **Measure the body.** Use `inspect` and `prepare` in the [run guide](references/run.md). Establish the neutral pose, forward direction, up axis, center plane, rig and required joins. Record edge counts and positions at each seam. Cut sections perpendicular to each local limb axis. Measure the upper arm, forearm, thigh and lower leg independently.
3. **Design by region.** Follow the [edge flow and review guide](references/edge-flow.md). Account for landmarks, soft tissue, plane changes, traveling highlights, weights and deformation. Use curvature, angles and section extrema to locate candidates. When cues disagree, compare the alternatives from the same view. Record the choice and its cost. Revise a path that damages shape or motion even if a metric improves.
4. **Join the guides before filling faces.** Inspect the front, both sides, back and obliques for continuity, abrupt turns, overlap and unintended ends. Distinguish closed loops, shared junctions and deliberate openings. Place poles away from compressed folds and strong highlights. For segmented bodies, assign every face to one region and join adjacent regions along shared edges.
5. **Edit locally.** Use `retopo.py assist` and its role guides for one region per round and one element per operation. Inspect the result after each operation. Avoid automatic remeshing and bulk grid generation. Reserve `run_python` for inspection or a small local correction. Always finish the session with `assist export`, including interrupted work. Even out one arc at a time along its tangent. When a smoother outline takes priority, keep any deviation from the sculpt local and measured.
6. **Finish in Blender.** Use the preservation checks in [revision and finishing](references/finishing.md). Check editable Mirror, a full applied mesh and X symmetry editing separately. Unless requested otherwise, leave the working view in Solid mode with the grid visible and forced object wire display off. Keep diagnostic wireframes and lighting on the review copy.
7. **Review the reopened file.** Compare `audit`, `compare` and actual renders. Read the whole body and every critical region separately. Include the worst angle. Check outlines, depth, normals and local shading. Use `pose` with the actual rig and motion when available. Separate weighting issues from corrective shape keys. Record **rigging unverified** for a static-only result. Supply image evidence to `review` and revise unresolved defects, including those missed by a global score.
8. **Report the visible change first.** Show matched views and state what changed in shape, shading and movement. Distinguish the edited region from the whole body, source from evaluated geometry, and quads from triangles and triangle equivalents. State the budget, joins, preserved data and untested conditions. Link the saved file, review and assistant logs separately.

## Adapt the design to the input

| Observation | Design response |
|---|---|
| Bent arms, tilted pelvis, A-pose or T-pose | Use local axes through joint centers. Check both sides of folds for projection onto the wrong surface. |
| Asymmetry or a designated reference side | Lock the specified coordinates. Design intentional differences separately. Build by reflection only in a compatible neutral pose. |
| Prominent muscle, shallow or full chest, broad soft tissue | Vary spacing through volume transitions. Choose radial flow or a high-valence pole only when the intended shape and movement support it. |
| Separate parts or attached head, hands or feet | Work from the actual openings. Continue flow into adjoining geometry. Derive rim counts from the input and required joins. |
| Fixed seams, skinning, shape keys or strict budget | Allocate faces to fixed constraints first. When conditions conflict, give the minimum feasible cost and ask only for the tradeoff that needs a decision. |

## Files

[18 reference plates](references/anatomy/index.html) · [Editable Blender atlas](references/anatomy/Body-Surface-Atlas.blend) · [PDF](references/anatomy/Body-Retopology-Atlas.pdf) · [Sources](references/anatomy/Sources.md)  
[Input options](references/proposals.md) · [Command reference](references/run.md) · [v10 inspection copy](references/body-v10.blend) · [Command entry point](scripts/retopo.py)

Resolve files relative to this folder. Re-measure coordinates, paths and vertex IDs on every new input.
