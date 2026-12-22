"""Inspect, prepare, export and reopen a body mesh in background Blender."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from checks import boundaries, compare_rims, comparison, coordinates, counts, topology, triangles


def fresh_scene():
    if bpy.data.filepath or "--factory-startup" not in sys.argv[:sys.argv.index("--")]:
        raise RuntimeError("Use --factory-startup in a fresh background session.")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def open_source(path):
    suffix = path.suffix.lower()
    if suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True, use_scripts=False)
        return
    fresh_scene()
    loaders = {".obj": bpy.ops.wm.obj_import, ".ply": bpy.ops.wm.ply_import,
               ".stl": bpy.ops.wm.stl_import, ".fbx": bpy.ops.import_scene.fbx,
               ".glb": bpy.ops.import_scene.gltf, ".gltf": bpy.ops.import_scene.gltf}
    if suffix not in loaders:
        raise ValueError("Supported inputs are BLEND, OBJ, PLY, STL, FBX, GLB and glTF.")
    loaders[suffix](filepath=str(path))


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def select_mesh(name):
    objects = [o for o in meshes() if not name or o.name == name]
    if len(objects) != 1:
        raise ValueError("Select one mesh with --object. Available meshes include " + str([o.name for o in meshes()]))
    o = objects[0]
    if o.name not in bpy.context.view_layer.objects:
        raise ValueError("The current view layer excludes this object. Enable it in a copy.")
    if o.mode == "EDIT":
        o.update_from_editmode()
    return o


def info(o):
    return dict(name=o.name, mode=o.mode, visible=o.visible_get(), counts=counts(o.data),
                dimensions=list(o.dimensions), matrix_world=[list(row) for row in o.matrix_world],
                modifiers=[(m.name, m.type, m.show_viewport) for m in o.modifiers],
                groups=len(o.vertex_groups), uv=list(o.data.uv_layers.keys()),
                keys=list(o.data.shape_keys.key_blocks.keys()) if o.data.shape_keys else [],
                materials=[m.name if m else None for m in o.data.materials],
                custom_normals=o.data.has_custom_normals, forced_wire=o.show_wire,
                all_edges=o.show_all_edges, display_type=o.display_type)


def evaluated(o, raw=False):
    if raw:
        obj = o
        mesh = o.data.copy()
    else:
        graph = bpy.context.evaluated_depsgraph_get()
        obj = o.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(obj, depsgraph=graph)
    if not mesh.polygons:
        raise ValueError("The selected mesh has no faces.")
    matrix = obj.matrix_world
    if abs(matrix.to_3x3().determinant()) == 0:
        raise ValueError("The object has a zero scale component.")
    mesh.transform(matrix)
    if matrix.to_3x3().determinant() < 0:
        mesh.flip_normals()
    mesh.update()
    return mesh


def make_frame(mesh, args):
    up = Vector(args.up)
    front = Vector(args.front)
    if up.length == 0 or front.length == 0 or front.normalized().cross(up.normalized()).length < 1e-5:
        raise ValueError("Supply nonparallel up and front vectors.")
    up.normalize()
    right = up.cross(front).normalized()
    rotation = Matrix((right, up.cross(right), up))
    coords = coordinates(mesh)
    origin = Vector(args.origin) if args.origin else Vector((coords.min(0) + coords.max(0)) / 2)
    extent = np.ptp((coords - np.array(origin)) @ np.array(rotation).T, axis=0).max()
    if not math.isfinite(extent) or extent <= 0:
        raise ValueError("Could not determine a valid model scale.")
    scale = 1000.0 / extent
    matrix = Matrix.Scale(scale, 4) @ rotation.to_4x4() @ Matrix.Translation(-origin)
    units = bpy.context.scene.unit_settings
    return dict(world_to_work=[list(row) for row in matrix], scale=scale,
                unit_system=units.system, unit_scale=units.scale_length)


def write_ply(mesh, path):
    # 작업용 삼각화는 PLY 안에서만 한다.
    xyz = coordinates(mesh).astype("<f4")
    faces = triangles(mesh)
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(xyz)}\nproperty float x\nproperty float y\nproperty float z\n"
              f"element face {len(faces)}\nproperty list uchar uint vertex_indices\nend_header\n")
    packed = np.empty(len(faces), dtype=[("size", "u1"), ("indices", "<u4", 3)])
    packed["size"] = 3
    packed["indices"] = faces
    with path.open("xb") as fp:
        fp.write(header.encode("ascii"))
        xyz.tofile(fp)
        packed.tofile(fp)


def write_obj(mesh, path):
    # Blender 기본 OBJ 내보내기 축을 따른다.
    with path.open("x", encoding="ascii") as fp:
        fp.write("o Retopo\n")
        for x, y, z in coordinates(mesh):
            fp.write(f"v {x:.9f} {z:.9f} {-y:.9f}\n")
        for f in mesh.polygons:
            fp.write("f " + " ".join(str(i + 1) for i in f.vertices) + "\n")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for block in iter(lambda: fp.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def frame_at(path):
    return json.loads((path / "frame.json").read_text(encoding="utf8"))


def link_mesh(mesh):
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def audit(obj, prepared, samples):
    mesh = evaluated(obj)
    report = {"source": info(obj), "evaluated_world_bu": topology(mesh)}
    report["views"] = [dict(grid=s.overlay.show_ortho_grid, floor=s.overlay.show_floor,
                            wire=s.overlay.show_wireframes, overlays=s.overlay.show_overlays,
                            shading=s.shading.type) for area in bpy.context.screen.areas
                       if area.type == "VIEW_3D" for s in [area.spaces.active]]
    if prepared:
        frame = frame_at(prepared)
        high = prepared / "high.ply"
        if digest(high) != frame["ply_sha256"]:
            raise ValueError("The high-poly PLY does not match the work frame.")
        mesh.transform(Matrix(frame["world_to_work"]))
        mesh.update()
        low = link_mesh(mesh)
        bpy.ops.wm.ply_import(filepath=str(high))
        ref = bpy.context.selected_objects[0]
        if not np.allclose(np.asarray(ref.matrix_world), np.eye(4)):
            raise ValueError("Unexpected PLY coordinate system.")
        report["distance"] = comparison(ref, low, samples, frame["scale"])
    return report


def mirror_half(mesh, side, plane):
    # 이미 양쪽이 완성된 대칭 메시만 편집용 반쪽으로 변환한다.
    pts = coordinates(mesh)
    tol = 0.0001
    tree = KDTree(len(pts))
    for i, p in enumerate(pts):
        tree.insert(p, i)
    tree.balance()
    twins = []
    for p in pts:
        x, y, z = p
        hits = tree.find_range((2 * plane - x, y, z), tol)
        if len(hits) != 1:
            raise ValueError("No exact symmetric vertex pair. Inspect the full mesh.")
        twins.append(hits[0][1])
    sign = 1 if side == "positive" else -1
    pos = (pts[:, 0] - plane) * sign
    def ordered(ids):
        start = ids.index(min(ids))
        return tuple(ids[start:] + ids[:start])
    faces = [list(poly.vertices) for poly in mesh.polygons]
    keys = {ordered(face) for face in faces}
    keep = []
    for face in faces:
        if ordered([twins[i] for i in reversed(face)]) not in keys:
            raise ValueError("Face connectivity or winding differs across the mirror plane.")
        values = pos[face]
        if np.max(values) <= tol and np.min(values) < -tol:
            continue
        if np.min(values) < -tol or np.max(values) <= tol:
            raise ValueError("A face crosses or lies on the center plane.")
        keep.append(face)
    indices = sorted(set(i for face in keep for i in face))
    mapping = {i: k for k, i in enumerate(indices)}
    pts[np.abs(pos) <= tol, 0] = plane
    half = bpy.data.meshes.new("Editable half")
    half.from_pydata(pts[indices].tolist(), [], [[mapping[i] for i in face] for face in keep])
    half.update()
    return half


def deliver(args):
    if args.input.suffix.lower() != ".obj" or args.output.suffix.lower() != ".blend":
        raise ValueError("Supply a QuadLoom OBJ and a new .blend output path.")
    frame = frame_at(args.prepared)
    obj = select_mesh(None)
    # OBJ 가져오기는 버전에 따라 축 회전을 오브젝트 행렬에 둔다.
    mesh = obj.data
    mesh.transform(obj.matrix_world)
    mesh.update()
    original = counts(mesh)
    work_points = coordinates(mesh)
    source_tree = KDTree(len(work_points))
    for i, p in enumerate(work_points):
        source_tree.insert(p, i)
    source_tree.balance()
    if original["ngons"] or args.quads_only and original["triangles"]:
        raise ValueError("Check the face policy. Resolve n-gons and verify whether triangles are allowed.")
    if args.mirror:
        mesh = mirror_half(mesh, args.mirror, args.plane)
    # 원점과 축을 오브젝트 행렬에 반영해 로컬 X 미러를 유지한다.
    scale = frame["scale"]
    plane = args.plane if args.mirror else 0.0
    local = Matrix.Scale(1.0 / scale, 4) @ Matrix.Translation((-plane, 0, 0))
    world = Matrix(frame["world_to_work"]).inverted() @ local.inverted()
    mesh.transform(local)
    mesh.update()
    if args.mirror:
        old_mesh = obj.data
        obj.data = mesh
        if not old_mesh.users:
            bpy.data.meshes.remove(old_mesh)
    obj.name = mesh.name = args.name
    obj.matrix_world = world
    if args.mirror:
        mod = obj.modifiers.new("Mirror", "MIRROR")
        mod.use_clip = True
        mod.use_mirror_merge = True
        mod.merge_threshold = 0.0001 / scale
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    mesh.update()
    obj.display_type = "TEXTURED"
    obj.show_wire = False
    obj.show_all_edges = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    units = bpy.context.scene.unit_settings
    units.system = frame["unit_system"]
    units.scale_length = frame["unit_scale"]
    for area in bpy.context.screen.areas:
        if area.type != "VIEW_3D":
            continue
        sp = area.spaces.active
        sp.shading.type = "SOLID"
        ov = sp.overlay
        ov.show_overlays = ov.show_floor = ov.show_ortho_grid = True
        ov.show_axis_x = ov.show_axis_y = ov.show_outline_selected = True
        ov.show_wireframes = False
        view = sp.region_3d
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        view.view_location = sum(corners, Vector()) / 8
        view.view_distance = max((q - view.view_location).length for q in corners) * 3
        sp.clip_end = max(sp.clip_end, view.view_distance * 5)
        sp.clip_start = min(sp.clip_start, view.view_distance / 100)
    def verify(body):
        actual = evaluated(body)
        checked = topology(actual)
        actual.transform(Matrix(frame["world_to_work"]))
        hits = [source_tree.find(p) for p in coordinates(actual)]
        if len({i for _, i, _ in hits}) != len(work_points) or max(d for _, _, d in hits) > .001:
            raise ValueError("The reconstructed body and OBJ differ in work coordinates. Check axes and origin.")
        if any(checked[k] != v for k, v in original.items()):
            raise ValueError("The evaluated mesh differs from the original OBJ in face, edge or vertex count.")
        defects = ("loose_vertices", "loose_edges", "multi_face_edges", "winding_conflicts",
                   "zero_edges", "degenerate_faces", "coincident_vertices", "nonmanifold_vertices",
                   "intersections_excluding_shared_vertices")
        if any(checked[k] for k in defects) or any(not b["closed"] for b in checked["boundaries"]):
            raise ValueError("Structural issues to review · " + str({k: checked[k] for k in defects}))
        return checked
    before = verify(obj)
    require_new(args.output)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output), compress=True)
    open_source(args.output)
    body = select_mesh(None)
    after = verify(body)
    if before != after or body.show_wire or body.show_all_edges:
        raise ValueError("Check the reopened file and display state.")
    return {"output": str(args.output), "source": info(body), "evaluated_world_bu": after}


def require_new(path):
    if path.exists():
        raise FileExistsError("Choose a new output path. " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("inspect", "prepare", "resume", "deliver", "audit"):
        p = commands.add_parser(action)
        p.add_argument("input", type=Path)
        if action in ("prepare", "resume", "audit"):
            p.add_argument("--object")
        if action in ("prepare", "resume"):
            p.add_argument("--raw", action="store_true")
        if action in ("resume", "deliver", "audit"):
            p.add_argument("--prepared", type=Path, required=action != "audit")
        if action in ("resume", "deliver", "prepare"):
            p.add_argument("--output", type=Path, required=True)
        if action == "prepare":
            p.add_argument("--up", type=float, nargs=3, default=(0, 0, 1))
            p.add_argument("--front", type=float, nargs=3, default=(0, -1, 0))
            p.add_argument("--origin", type=float, nargs=3)
        if action == "deliver":
            p.add_argument("--name", default="Body Retopology")
            p.add_argument("--quads-only", action="store_true")
            p.add_argument("--mirror", choices=("positive", "negative"))
            p.add_argument("--plane", type=float)
        if action == "audit":
            p.add_argument("--samples", type=int, default=20000)
            p.add_argument("--baseline", type=Path)
        p.add_argument("--report", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.app.background:
        raise RuntimeError("Run in background Blender.")
    if getattr(args, "output", None):
        args.output = args.output.resolve()
        require_new(args.output)
    if args.report:
        args.report = args.report.resolve()
        require_new(args.report)
        if args.report == getattr(args, "output", None):
            parser.error("Choose distinct paths for the output and report.")
    if not args.input.is_file():
        raise FileNotFoundError(str(args.input))
    open_source(args.input.resolve())
    if args.action == "inspect":
        report = dict(file=str(args.input), scene=bpy.context.scene.name,
                      scale=bpy.context.scene.unit_settings.scale_length, meshes=[info(o) for o in meshes()])
    elif args.action == "deliver":
        if bool(args.mirror) != (args.plane is not None):
            parser.error("Use --mirror and --plane together.")
        report = deliver(args)
    elif args.action == "audit":
        if args.samples <= 0:
            parser.error("Sample count must be positive.")
        report = audit(select_mesh(args.object), args.prepared, args.samples)
        if args.baseline:
            previous = json.loads(args.baseline.read_text(encoding="utf8"))
            report["rim_comparison"] = compare_rims(
                previous["evaluated_world_bu"]["boundaries"], report["evaluated_world_bu"]["boundaries"])
    else:
        obj = select_mesh(args.object)
        mesh = evaluated(obj, args.raw)
        frame = make_frame(mesh, args) if args.action == "prepare" else frame_at(args.prepared)
        mesh.transform(Matrix(frame["world_to_work"]))
        mesh.update()
        xyz = coordinates(mesh)
        report = dict(source=info(obj), raw=args.raw, counts=counts(mesh),
                      work_bounds=[xyz.min(0).tolist(), xyz.max(0).tolist()], **boundaries(mesh, xyz))
        if args.action == "prepare":
            args.output.mkdir()
            ply = args.output / "high.ply"
            write_ply(mesh, ply)
            frame.update(report, ply_sha256=digest(ply))
            (args.output / "frame.json").write_text(json.dumps(frame, ensure_ascii=False, indent=2), encoding="utf8")
        else:
            if args.output.suffix.lower() != ".obj":
                parser.error("Use .obj for the resume mesh.")
            write_obj(mesh, args.output)
    message = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        with args.report.open("x", encoding="utf8") as fp:
            fp.write(message)
        print("Inspection report", args.report)
    else:
        print(message)


if __name__ == "__main__":
    main()
