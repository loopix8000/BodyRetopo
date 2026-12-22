# Case study · v10

Read the body as a whole before following individual loops. This stylized project shows how a design was implemented. Start anatomy work with the [Blender reference atlas](visual-library.md), then verify the landmarks on the target character.

[Open the Blender inspection copy](body-v10.blend) · [Review criteria](edge-flow.md)

<table>
  <tr><th width="50%">Front</th><th width="50%">Back</th></tr>
  <tr><td><img src="examples/overview-front.png" width="100%" alt="v10 front silhouette and mesh paths"></td><td><img src="examples/overview-back.png" width="100%" alt="v10 rear silhouette and mesh paths"></td></tr>
</table>

Trace the outer profile first. Follow the long paths around the trunk, alternating between the front and back to see where density changes and paths converge. The highlighted paths come from actual mesh edges.

<table>
  <tr><th width="50%">Flow from a rear three-quarter view</th><th width="50%">Highlights from the same angle</th></tr>
  <tr><td><img src="examples/case-v10.png" width="100%" alt="Broad forms and implemented edge paths"></td><td><img src="examples/gloss-v10.png" width="100%" alt="Reflections across the same body"></td></tr>
</table>

<sub>v10 torso redesign · Full body as modeled, excluding the head, hands and feet · 6,520 quads and 16 triangles · 13,056 triangle equivalents · Static pose</sub>

In the inspection copy, use edge selection in Edit Mode and inspect the `Edge Flow Design` Boolean attribute. `Region Boundary` marks the edges between face regions. A region count describes connected areas in this mesh. Anatomical structures can span several areas. Compare highlights again with the actual delivery material and normals.

This example has no rig for testing. Evaluate [deformation](edge-flow.md#motion-and-decision) on the target asset with its own rig, weights and corrective shapes.
