"""Compare matched views or inspect compression and stretch on an existing rig."""
import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from design import GLOBAL, read, read_design, research_notes, review_form, sha, write
from metrics import Delta, LIGHTS, heat, strain, summarize
from raster import Camera, Mesh, View, inside, sheet


def arguments(action, args):
    ap = argparse.ArgumentParser(prog="retopo.py " + action, description=__doc__)
    ap.add_argument("--prepared", required=True, type=Path, help="Output directory from prepare")
    ap.add_argument("--design", type=Path, required=True, help="Design JSON with regions and intent")
    ap.add_argument("--output", type=Path, required=True, help="New output directory")
    ap.add_argument("--object", help="Candidate mesh name")
    ap.add_argument("--flow-edge", help="Boolean EDGE attribute to display")
    ap.add_argument("--angles", default="0,45,90,135,180,225,270,315", help="Comma-separated views in degrees, front 0 and back 180")
    ap.add_argument("--size", default=800, type=int, help="Long side of each panel in pixels (256 to 2048)")
    src = ap.add_mutually_exclusive_group(required=action != "preview")
    src.add_argument("--candidate", type=Path, help="Candidate file in world coordinates by default")
    if action == "compare":
        src.add_argument("--run", type=Path, help="Embedded QuadLoom session directory")
        ap.add_argument("--round", type=int, help="Saved round number before export")
        ap.add_argument("--work", action="store_true", help="Candidate already uses work coordinates")
        ap.add_argument("--baseline", type=Path, help="Earlier body in the same world coordinates")
        ap.add_argument("--baseline-object", help="Baseline mesh name")
        ap.add_argument("--baseline-work", action="store_true", help="Baseline already uses work coordinates")
        ap.add_argument("--smooth", action="store_true", help="Recompute vertex normals for a controlled comparison")
        ap.add_argument("--depth-range", type=float, default=2., help="Symmetric depth display range in work units")
    elif action=="pose":
        ap.add_argument("--frames", type=int, required=True, nargs="+", help="Rest frame followed by the pose frames")
    a = ap.parse_args(args)
    if not 256 <= a.size <= 2048:
        ap.error("Image size must be between 256 and 2048 pixels.")
    a.angles = list(dict.fromkeys(int(x)%360 for x in a.angles.split(",")))
    if not a.angles or len(a.angles)>36:
        ap.error("Choose 1 to 36 views at a time.")
    if action == "preview":
        if a.candidate or a.object or a.flow_edge:
            ap.error("Preview uses only the reference and design.")
    elif action == "pose":
        if len(set(a.frames)) < 2 or len(set(a.frames)) != len(a.frames):
            ap.error("Choose a rest frame and distinct pose frames.")
    else:
        if not np.isfinite(a.depth_range) or a.depth_range<=0:
            ap.error("Depth range must be positive.")
        if a.round is not None and (not a.run or a.round<1):
            ap.error("Use a positive --round with --run.")
        if a.run:
            state = read(a.run/"session.json")
            if sha(state["mesh"]) != sha(a.prepared/"high.ply"):
                ap.error("The session and prepared reference differ.")
            a.candidate = (a.run / f"round{a.round:02}" if a.round else a.run) / "retopo.obj"
            a.work = True
    return a


def capture(a, background, directory, role, src, obj=None, work=False, frames=None):
    basename = directory / role
    opts = []
    if work:
        opts.append("--work")
    if role == "reference":
        opts.append("--high")
    if getattr(a,"smooth",False):
        opts.append("--smooth")
    if obj:
        opts += ["--object",obj]
    if role=="candidate" and a.flow_edge:
        opts += ["--flow-edge",a.flow_edge]
    if frames:
        opts += ["--frames",*frames]
    before = sha(src)
    if background("capture.py", src.resolve(), a.prepared.resolve(), basename, *opts):
        raise RuntimeError("Could not extract the evaluated mesh. " + str(src))
    if before != sha(src):
        raise ValueError("The source changed during inspection. " + str(src))
    result = []
    for i in range(len(frames) if frames else 1):
        mesh = Mesh(directory / f"{role}-{i}.npz")
        mesh.meta.update(source=str(src.resolve()), sha256=before, work=work)
        result.append(mesh)
    return result


def region_defs(plan):
    return {GLOBAL:None, **{r["name"]:r["bounds"] for r in plan["regions"]}}


def rows_to_csv(rows, path):
    with path.open("x", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def maps(d, depth_range):
    return [d.l.shade(), d.silhouette(), heat(d.offset,d.common,depth_range,True),
            heat(d.angle,d.common,12), heat(d.light,d.common,8), heat(d.local,d.inner,2)]


def draw_compare(views, angle, out, plan, deltas, a, prefix):
    key = f"{prefix}{angle:03}"
    names = ["reference"] + list(deltas)
    labels = {"reference":"Reference", "baseline":"Baseline", "candidate":"Candidate"}
    guides = [g for r in plan["regions"] for g in r.get("guides",[])]
    model = views["candidate"].mesh.meta
    overlays = ["Matched camera", "Gold = actual paths" if model["flow_edges"] else "Candidate wireframe"]
    if guides:
        overlays.append("Pink = 3D guides")
    main = [views[name].shade() for name in names]
    headers = [labels[k] for k in names]
    if guides:
        main.append(views["reference"].wire(guides))
        headers.append("Reference with guides")
    main.append(views["candidate"].wire())
    sheet([main], headers+["Candidate edge flow"],
          f"Edge flow design   /   {angle:03}°", "   ·   ".join(overlays), out/f"flow_{key}.png")
    sheet([maps(d, a.depth_range) for d in deltas.values()],
          ["Standard light","Silhouette","Depth","Normals","Lighting","Local contrast"],
          f"Difference from reference   /   {angle:03}°",
          f"Outline  coral missing · mint added     Depth  blue inward · red outward ±{a.depth_range:g}     "
          "Normals 0–12°    Lighting 0–8%    Local 0–2%    Brighter = larger error",
          out/f"maps_{key}.png", [labels[k]+"  /  vs. reference" for k in deltas])
    sheet([[views[k].shade(az) for az in LIGHTS] for k in names],
          ["Far left","Left","Center","Right","Far right"],
          f"Highlight sweep   /   {angle:03}°", "Fixed camera with the light moving across five positions",
          out/f"lights_{key}.png", [labels[k] for k in names])
    return [f"{kind}_{key}.png" for kind in ("flow","maps","lights")]


def compare(a, frame, plan, meshes, output):
    regions = region_defs(plan)
    records = {name:dict(images=[], per_view={}) for name in regions}
    csv_rows = []
    cameras = [("", frame["work_bounds"])]
    if "crop" in plan:
        cameras.append(("detail_",plan["crop"]))
    for prefix,box in cameras:
        for angle in a.angles:
            cam = Camera(box,angle,a.size)
            views = {name:View(cam, mesh) for name,mesh in meshes.items()}
            diffs = {name:Delta(views["reference"],v) for name,v in views.items() if name!="reference"}
            if not prefix and not diffs["candidate"].common.any():
                raise ValueError("No shared pixels. Check registration, scale and pose.")
            images = draw_compare(views,angle,a.output,plan,diffs,a,prefix)
            for name,bounds in regions.items():
                if not prefix:
                    row = {role:d.stats(bounds) for role,d in diffs.items()}
                    records[name]["per_view"][str(angle)] = row
                    for role, stats in row.items():
                        csv_rows.append(dict(region=name,angle=angle,mesh=role,**stats))
                    visible = bool(row["candidate"]["samples"])
                else:
                    visible = diffs["candidate"].masks(bounds)[0].any()
                if visible:
                    records[name]["images"].extend(images)
            print("Rendered", "detail" if prefix else "full", angle, "degrees", flush=True)
            del views, diffs
    for record in records.values():
        for role in meshes:
            if role != "reference":
                record[role] = summarize([v[role] for v in record["per_view"].values()])
        record["samples"] = record["candidate"]["samples"]
    rows_to_csv(csv_rows, a.output/"measurements.csv")
    output.update(regions=records, depth_range=a.depth_range, lighting_positions=list(LIGHTS),
                  crop=plan.get("crop"), smooth_override=a.smooth)
    if a.run:
        data = a.run / "result.json"
        output["assistant"] = dict(run=str(a.run.resolve()), round=a.round)
        if data.is_file() and a.round is None:
            data = read(data)
            output["assistant"].update({k:data.get(k) for k in ("rounds","accepted","score","error")})


def pose(a, plan, meshes, output):
    base, *poses = meshes
    regions = region_defs(plan)
    mid = base.xyz[base.edges].mean(axis=1)
    masks = {n:inside(mid,b) for n,b in regions.items()}
    records = {name:dict(images=[],observed_frames=[],unobserved_frames=[],per_frame={}) for name in regions}
    rows = []
    bounds = np.array([m.meta["work_bounds"] for m in meshes])
    frame_bounds = [bounds[:,0].min(0),bounds[:,1].max(0)]
    base_bones = base.bones
    for m in poses:
        index = m.meta["frame"]
        change, values = strain(base,m)
        animated = any(name in m.bones and not np.allclose(mat,m.bones[name],atol=1e-6,rtol=1e-6)
                       for name,mat in base_bones.items())
        for name, mask in masks.items():
            sample = change[mask]
            # 단순한 오브젝트 이동만으로 해당 부위가 검증됐다고 표시하지 않는다.
            local = bool(len(sample) and np.max(np.abs(sample))>1e-3)
            stat = dict(edges=int(mask.sum()), bones_moved=animated, local_change=local,
                        low_p05_pct=float(np.percentile(sample,5)) if len(sample) else None,
                        high_p95_pct=float(np.percentile(sample,95)) if len(sample) else None,
                        abs_max_pct=float(np.abs(sample).max()) if len(sample) else None)
            records[name]["per_frame"][str(index)] = stat
            key = "observed_frames" if animated and local else "unobserved_frames"
            records[name][key].append(index)
            rows.append(dict(region=name, frame=index, **stat))
        for angle in a.angles:
            cam = Camera(frame_bounds,angle,a.size)
            rest, active = View(cam,base), View(cam,m,values)
            path = f"pose_{index}_{angle:03}.png"
            sheet([[rest.shade(),active.shade(),active.wire(),heat(active.values,active.mask,35,True)]],
                  [f"Rest · {base.meta['frame']}",f"Pose · {index}","Posed wireframe","Edge length change"],
                  f"Pose review   /   {angle:03}°",
                  "Blue = compression · Red = stretch   /   Range ±35%   /   Inspect the highlighted areas.",
                  a.output/path)
            for name,bounds in regions.items():
                if (rest.mask & inside(rest.xyz,bounds)).any():
                    records[name]["images"].append(path)
        print("Pose frame", index, "· Deform bones moved", animated)
    rows_to_csv(rows, a.output/"measurements.csv")
    output.update(regions=records, frames=a.frames, audits={m.meta["frame"]:m.meta["audit"] for m in meshes})


def main(action, args, background):
    a = arguments(action,args)
    frame = read(a.prepared/"frame.json")
    ref = a.prepared/"high.ply"
    if sha(ref)!=frame["ply_sha256"]:
        raise ValueError("Reference and work frame differ.")
    plan = read_design(a.design, frame)
    output = dict(schema=1,kind=action,scope=plan["scope"],design_sha256=sha(a.design),
                  ply_sha256=frame["ply_sha256"],angles=a.angles,size=a.size,pose_required=plan["pose_required"],
                  scale=frame["scale"], unit_scale=frame["unit_scale"])
    if studies := research_notes(plan):
        output["research"] = studies
    a.output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(dir=a.output, prefix="capture-") as temp:
        folder = Path(temp).resolve()
        if action == "preview":
            from preview import preview
            reference = capture(a,background,folder,"reference",ref,work=True)[0]
            preview(a,frame,plan,reference,output)
        elif action == "compare":
            meshes = {"reference":capture(a,background,folder,"reference",ref,work=True)[0]}
            if a.baseline:
                meshes["baseline"] = capture(a,background,folder,"baseline",a.baseline,a.baseline_object,a.baseline_work)[0]
            meshes["candidate"] = capture(a,background,folder,"candidate",a.candidate,a.object,a.work)[0]
            output["meshes"] = {k:m.meta for k,m in meshes.items()}
            compare(a,frame,plan,meshes,output)
        else:
            meshes = capture(a,background,folder,"candidate",a.candidate,a.object,frames=a.frames)
            output["meshes"] = {"candidate":meshes[0].meta}
            pose(a,plan,meshes,output)
        entries = list(folder.iterdir())
        if folder.parent != a.output.resolve() or any(p.suffix!=".npz" for p in entries):
            raise RuntimeError("Check the temporary capture path.")
    if output["design_sha256"] != sha(a.design):
        raise ValueError("The design changed during inspection.")
    report = a.output/"report.json"
    write(report,output)
    from report import html_report
    html_report(report)
    if action=="compare":
        write(a.output/"review.json",review_form(output,report))
    print("Review output",report)
    return 0
