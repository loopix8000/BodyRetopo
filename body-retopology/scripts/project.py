"""Project paths onto a working copy of the reference surface."""
from pathlib import Path
import argparse
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from body import frame_at, open_source, select_mesh
from capture import edge_roles
from checks import array


def source(a):
    open_source(a.source)
    if a.object and bpy.context.scene.objects.get(a.object) and bpy.context.scene.objects[a.object].type=="CURVE":
        obj = bpy.context.scene.objects[a.object]
    elif not a.object and len([x for x in bpy.context.scene.objects if x.type in ("MESH","CURVE")])==1:
        obj = next(x for x in bpy.context.scene.objects if x.type in ("MESH","CURVE"))
    else:
        obj = select_mesh(a.object)
    if obj.type=="CURVE":
        # 별도 세션에서 커브의 중심 경로만 평가한다.
        obj.data.bevel_depth=0
        obj.data.bevel_object=None
        obj.data.extrude=0
        obj.data.dimensions="3D"
        bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    ev=obj.evaluated_get(graph)
    mesh=ev.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
    try:
        if mesh is None or not mesh.edges:
            raise ValueError("The sample must contain edges or curves.")
        coord = array(mesh.vertices,"co",3,np.float32).astype(float)
        normal = array(mesh.vertex_normals,"vector",3,np.float32).astype(float)
        edges = array(mesh.edges,"vertices",2)
        transform=np.asarray(ev.matrix_world)
        if not a.work:
            transform=np.asarray(frame_at(a.prepared)["world_to_work"]) @ transform
        coord=coord@transform[:3,:3].T+transform[:3,3]
        normal=normal@np.linalg.inv(transform[:3,:3])
        normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)
        if not mesh.polygons:
            normal=np.zeros_like(coord)
        if a.mode=="selected":
            chosen = array(mesh.edges,"select",1,bool).ravel()
            label="Selected edges"
        elif a.mode=="all":
            chosen = np.ones(len(edges),bool)
            label="All edges"
        else:
            chosen,fields=edge_roles(mesh,a.edge)
            label=" · ".join(fields) if fields else "Marked paths"
            if not chosen.any() and a.mode=="auto" and not a.edge:
                chosen=np.ones(len(edges),bool)
                label="All edges" if mesh.polygons else "Wire paths"
        if not chosen.any():
            raise ValueError("The sample selection is empty. Check selection and edge attributes.")
        if int(chosen.sum()) > 60000:
            raise ValueError("Use a selection or attribute to limit the sample to 60,000 edges.")
        used,compact=np.unique(edges[chosen].ravel(),return_inverse=True)
        with a.output.open("xb") as fp:
            np.savez(fp,p=coord[used],n=normal[used],edges=compact.reshape(-1,2),vertex_ids=used,
                     bounds=np.array([coord.min(0),coord.max(0)]),annotation=label,object=obj.name,
                     surface=bool(mesh.polygons))
        print("Sample",obj.name,label,int(chosen.sum()),"edges")
    finally:
        ev.to_mesh_clear()


def snap(tree, points, normals, spacing):
    coords,nrm,delta,agreement=[],[],[],[]
    for p,d in zip(points,normals):
        point=Vector(p)
        q,n,face,dist=tree.find_nearest(point)
        if face is None:
            raise ValueError("No nearby reference surface found.")
        known=Vector(d)
        if known.length>.5:
            # 겨드랑이와 두 다리 사이 등 가까운 반대 면으로 붙는 경우를 줄인다.
            known.normalize()
            best=dist + spacing*.8*(1-max(-1.,min(1.,n.dot(known))))
            for direction in (known,-known):
                hit,hn,idx,ds=tree.ray_cast(point,direction,dist+1.6*spacing)
                if idx is None:
                    continue
                cost=ds+spacing*.8*(1-max(-1.,min(1.,hn.dot(known))))
                if cost<best:
                    best,q,n,dist=cost,hit,hn,ds
            agreement.append(n.dot(known))
        else:
            agreement.append(1.)
        coords.append(tuple(q))
        nrm.append(tuple(n))
        delta.append(dist)
    return np.asarray(coords),np.asarray(nrm),np.asarray(delta),np.asarray(agreement)


def project(a):
    open_source(a.prepared/"high.ply")
    obj=select_mesh(None)
    if not np.allclose(np.asarray(obj.matrix_world),np.eye(4)):
        raise ValueError("Check the work frame of the reference.")
    tree=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())
    with np.load(a.source,allow_pickle=False) as data:
        points=data["p"]
        normal=data["n"]
        edges=data["edges"]
        spacing=float(data["spacing"])
        count=int(data["sample_count"])
    initial,nrm,dist,alignment=snap(tree,points,normal,spacing)
    result=initial.copy()
    if count and len(edges):
        # 샘플에서 연결된 점끼리 투영 변위를 일부 공유한다. 원래 형상과 분기 위치가 기준이다.
        i,j=np.vstack([edges,edges[:,::-1]]).T
        mass=np.maximum(np.bincount(i,minlength=count),1)[:,None]
        for _ in range(4):
            move=result[:count]-points[:count]
            avg=np.column_stack([np.bincount(i,move[j,k],minlength=count) for k in range(3)])/mass
            step=(.4*avg+.6*(initial[:count]-points[:count]))-move
            step-=np.sum(step*nrm[:count],axis=1,keepdims=True)*nrm[:count]
            step*=np.minimum(1.,spacing*.25/np.maximum(np.linalg.norm(step,axis=1,keepdims=True),1e-12))
            result[:count],nrm[:count],_,dots=snap(tree,result[:count]+step,normal[:count],spacing)
            alignment[:count]=np.minimum(alignment[:count],dots)
    with a.output.open("xb") as fp:
        np.savez(fp,projected=result,shift=np.linalg.norm(result-points,axis=1),
                 dot=alignment,nearest_distance=dist)
    print("Projected",len(result),"unique points")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("source","project"))
    parser.add_argument("prepared",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--mode",default="auto")
    parser.add_argument("--object")
    parser.add_argument("--edge")
    parser.add_argument("--work",action="store_true")
    arg=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not bpy.app.background or "--factory-startup" not in sys.argv or bpy.data.filepath:
        raise RuntimeError("Run in an isolated Blender session.")
    (source if arg.action=="source" else project)(arg)
