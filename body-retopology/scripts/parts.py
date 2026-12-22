"""Check region connectivity and adjacent faces in background Blender."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from body import evaluated, open_source, select_mesh


def values(mesh, name, domain, kind):
    # 이전 파일의 속성명을 읽기 전용으로 호환한다.
    legacy = {"Body Region":"바디 파츠", "Region Boundary":"파츠 경계", "Boundary Faces":"지지면"}
    attribute = mesh.attributes.get(name)
    if attribute is None and name in legacy:
        attribute = mesh.attributes.get(legacy[name])
    if attribute is None or attribute.domain != domain or attribute.data_type != kind:
        raise ValueError(f"Attribute {name} must have domain {domain} and type {kind}.")
    return [v.value for v in attribute.data]


def audit_parts(mesh):
    ids = values(mesh, "Body Region", "FACE", "INT")
    seams = values(mesh, "Region Boundary", "EDGE", "BOOLEAN")
    bands = values(mesh, "Boundary Faces", "FACE", "BOOLEAN")
    incident = defaultdict(list)
    for face in mesh.polygons:
        for k in face.loop_indices:
            incident[mesh.loops[k].edge_index].append(face.index)
    graph = defaultdict(list)
    actual = set()
    counts = Counter()
    rims = set()
    invalid = []
    for edge in mesh.edges:
        linked = incident[edge.index]
        if len(linked) == 1:
            rims.update(edge.vertices)
        elif len(linked) != 2:
            invalid.append(edge.index)
        else:
            a, b = linked
            if ids[a] != ids[b]:
                actual.add(edge.index)
                counts.update(edge.vertices)
            else:
                graph[a].append(b)
                graph[b].append(a)

    pending = set(range(len(ids)))
    parts = []
    while pending:
        seed = pending.pop()
        region = [seed]
        for i in region:
            for j in graph[i]:
                if j in pending:
                    pending.remove(j)
                    region.append(j)
        parts.append({"part": ids[seed], "faces": len(region), "seed": seed})
    expected = {q.index for q in mesh.polygons if any(i in counts for i in q.vertices)}
    marked = {i for i, state in enumerate(seams) if state}
    selected = {i for i, state in enumerate(bands) if state}
    ends = sorted(i for i, degree in counts.items() if degree == 1)
    return dict(faces=len(ids), part_types=len(set(ids)), regions=len(parts),
                boundary_edges=len(actual), support_faces=len(expected),
                unassigned_faces=[i for i, k in enumerate(ids) if k < 1],
                bad_edges=invalid, unmatched_edges=sorted(actual ^ marked),
                unmatched_support=sorted(expected ^ selected),
                interior_dead_ends=[i for i in ends if i not in rims],
                rim_ends=[i for i in ends if i in rims], components=parts)


def main():
    if not bpy.app.background:
        raise RuntimeError("Run in background Blender.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--object")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.input.suffix.lower() != ".blend" or not args.input.is_file():
        parser.error("Supply a Blender file with region attributes.")
    open_source(args.input.resolve())
    report = audit_parts(evaluated(select_mesh(args.object)))
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        with args.report.open("x", encoding="utf8") as fp:
            fp.write(text)
        print("Region audit", args.report)
    else:
        print(text)
    if any(report[key] for key in ("unassigned_faces", "bad_edges", "unmatched_edges",
                                   "unmatched_support", "interior_dead_ends")):
        raise ValueError("Check the marked boundaries and adjacent faces.")


if __name__ == "__main__":
    main()
