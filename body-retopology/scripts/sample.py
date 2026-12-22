"""Read an artist sample and align its path graph to the target."""
from collections import Counter
from pathlib import Path
import numpy as np

from design import read, sha, vector, box
from features import length
from raster import unit


def graph_stats(edges):
    adj={}
    for a,b in edges.tolist():
        adj.setdefault(a,set()).add(b)
        adj.setdefault(b,set()).add(a)
    remaining=set(adj)
    components=0
    while remaining:
        components+=1
        todo=[remaining.pop()]
        while todo:
            more=adj[todo.pop()]&remaining
            remaining-=more
            todo.extend(more)
    degree=Counter(map(len,adj.values()))
    return dict(vertices=len(adj),edges=len(edges),components=components,
                ends=degree[1],junctions=sum(n for d,n in degree.items() if d>2))


def trace(points, edges, through=False):
    # 분기점에서 이어지는 경로와 독립적인 폐곡선을 구분한다.
    adj = {i:set() for i in range(len(points))}
    for a,b in edges.tolist():
        adj[a].add(b)
        adj[b].add(a)
    pair={}
    for v,others in adj.items():
        if len(others)==2:
            a,b=sorted(others)
            pair[(a,v)]=b
            pair[(b,v)]=a
        elif through and len(others)==4:
            mates=sorted(others)
            vec=unit(points[mates]-points[v])
            choices=[((0,1),(2,3)),((0,2),(1,3)),((0,3),(1,2))]
            links=min(choices,key=lambda c:sum(vec[i]@vec[j] for i,j in c))
            for i,j in links:
                if vec[i]@vec[j]<-.35:
                    a,b=mates[i],mates[j]
                    pair[(a,v)]=b
                    pair[(b,v)]=a
    starts=[(i,j) for i in adj for j in sorted(adj[i]) if (j,i) not in pair]
    used=set()
    for i,j in starts+[tuple(row) for row in edges.tolist()]:
        ids=[i]
        visited={i}
        while j is not None and (i,j) not in used:
            if j in visited and j!=ids[0]:
                break
            used.update(((i,j),(j,i)))
            ids.append(j)
            visited.add(j)
            if j==ids[0]:
                break
            i,j=j,pair.get((i,j))
        if len(ids)>=2:
            closed=ids[0]==ids[-1]
            yield dict(indices=ids[:-1] if closed else ids,closed=closed)
    if len(used)!=len(edges)*2:
        raise ValueError("Some sample edges could not be recovered.")


def parse_guides(doc):
    guides=doc.get("guides")
    if not isinstance(guides,list):
        guides=[g for r in doc.get("regions",[]) for g in r.get("guides",[])]
    lookup,edges,paths={ },set(),[]
    for g in guides:
        points=g["points"]
        if len(points)<2 or not all(vector(p) for p in points):
            raise ValueError("Supply a valid 3D path in the sample.")
        ids=[lookup.setdefault(tuple(p),len(lookup)) for p in points]
        closed=bool(g.get("closed") or ids[0]==ids[-1])
        if ids[0]==ids[-1]:
            ids=ids[:-1]
        if len(ids)<2+closed or len(set(ids))!=len(ids):
            raise ValueError("Check for duplicate coordinates or short loops.")
        paths.append(dict(indices=ids,closed=closed,source_name=g.get("name","")))
        for a,b in zip(ids,ids[1:]+(ids[:1] if closed else [])):
            edges.add(tuple(sorted((a,b))))
    if not edges:
        raise ValueError("Expected 3D points in guides or regions[].guides.")
    points=np.asarray(list(lookup),dtype=float)
    return points,np.zeros_like(points),np.asarray(sorted(edges),dtype=int),paths


def registration(p, norms, bounds, target, mode, landmarks, complete):
    if mode=="auto":
        mode="registered"
        if complete and bounds is not None:
            error=np.abs(np.asarray(bounds)-target).max()
            if error>np.ptp(target,axis=0).max()*.025:
                mode="bounds"
    if mode=="bounds":
        if bounds is None:
            raise ValueError("Cannot infer the scale of a partial sample. Supply landmarks or use a registered sample.")
        box(np.asarray(bounds).tolist(),"Sample bounds")
        ratio=np.ptp(target,axis=0)/np.ptp(bounds,axis=0)
        if np.any(ratio<=0):
            raise ValueError("Use registered mode for a planar sample.")
        def transform(coords):
            return (coords-bounds[0])*ratio+target[0]
        norms=unit(norms/ratio)
    else:
        def transform(coords):
            return np.asarray(coords,dtype=float)
    result=transform(p)
    if landmarks:
        rows=read(landmarks)
        if not isinstance(rows,list) or not rows or not all(vector(r.get(k)) for r in rows for k in ("source","target")):
            raise ValueError("The landmark file needs source and target point pairs.")
        base=transform(np.asarray([r["source"] for r in rows]))
        dest=np.asarray([r["target"] for r in rows])
        if len(np.unique(base,axis=0))!=len(base):
            raise ValueError("Duplicate sample landmarks.")
        d2=np.sum((result[:,None]-base)**2,axis=2)
        weight=1/np.maximum(d2,1e-12)
        result=result+weight@(dest-base)/weight.sum(1,keepdims=True)
        mode+="+landmarks"
    return result,norms,mode


def get_sample(a, background, temp, target):
    path=a.sample.resolve()
    fingerprint=sha(path)
    if path.suffix.lower()==".json":
        doc=read(path)
        pts,normals,edges,paths=parse_guides(doc)
        bounds=doc.get("work_bounds")
        surface=bounds is not None
        meta=dict(annotation="3D path JSON",vertex_ids=list(range(len(pts))))
    else:
        raw=temp/"artist.npz"
        options=["--mode",a.sample_mode]
        if a.sample_object:
            options+=["--object",a.sample_object]
        if a.sample_edge:
            options+=["--edge",a.sample_edge]
        if a.sample_work:
            options.append("--work")
        if background("project.py","source",a.prepared.resolve(),path,raw,*options):
            raise RuntimeError("Cannot read sample. Check the object and edge attribute.")
        with np.load(raw,allow_pickle=False) as source:
            pts,normals,edges,bounds=(source[k] for k in ("p","n","edges","bounds"))
            surface=bool(source["surface"])
            meta=dict(object=str(source["object"]),annotation=str(source["annotation"]),
                      vertex_ids=source["vertex_ids"].tolist())
        paths=list(trace(pts,edges,through=meta["annotation"]=="All edges"))
    if fingerprint!=sha(path):
        raise ValueError("The sample changed during import.")
    if not len(edges) or not np.isfinite(pts).all():
        raise ValueError("The sample contains no valid edges.")
    mapped,normals,method=registration(pts,normals,bounds,np.asarray(target),a.fit,a.landmarks,surface)
    if not np.isfinite(mapped).all():
        raise ValueError("Cannot transform sample coordinates.")
    meta.update(source=str(path),sha256=fingerprint,fit=method,graph=graph_stats(edges),
                landmark_count=len(read(a.landmarks)) if a.landmarks else 0)
    return mapped,normals,edges,paths,meta


def assess_fit(points, mapped, edges, shift, alignment, spacing):
    before=length(points[edges[:,1]]-points[edges[:,0]])
    after=length(mapped[edges[:,1]]-mapped[edges[:,0]])
    scale=after/np.maximum(before,1e-12)
    dot=np.sum(unit(points[edges[:,1]]-points[edges[:,0]])*
               unit(mapped[edges[:,1]]-mapped[edges[:,0]]),axis=1)
    # 아래 수치는 검토할 변을 표시하는 휴리스틱이다. 자동 통과 기준으로 쓰지 않는다.
    flagged=(scale<.45)|(scale>2.2)|(dot<.15)
    suspect=(shift>spacing*1.5)|(alignment<.25)
    suspect[edges[flagged].ravel()]=True
    return dict(shift_p95=float(np.percentile(shift,95)),shift_max=float(shift.max()),
                stretch_p05=float(np.percentile(scale,5)),stretch_p95=float(np.percentile(scale,95)),
                reversed_directions=int((dot<0).sum()),suspect_edges=int(flagged.sum()),
                collapsed_edges=int((after<spacing*1e-5).sum()),
                suspect_vertices=np.flatnonzero(suspect).tolist())
