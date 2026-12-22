"""Blender 공식 라이브러리의 성인 현실 비례 바디 하나만 독립 세션에서 읽는다."""
import bpy
from pathlib import Path
import sys
from collections import Counter
import json
import numpy as np
from mathutils import Matrix

HERE=Path(__file__).resolve().parent
LIB=HERE/"human_base_meshes_bundle.blend"
NAME="GEO-body_female_realistic"
sys.path.insert(0,str(HERE.parent/"body-retopology/scripts"))
sys.dont_write_bytecode=True
from checks import counts, array, triangles

def load():
    assert bpy.app.background and "--factory-startup" in sys.argv and not bpy.data.filepath
    for obj in list(bpy.context.scene.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    with bpy.data.libraries.load(str(LIB),link=False) as (src,dst):
        assert NAME in src.objects
        dst.objects=[NAME]
    obj=dst.objects[0]
    print("객체",obj.name,obj.matrix_world[:],"부모",obj.parent,"그룹 수",len(obj.vertex_groups))
    print("키",list(obj.data.shape_keys.key_blocks.keys())[:12] if obj.data.shape_keys else None)
    bpy.context.collection.objects.link(obj)
    obj.parent=None
    obj.hide_viewport=False
    obj.hide_set(False)
    if obj.animation_data:
        obj.animation_data_clear()
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    for m in obj.modifiers:
        print("모디파이어",m.type,getattr(m,"levels",0),getattr(m,"total_levels",0))
        if m.type=="MULTIRES":
            m.levels=min(2,m.total_levels)
            m.render_levels=m.levels
            m.show_viewport=True
    obj.matrix_world=Matrix.Identity(4)
    bpy.context.view_layer.update()
    return obj


def data(o):
    deps=bpy.context.evaluated_depsgraph_get()
    ev=o.evaluated_get(deps)
    me=ev.to_mesh()
    try:
        v=array(me.vertices,"co",3,np.float32).astype(float)*1000.
        n=array(me.vertex_normals,"vector",3,np.float32).astype(float)
        t=triangles(me)
        print("원본",counts(o.data),"표면",counts(me))
        print("범위",v.min(0),v.max(0))
        return v,n,t
    finally:
        ev.to_mesh_clear()


if __name__=="__main__":
    o=load()
    v,n,t=data(o)
    raw=array(o.data.vertices,"co",3,np.float32)*1000.
    print("그룹",[g.name for g in o.vertex_groups][:25])
    print("상대 위치",raw.min(0),raw.max(0))
    np.savez(HERE/"realistic.npz",v=v,n=n,t=t,raw=raw)
    for z in range(int(v[:,2].max()//25*25),30,-25):
        p=v[(np.abs(v[:,2]-z)<3)&(v[:,0]>0)]
        if not len(p):continue
        p=p[p[:,0].argsort()]
        runs=np.split(p,np.flatnonzero(np.diff(p[:,0])>22)+1)
        print(z," ".join(str(np.rint(np.r_[q[:,:2].min(0),q[:,:2].max(0)]).astype(int).tolist()) for q in runs if len(q)>1))
