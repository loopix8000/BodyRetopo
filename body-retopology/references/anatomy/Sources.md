# Sources and production notes

## A · Anatomical structures

**BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International**

[BodyParts3D archive](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html) · [Attribution terms](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The anatomical panels use selected bones and muscles from the adult male specimen in `isa_BP3D_4.0_obj_99.zip`. We omitted some overlapping layers, added color around landmarks and rendered orthographic views to show how the underlying structures relate to the surface.

## B · Surface and curves

[Human Base Meshes v1.4.1 by Blender Studio and the community](https://www.blender.org/download/demo-files/) · [Bundle](https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)

The surface model is **Body Female - Realistic**. The source file credits Dan Ulrich. The base mesh retains its original coordinates and connectivity. The visible surface was evaluated at Multiresolution level 2. The 18 scenes share a single body and use individual orthographic cameras and independent 3D Bézier curves. We located landmarks in projection and used ray intersections to find the surface in 3D. The curve centers sit approximately 0.12 mm above the surface along its normals to reduce overlap.

The curves, layout and commentary are our interpretation. They suggest directions to inspect. The model author did not define them as muscle boundaries or required topology. Check motion with the target body's actual weights and rig.

[Blender Studio on using base meshes](https://studio.blender.org/training/realistic-human-research/use-of-base-meshes/) · [Retopology](https://studio.blender.org/training/realistic-human-research/retopology/)

## Connectivity studies

The [paired studies](../research.md#paired-studies) use the same cameras and the same CC0 Blender Studio body credited above. Panel A projects our independent Bézier curves on the evaluated sculpture. Panel B projects edges directly from the original base mesh, including its intentional or incidental triangles. The camera is shared but subdivision can change the outline. No study assigns an intention to the original artist. External articles in the research guide are reading suggestions. Their images and meshes are not distributed here.

## Anatomy and terminology

[Shoulder](https://www.ncbi.nlm.nih.gov/books/NBK536933/) · [Axilla](https://www.ncbi.nlm.nih.gov/books/NBK547723/) · [Scapula](https://www.ncbi.nlm.nih.gov/books/NBK538319/) · [Abdomen](https://www.ncbi.nlm.nih.gov/books/NBK553104/) · [Pelvis](https://www.ncbi.nlm.nih.gov/books/NBK519524/) · [Gluteal fold](https://pubmed.ncbi.nlm.nih.gov/18338103/) · [Elbow](https://www.ncbi.nlm.nih.gov/books/NBK532948/) · [Forearm](https://www.ncbi.nlm.nih.gov/books/NBK545260/) · [Thigh](https://www.ncbi.nlm.nih.gov/books/NBK500008/) · [Patella](https://www.ncbi.nlm.nih.gov/books/NBK519534/) · [Popliteal fossa](https://www.ncbi.nlm.nih.gov/books/NBK532891/) · [Gastrocnemius](https://www.ncbi.nlm.nih.gov/books/NBK532946/)

## Project example

The [v10 case study](../atlas.md) comes from the artist's own project. The anatomical and surface panels use the two independent sources described above.
