"""Propose 3D paths from shape or fit an artist sample. The output contains guides without faces."""
import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import ImageDraw

from design import box, read, sha, vector, write
from features import suggest
from raster import Camera, View, sheet
from sample import get_sample, assess_fit, graph_stats
from visual import capture

TYPES = {"artist":("Sample","#ffc363"),"ring":("Section loop","#69dec8"),
         "silhouette":("Profile","#b0b5ff"),"ridge":("Ridge","#ffc073"),"valley":("Valley","#ff8eaa")}


def options(args):
    p=argparse.ArgumentParser(prog="retopo.py suggest",description=__doc__)
    entry=p.add_mutually_exclusive_group(required=True)
    entry.add_argument("--prepared",type=Path,help="Reference and work frame from prepare")
    entry.add_argument("--input",type=Path,help="Reference file in Blender coordinates, facing -Y with +Z up")
    p.add_argument("--object",help="Reference mesh name")
    p.add_argument("--output",required=True,type=Path,help="New output directory")
    p.add_argument("--sample",type=Path,help="Artist sample in a Blender file, OBJ or 3D path JSON")
    p.add_argument("--sample-object",help="Sample mesh or curve name")
    p.add_argument("--sample-mode",choices=["auto","marked","all","selected"],default="auto",
                   help="Prefer a marked attribute, use marked edges only, use all edges, or use the saved selection")
    p.add_argument("--sample-edge",help="Boolean EDGE attribute in the sample")
    p.add_argument("--sample-work",action="store_true",help="Sample mesh already uses work coordinates")
    p.add_argument("--sample-only",action="store_true",help="Fit only the sample and skip independent proposals")
    p.add_argument("--fit",choices=["auto","registered","bounds"],default="auto",help="Sample alignment method")
    p.add_argument("--landmarks",type=Path,help="JSON of source and target landmarks in work coordinates")
    size=p.add_mutually_exclusive_group()
    size.add_argument("--faces",type=int,help="Full-body face budget for estimating spacing")
    size.add_argument("--spacing",type=float,help="Analysis spacing in work units (default 10)")
    p.add_argument("--limit",type=int,default=28,help="Maximum number of new shape proposals")
    p.add_argument("--bounds",type=float,nargs=6,help="Minimum XYZ followed by maximum XYZ in work coordinates")
    p.add_argument("--axis",type=float,nargs=3,default=[0,0,1],help="Section axis along the torso or limb")
    p.add_argument("--size",default=760,type=int,help="Long side of each panel in pixels")
    p.add_argument("--angles",default="0,45,90,135,180,225,270,315",help="Comma-separated angles in degrees")
    a=p.parse_args(args)
    a.angles=list(dict.fromkeys(int(x)%360 for x in a.angles.split(",")))
    if not 1<=len(a.angles)<=36 or not 256<=a.size<=2048 or not 1<=a.limit<=160:
        p.error("Use 1 to 36 views, 256 to 2048 pixels and a proposal limit of 1 to 160.")
    if not a.sample and (a.sample_only or a.landmarks or a.sample_edge or a.sample_object
                         or a.sample_work or a.sample_mode!="auto" or a.fit!="auto"):
        p.error("Sample options require --sample.")
    if a.sample_edge and a.sample_mode not in ("auto","marked"):
        p.error("Use an edge attribute with the auto or marked sample mode.")
    if a.sample and a.sample.suffix.lower()==".json" and (a.sample_object or a.sample_edge
        or a.sample_mode!="auto" or a.sample_work):
        p.error("Path JSON already uses work coordinates. Omit mesh selection options.")
    if not vector(a.axis) or np.linalg.norm(a.axis)<1e-10:
        p.error("Supply a nonzero section axis.")
    if a.bounds:
        a.bounds=[a.bounds[:3],a.bounds[3:]]
        box(a.bounds,"Search bounds")
    if a.object and not a.input:
        p.error("Omit --object for a prepared reference.")
    if a.faces is not None and a.faces<1:
        p.error("Face budget must be positive.")
    return a


def get_spacing(mesh,a):
    if a.faces:
        area=0
        for i in range(0,len(mesh.tri),180000):
            x,y,z=mesh.xyz[mesh.tri[i:i+180000]].transpose(1,0,2)
            area+=np.linalg.norm(np.cross(y-x,z-x),axis=1).sum(dtype=float)*.5
        value=math.sqrt(area/a.faces)
    else:
        value=a.spacing if a.spacing is not None else 10.
    if not math.isfinite(value) or not 1<=value<=240:
        raise ValueError("The reference spans 1,000 work units along its longest axis. Set spacing between 1 and 240.")
    return value


def adapt(a,background,temp,frame,spacing,automatic):
    base=np.empty((0,3))
    norm=np.empty((0,3))
    edges=np.empty((0,2),dtype=int)
    paths,meta=[],None
    if a.sample:
        base,norm,edges,paths,meta=get_sample(a,background,temp,frame["work_bounds"])
    if not paths and not automatic:
        raise ValueError("No continuous paths found. Try different bounds, axis or spacing.")
    coords=np.vstack([base]+[np.asarray(row["points"]) for row in automatic])
    normal=np.zeros_like(coords)
    normal[:len(base)]=norm
    proposal=temp/"proposal.npz"
    converted=temp/"mapped.npz"
    np.savez(proposal,p=coords,n=normal,sample_count=len(base),edges=edges,spacing=spacing)
    if background("project.py","project",a.prepared.resolve(),proposal,converted):
        raise RuntimeError("Could not fit the paths to the reference.")
    with np.load(converted,allow_pickle=False) as data:
        pts,shift,dot=[data[k] for k in ("projected","shift","dot")]
    n=len(base)
    guides=[]
    if meta:
        diagnostics=assess_fit(base,pts[:n],edges,shift[:n],dot[:n],spacing)
        meta["fit_check"]=diagnostics
        warnings=set(diagnostics["suspect_vertices"])
        for i,g in enumerate(paths,1):
            ids=g["indices"]
            guides.append(dict(name=f"A{i:03}",kind="artist",reason="Artist sample",
                               source_name=g.get("source_name",""),indices=ids,closed=g["closed"],
                               points=pts[ids].round(6).tolist(),review=bool(warnings.intersection(ids))))
        meta["graph_after"]=graph_stats(rebuild_edges(guides))
        if meta["graph_after"]!=meta["graph"]:
            raise ValueError("A sample branch or path was lost during fitting.")
    for g in automatic:
        k=n+len(g["points"])
        p=pts[n:k]
        if len(np.unique(p.round(6),axis=0))==len(p):
            guides.append(dict(g,points=p.round(6).tolist(),review=bool(np.any(shift[n:k]>spacing*.65))))
        n=k
    if not guides:
        raise ValueError("No distinct surface paths found.")
    return guides,meta


def rebuild_edges(guides):
    pairs=set()
    for guide in guides:
        ids=guide["indices"]
        for a,b in zip(ids,ids[1:]+(ids[:1] if guide["closed"] else [])):
            pairs.add(tuple(sorted((a,b))))
    return np.asarray(sorted(pairs),dtype=int)


def export_wire(path,guides,frame):
    # 공통 정점은 한 번만 기록한다. Blender 기본 OBJ 축으로 복원한다.
    inv=np.linalg.inv(np.array(frame["world_to_work"]))
    lookup,lists={},[]
    with path.open("x",encoding="utf8") as f:
        f.write("# Body Retopology · Proposed 3D paths · No faces\n")
        for g in guides:
            ids=[]
            for i,p in enumerate(g["points"]):
                identity=("artist",g["indices"][i]) if g["kind"]=="artist" else (g["name"],i)
                if identity not in lookup:
                    lookup[identity]=len(lookup)+1
                    x,y,z=(inv @ [*p,1])[:3]
                    f.write(f"v {x:.10f} {z:.10f} {-y:.10f}\n")
                ids.append(lookup[identity])
            lists.append((g["name"],ids+ids[:1] if g["closed"] else ids))
        for name,ids in lists:
            f.write("g "+name+"\n")
            f.write("l "+" ".join(map(str,ids))+"\n")


def draw_suggestions(view,guides,kinds):
    image=view.shade()
    for g in guides:
        if g["kind"] not in kinds:
            continue
        p=np.asarray(g["points"])
        if g["closed"]:
            p=np.vstack([p,p[0]])
        xy=view.cam.project(p)
        tint="#ff5959" if g["review"] else TYPES[g["kind"]][1]
        view.draw_segments(image,np.stack([xy[:-1],xy[1:]],axis=1),tint,2)
    return image


def display(mesh,bounds,result,a):
    guides=result["guides"]
    groups=[]
    if a.sample:
        groups.append(("Fitted sample",["artist"]))
    if not a.sample_only:
        groups.extend([("Loops and profiles",["ring","silhouette"]),("Ridges and valleys",["ridge","valley"])])
    title="Edge flow from a sample" if a.sample else "Edge flow from shape"
    legend=("Gold = sample    " if a.sample else "")+("Mint = loops · Violet = profiles · Orange = ridges · Pink = valleys    " if not a.sample_only else "")
    for angle in a.angles:
        cam=Camera(bounds,angle,a.size)
        view=View(cam,mesh)
        panels=[view.shade()]+[draw_suggestions(view,guides,kinds) for _,kinds in groups]+[view.shade(.7)]
        out=a.output/f"suggest_{angle:03}.png"
        sheet([panels],["Reference"]+[name for name,_ in groups]+["Opposite light"],
              f"{title}   /   {angle:03}°",legend+"Red = check fit",out)
        result["images"].append(out.name)


def main(args,background):
    a=options(args)
    a.output.mkdir(parents=True,exist_ok=False)
    if a.input:
        a.prepared=a.output/"source"
        params=["prepare",a.input.resolve(),"--output",a.prepared.resolve(),"--report",(a.output/"input.json").resolve()]
        if a.object:
            params+=["--object",a.object]
        if background("body.py",*params):
            raise RuntimeError("Could not prepare the working reference.")
    frame=read(a.prepared/"frame.json")
    src=a.prepared/"high.ply"
    if sha(src)!=frame["ply_sha256"]:
        raise ValueError("The prepared reference has changed.")
    bounds=a.bounds or frame["work_bounds"]
    if any(b<=c or a>=d for a,b,c,d in zip(*bounds,*frame["work_bounds"])):
        raise ValueError("Bounds are outside the reference.")
    with TemporaryDirectory(dir=a.output,prefix="suggest-") as temp:
        folder=Path(temp).resolve()
        mesh=capture(a,background,folder,"reference",src,work=True)[0]
        spacing=get_spacing(mesh,a)
        auto=[] if a.sample_only else suggest(mesh,bounds,a.axis,spacing,a.limit)
        guides,meta=adapt(a,background,folder,frame,spacing,auto)
        if folder.parent!=a.output.resolve() or any(x.suffix!=".npz" for x in list(folder.iterdir())):
            raise RuntimeError("Check the temporary work directory.")
    stats={key:sum(g["kind"]==key for g in guides) for key in TYPES}
    result=dict(schema=1,kind="suggest",scope="Fit to an artist sample" if a.sample else "Analyze the reference shape",
                review_state="Pending review",ply_sha256=frame["ply_sha256"],work_bounds=frame["work_bounds"],
                bounds=bounds,spacing=spacing,axis=a.axis,angles=a.angles,stats=stats,sample=meta,
                guides=guides,images=[])
    display(mesh,bounds,result,a)
    if sha(src)!=frame["ply_sha256"]:
        raise ValueError("The reference changed during analysis.")
    export_wire(a.output/"guides.obj",guides,frame)
    write(a.output/"report.json",result)
    from report import html_report
    html_report(a.output/"report.json")
    print("Proposed paths",stats,"· Review images",a.output/"index.html")
    if meta:
        print("Sample graph",meta["graph_after"],"· Check placement for",len(meta["fit_check"]["suspect_vertices"]),"points")
    return 0


def adopt(args):
    p=argparse.ArgumentParser(prog="retopo.py adopt",description="Copy selected paths to one region of a new design.")
    p.add_argument("--design",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--region",required=True)
    p.add_argument("--ids",nargs="+",required=True,help="Names of the paths you reviewed")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(args)
    plan,r=read(a.design),read(a.report)
    if r.get("kind")!="suggest" or plan.get("ply_sha256")!=r.get("ply_sha256"):
        raise ValueError("Use proposals generated for the same reference.")
    region=[g for g in plan["regions"] if g["name"]==a.region]
    if len(region)!=1:
        raise ValueError("Specify exactly one region.")
    lookup={g["name"]:g for g in r["guides"]}
    existing={g["name"] for item in plan["regions"] for g in item.get("guides",[])}
    for key in a.ids:
        if key in existing or key not in lookup:
            raise ValueError("Path is missing or already in the design. "+key)
        g=lookup[key]
        if len(set(map(tuple,g["points"])))!=len(g["points"]):
            raise ValueError("Overlapping sample points. Inspect path "+key)
        if g["review"]:
            print("Review the fitted positions for",key)
        region[0].setdefault("guides",[]).append({k:g[k] for k in ("name","points","closed","kind","review")})
        existing.add(key)
    write(a.output,plan)
    print("New design",a.output,"· Adopted",len(a.ids),"paths")
    return 0
