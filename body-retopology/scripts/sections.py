"""Measure perimeter, center and extrema on parallel sections of a prepared mesh."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def read_prepared(folder):
    path = folder / "high.ply"
    meta = json.loads((folder / "frame.json").read_text(encoding="utf8"))
    with path.open("rb") as fp:
        checksum = hashlib.sha256()
        for block in iter(lambda: fp.read(1048576), b""):
            checksum.update(block)
        if checksum.hexdigest() != meta["ply_sha256"]:
            raise ValueError("Use high.ply and frame.json from the same preparation.")
        fp.seek(0)
        for line in fp:
            if line.strip() == b"end_header":
                break
        else:
            raise ValueError("Missing PLY header.")
        xyz = np.fromfile(fp, "<f4", 3 * meta["counts"]["vertices"]).reshape(-1, 3)
        faces = np.fromfile(fp, dtype=[("n", "u1"), ("t", "<u4", 3)])
    if np.any(faces["n"] != 3):
        raise ValueError("A triangular PLY from prepare is required.")
    return xyz.astype(float), np.ascontiguousarray(faces["t"]), meta["scale"]


def contours(xyz, crossed, signed, spacing):
    # 가까운 두 팔다리가 붙지 않도록 원래 메시의 변 번호를 교점의 키로 쓴다.
    graph = defaultdict(list)
    points = {}
    for a, b, c in crossed.tolist():
        pair = []
        for i, j in ((a, b), (b, c), (c, a)):
            if (signed[i] > 0) == (signed[j] > 0):
                continue
            key = (min(i, j), max(i, j))
            pair.append(key)
            if key not in points:
                t = signed[i] / (signed[i] - signed[j])
                points[key] = xyz[i] + t * (xyz[j] - xyz[i])
        if len(pair) == 2:
            graph[pair[0]].append(pair[1])
            graph[pair[1]].append(pair[0])
    remaining = set(graph)
    result = []
    while remaining:
        keys = [remaining.pop()]
        for key in keys:
            for other in graph[key]:
                if other in remaining:
                    remaining.remove(other)
                    keys.append(other)
        pairs = [(points[i], points[j]) for i in keys for j in graph[i] if i < j]
        start, end = np.asarray(pairs).transpose(1, 0, 2)
        lengths = np.linalg.norm(start - end, axis=1)
        perimeter = float(lengths.sum())
        if perimeter <= 1e-8:
            continue
        samples = np.vstack((start, end))
        center = np.average((start + end) / 2, axis=0, weights=lengths)
        closed = all(len(graph[i]) == 2 for i in keys)
        item = dict(closed=closed, center=center.tolist(), length=perimeter,
                    minimum=samples.min(0).tolist(), maximum=samples.max(0).tolist())
        if spacing and closed:
            item["even_edges_estimate"] = max(4, 2 * round(perimeter / (2 * spacing)))
        result.append(item)
    return sorted(result, key=lambda row: -row["length"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prepared", type=Path)
    p.add_argument("--point", nargs=3, type=float, required=True)
    p.add_argument("--normal", nargs=3, type=float, required=True)
    p.add_argument("--step", type=float, default=1)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--spacing", type=float)
    p.add_argument("--report", type=Path)
    args = p.parse_args()
    axis = np.array(args.normal)
    if np.linalg.norm(axis) < 1e-12 or args.count < 1 or (args.spacing is not None and args.spacing <= 0):
        p.error("Check the plane normal, section count and target edge length.")
    axis /= np.linalg.norm(axis)
    xyz, faces, scale = read_prepared(args.prepared)
    v = (xyz - args.point) @ axis
    low = v[faces].min(axis=1)
    high = v[faces].max(axis=1)
    rows = []
    for k in range(args.count):
        # 절단면이 원본 정점과 정확히 일치하는 경우를 피하고 실제 절단점을 기록한다.
        d = k * args.step
        if np.any(v == d):
            d += 1e-7
        cross = faces[(low <= d) & (high > d)]
        rows.append(dict(point=(args.point + d * axis).tolist(),
                         contours=contours(xyz, cross, v - d, args.spacing)))
    text = json.dumps(dict(work_units_per_bu=scale, normal=axis.tolist(), slices=rows),
                      ensure_ascii=False, indent=2)
    if args.report:
        with args.report.open("x", encoding="utf8") as fp:
            fp.write(text)
        print("Sections measured", len(rows), args.report)
    else:
        print(text)


if __name__ == "__main__":
    main()
