"""화면에서 짚은 제어점을 해당 카메라의 3D 표면까지 추적하고 가려지는 구간을 검사한다."""
import bpy, sys, json, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from layout import *
from landmarks import lines
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def smooth(points):
    pts=np.array(points,dtype=float)
    out=[]
    for j,(b,c) in enumerate(zip(pts,pts[1:])):
        a=pts[j-1] if j else 2*b-c
        d=pts[j+2] if j+2<len(pts) else 2*c-b
        s=np.linspace(0,1,max(4,int(np.linalg.norm(c-b)/2)),endpoint=False)[:,None]
        out.extend(b+.5*s*((c-a)+s*((2*a-5*b+4*c-d)+s*(3*b-a-3*c+d))))
    return np.vstack((out,pts[-1]))


def trace(i,tree):
    center,size,mat=matrix(i)
    toward=mat[2]
    groups=[]
    for k,group in enumerate(lines[i],1):
        point,*paths=group
        strokes=[]
        for j,control in enumerate(paths):
            polygon=smooth(control)
            hits=[]
            for xy in polygon:
                origin=center+((xy-500)*size/1000)@mat[:2]+toward*2700
                pos,normal,index,depth=tree.ray_cast(Vector(origin),Vector(-toward))
                if index is None:
                    hits.append([np.nan]*3)
                else:
                    hits.append(list(pos))
            hits=np.asarray(hits)
            misses=~np.isfinite(hits[:,0])
            d=np.linalg.norm(np.diff(hits,axis=0),axis=1)
            jumps=np.flatnonzero(d>size*.028)
            if misses.any() or len(jumps):
                print("보정 필요",i,k,j,"누락",int(misses.sum()),"중심",
                      np.rint(polygon[misses].mean(0)).tolist() if misses.any() else "-",
                      "깊이 급변",np.rint(polygon[jumps[:4]]).tolist(),flush=True)
            if misses.all():
                raise ValueError("해당 경로가 표면 밖입니다.")
            # 겹친 면을 가로지르지 않도록 가시 구간별로 분리한다.
            pieces=np.split(np.arange(len(hits)),np.unique(np.r_[jumps+1,np.flatnonzero(np.diff(misses))+1]))
            for ix in pieces:
                if len(ix)<3 or misses[ix[0]]:
                    continue
                p3=hits[ix]
                p2=(p3-center)@mat.T
                p2=p2[:,:2]/size*1000+500
                assert np.max(np.abs(p2-polygon[ix]))<.05
                strokes.append(dict(screen=p2.round(4).tolist(),world=p3.round(5).tolist()))
        groups.append(dict(label=list(point),paths=strokes))
    return groups


if __name__=="__main__":
    data=np.load(ROOT/"realistic.npz")
    tree=BVHTree.FromPolygons(data["v"].tolist(),data["t"].tolist(),all_triangles=True)
    curves={i:trace(i,tree) for i in range(2,20)}
    VECTORS.write_text(json.dumps(curves,ensure_ascii=False,allow_nan=False),encoding="utf8")
    print("표면 경로",sum(len(item["paths"]) for group in curves.values() for item in group))
