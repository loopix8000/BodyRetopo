"""Check topology and triangulation separately in the evaluated mesh."""
from collections import defaultdict
import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def array(collection, key, width, dtype=np.int32):
    data = np.empty((len(collection), width), dtype=dtype)
    collection.foreach_get(key, data.ravel())
    return data


def coordinates(mesh):
    return array(mesh.vertices, "co", 3, np.float32).astype(float)


def triangles(mesh):
    mesh.calc_loop_triangles()
    return array(mesh.loop_triangles, "vertices", 3)


def counts(mesh):
    sizes = array(mesh.polygons, "loop_total", 1).ravel()
    return dict(vertices=len(mesh.vertices), edges=len(mesh.edges), faces=len(sizes),
                quads=int((sizes == 4).sum()), triangles=int((sizes == 3).sum()),
                ngons=int((sizes > 4).sum()), triangulated=int((sizes - 2).sum()))


def boundaries(mesh, points, ordered=False):
    # 고밀도 메시에서는 경계 변만 파이썬 자료구조로 만든다.
    indices = array(mesh.loops, "edge_index", 1).ravel()
    used = np.bincount(indices, minlength=len(mesh.edges))
    graph = defaultdict(list)
    for index in np.flatnonzero(used == 1):
        a, b = mesh.edges[int(index)].vertices
        graph[a].append(b)
        graph[b].append(a)
    components = []
    remaining = set(graph)
    while remaining:
        seed = remaining.pop()
        visited = [seed]
        for i in visited:
            for j in graph[i]:
                if j in remaining:
                    remaining.remove(j)
                    visited.append(j)
        closed = all(len(graph[i]) == 2 for i in visited)
        pairs = [(i, j) for i in visited for j in graph[i] if i < j]
        lengths = np.linalg.norm(points[[i for i, j in pairs]] - points[[j for i, j in pairs]], axis=1)
        xyz = points[visited]
        ring = dict(closed=closed, edges=len(pairs), perimeter=float(lengths.sum()),
                    center=xyz.mean(0).tolist(), bounds=[xyz.min(0).tolist(), xyz.max(0).tolist()])
        if ordered and closed:
            chain = [seed, graph[seed][0]]
            while len(chain) < len(visited):
                a, b = graph[chain[-1]]
                chain.append(b if a == chain[-2] else a)
            ring["ordered_bu"] = points[chain].tolist()
        components.append(ring)
    components.sort(key=lambda x: x["center"][2], reverse=True)
    return dict(boundaries=components, boundary_edges=int((used == 1).sum()),
                loose_edges=int((used == 0).sum()), multi_face_edges=int((used > 2).sum()))


def compare_rims(baseline, current):
    """가장 가까운 중심이 서로 대응할 때 시작점과 순회 방향을 맞춰 비교한다."""
    if not baseline or not current:
        return {"before": len(baseline), "after": len(current), "pairs": []}
    previous = np.array([r["center"] for r in baseline])
    new = np.array([r["center"] for r in current])
    distance = np.linalg.norm(previous[:, None] - new[None, :], axis=-1)
    rows = []
    for i, j in enumerate(distance.argmin(axis=1)):
        before, after = baseline[i], current[j]
        row = dict(before_index=i, after_index=int(j), edges=[before["edges"], after["edges"]],
                   center_shift_bu=float(distance[i, j]))
        rows.append(row)
        if (distance[:, j].argmin() != i or (distance[i] == distance[i, j]).sum() > 1 or
                (distance[:, j] == distance[i, j]).sum() > 1):
            row["review"] = "Ambiguous match"
        elif not before["closed"] or not after["closed"]:
            row["review"] = "Branched boundary"
        elif before["edges"] != after["edges"]:
            row["review"] = "Edge count changed"
        else:
            a = np.array(before["ordered_bu"])
            b = np.array(after["ordered_bu"])
            # 첫 점만으로 시작점을 확정하지 않고 모든 순환 위치를 비교한다.
            row["max_delta_bu"] = float(min(
                np.linalg.norm(a - np.roll(order, k, axis=0), axis=1).max()
                for order in (b, b[::-1]) for k in range(len(b))))
    return {"before": len(baseline), "after": len(current), "pairs": rows}


def topology(mesh):
    # 저폴리용 검사. 경계의 연결 여부와 경계 밖의 불량 정점을 따로 기록한다.
    x = coordinates(mesh)
    report = {**counts(mesh), **boundaries(mesh, x, ordered=True)}
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        report["loose_vertices"] = sum(not v.link_edges for v in bm.verts)
        report["nonmanifold_vertices"] = sum(not v.is_manifold for v in bm.verts)
        report["winding_conflicts"] = sum(e.is_manifold and not e.is_contiguous for e in bm.edges)
        report["interior_poles"] = sum(v.is_manifold and not v.is_boundary and
                                       len(v.link_edges) != 4 for v in bm.verts)
        report["coincident_vertices"] = len(x) - len(np.unique(x, axis=0))
        remaining = set(bm.verts)
        islands = 0
        while remaining:
            islands += 1
            stack = [remaining.pop()]
            while stack:
                node = stack.pop()
                for edge in node.link_edges:
                    other = edge.other_vert(node)
                    if other in remaining:
                        stack.append(other)
                        remaining.remove(other)
        report["components"] = islands
        scale = float(np.linalg.norm(np.ptp(x, axis=0)))
        report["zero_edges"] = sum(e.calc_length() <= scale * 1e-9 for e in bm.edges)
        report["degenerate_faces"] = sum(f.calc_area() <= scale ** 2 * 1e-14 for f in bm.faces)
        concave = []
        aspects = []
        for face in bm.faces:
            if len(face.verts) != 4:
                continue
            if any(not loop.is_convex for loop in face.loops):
                concave.append(face.index)
            lengths = [e.calc_length() for e in face.edges]
            aspects.append((max(lengths) / max(min(lengths), 1e-20), face.index))
        report["nonconvex_quads"] = len(concave)
        report["nonconvex_examples"] = concave[:12]
        report["longest_edge_ratios"] = sorted(aspects, reverse=True)[:8]
    finally:
        bm.free()
    tris = triangles(mesh)
    tree = BVHTree.FromPolygons(x.tolist(), tris.tolist(), all_triangles=True)
    parents = array(mesh.loop_triangles, "polygon_index", 1).ravel()
    collisions = set()
    for i, j in tree.overlap(tree):
        if i < j and parents[i] != parents[j] and not set(tris[i]).intersection(tris[j]):
            collisions.add(tuple(sorted((int(parents[i]), int(parents[j])))))
    report["intersections_excluding_shared_vertices"] = len(collisions)
    report["intersection_examples"] = sorted(collisions)[:12]
    return report


def sample_surface(mesh, count, rng):
    xyz = coordinates(mesh)
    faces = triangles(mesh)
    areas = np.empty(len(faces))
    for start in range(0, len(faces), 100000):
        section = slice(start, start + 100000)
        p = xyz[faces[section]]
        areas[section] = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    if not np.isfinite(areas).all() or areas.sum() <= 0:
        raise ValueError("A mesh with nonzero surface area is required.")
    selection = rng.choice(len(faces), count, p=areas / areas.sum())
    a, b, c = xyz[faces[selection]].transpose(1, 0, 2)
    u, v = rng.random((2, count, 1))
    t = np.sqrt(u)
    return (1 - t) * a + t * ((1 - v) * b + v * c)


def comparison(high, low, count, scale):
    # 두 오브젝트의 좌표 자체가 같은 작업 공간에 놓여 있어야 한다.
    graph = bpy.context.evaluated_depsgraph_get()
    rng = np.random.default_rng(42)
    result = {"samples_each": count}
    for label, source, target in (("high_to_low", high, low), ("low_to_high", low, high)):
        points = sample_surface(source.data, count, rng)
        tree = BVHTree.FromObject(target, graph)
        distance = np.array([tree.find_nearest(p)[3] for p in points])
        worst = int(distance.argmax())
        result[label] = dict(mean_bu=float(distance.mean() / scale),
                             p95_bu=float(np.percentile(distance, 95) / scale),
                             max_bu=float(distance[worst] / scale),
                             worst_work_xyz=points[worst].tolist())
    return result
