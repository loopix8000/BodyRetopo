"""Extract evaluated geometry and corner normals in a shared work frame."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from body import select_mesh, frame_at, open_source
from checks import array, counts, topology, triangles


def edge_roles(mesh, requested):
    # 예전 파일은 원래 속성명을 보존한다. 개별 경로를 합칠 때에도 실제 엣지만 사용한다.
    names = [a.name for a in mesh.attributes if a.domain == "EDGE" and a.data_type == "BOOLEAN"]
    # 실제 속성명이 일치하면 항상 우선하고, 없을 때만 초판의 같은 속성명을 찾는다.
    if requested and requested not in names:
        for current, legacy in (("Edge Flow Design", "엣지 플로우 설계"), ("Region Boundary", "파츠 경계")):
            if requested in (current, legacy):
                requested = next((name for name in (current, legacy) if name in names), requested)
                break
    if requested and requested not in names:
        raise ValueError("Boolean edge attribute not found. Available attributes include " + str(names[:15]))
    paths = [key for key in names if key.startswith(("Edge · ", "변 · "))]
    options = [key for key in ("Edge Flow Design", "엣지 플로우 설계", "Region Boundary", "파츠 경계") if key in names]
    chosen = [requested] if requested else options[:1] or paths
    flags = np.zeros(len(mesh.edges), dtype=bool)
    for key in chosen:
        flags |= array(mesh.attributes[key].data, "value", 1, bool).ravel()
    # v10은 개별 경로 중 일부만 별도 속성을 갖는다. 이들을 모두 포함하는 유일한 대표 속성을 읽는다.
    if not requested and not options and paths and flags.any():
        groups = {name:array(mesh.attributes[name].data, "value", 1, bool).ravel()
                  for name in names if name.startswith(("Main ", "주요 "))}
        matching = [k for k,v in groups.items() if v[flags].all()]
        if len(matching) == 1:
            chosen, flags = ["Edge Flow Design (combined legacy attribute)"], groups[matching[0]]
    return flags, chosen


def network(mesh, edges, flags):
    if not flags.any():
        return None
    adj = {}
    for a,b in edges[flags].tolist():
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    remaining = set(adj)
    components = 0
    while remaining:
        stack = [remaining.pop()]
        while stack:
            nbr = adj[stack.pop()] & remaining
            stack.extend(nbr)
            remaining -= nbr
        components += 1
    ids = array(mesh.loops, "edge_index", 1).ravel()
    rims = set(edges[np.bincount(ids, minlength=len(edges)) == 1].ravel())
    ends = {v for v in adj if len(adj[v]) == 1}
    return dict(vertices=len(adj), components=components, rim_ends=len(ends & rims),
                interior_ends=sorted(ends-rims))


def capture(obj, a, frame, out):
    graph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(graph)
    m = ev.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
    try:
        if not m or not m.polygons:
            raise ValueError("The evaluated mesh has no faces.")
        world = np.asarray(ev.matrix_world, dtype=float)
        matrix = world if a.work else np.asarray(frame["world_to_work"], dtype=float) @ world
        xyz = array(m.vertices, "co", 3, np.float32)
        xyz = (xyz @ matrix[:3, :3].T + matrix[:3, 3]).astype("f")
        if not np.isfinite(xyz).all():
            raise ValueError("The mesh contains non-finite coordinates.")
        tri = triangles(m)
        # 작업용 PLY/OBJ는 법선이 없는 교환 메시다. 원본 .blend의 분할 법선과 구별한다.
        recalculated = a.smooth or (a.work and not m.has_custom_normals)
        if recalculated:
            normals = array(m.vertex_normals, "vector", 3, np.float32)
            loops = np.empty((0, 3), np.int32)
        else:
            normals = array(m.corner_normals, "vector", 3, np.float32)
            loops = array(m.loop_triangles, "loops", 3)
            if not len(normals):
                raise ValueError("Could not read evaluated corner normals.")
        normals = (normals @ np.linalg.inv(matrix[:3, :3])).astype("f")
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-20)
        if np.linalg.det(matrix[:3, :3]) < 0:
            tri = tri[:, ::-1]
            loops = loops[:, ::-1]
        edges, flags, fields = np.empty((0, 2), np.int32), np.empty(0, bool), []
        audit = {}
        if not a.high:
            edges = array(m.edges, "vertices", 2)
            flags, fields = edge_roles(m, a.flow_edge)
            if len(m.polygons) <= 150000:
                details = topology(m)
                audit = {k:v for k,v in details.items() if isinstance(v, int)}
        armatures = [mod.object for mod in ev.modifiers if mod.type == "ARMATURE" and
                     mod.show_viewport and mod.object and mod.object.data.pose_position == "POSE"]
        bones = {rig.name + "/" + b.name: np.asarray(b.matrix).ravel().tolist()
                 for rig in armatures for b in rig.pose.bones if b.bone.use_deform}
        meta = dict(name=obj.name, counts=counts(m), source_counts=counts(obj.data), audit=audit,
                    network=network(m,edges,flags),
                    frame=bpy.context.scene.frame_current, normals="vertex" if recalculated else "corner",
                    custom_normals=bool(m.has_custom_normals), fields=fields, flow_edges=int(flags.sum()),
                    work_bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()], armatures=[r.name for r in armatures])
        with out.open("xb") as f:
            np.savez(f, xyz=xyz, tri=tri, normals=normals, loops=loops, edges=edges, flags=flags,
                     meta=json.dumps(meta, ensure_ascii=False), bones=json.dumps(bones, ensure_ascii=False))
        print("Captured mesh", obj.name, meta["frame"], meta["counts"]["faces"], "faces")
    finally:
        ev.to_mesh_clear()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("prepared", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--object")
    ap.add_argument("--frames", type=int, nargs="+")
    ap.add_argument("--flow-edge")
    for arg in ("work", "high", "smooth"):
        ap.add_argument("--" + arg, action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not bpy.app.background or "--factory-startup" not in sys.argv or bpy.data.filepath:
        raise RuntimeError("Run in an isolated Blender session with factory settings.")
    frame = frame_at(a.prepared)
    open_source(a.source.resolve())
    obj = select_mesh(a.object)
    for index, number in enumerate(a.frames or [None]):
        if number is not None:
            bpy.context.scene.frame_set(number)
        bpy.context.view_layer.update()
        capture(obj, a, frame, a.output.with_name(f"{a.output.name}-{index}.npz"))


if __name__ == "__main__":
    main()
