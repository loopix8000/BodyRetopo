"""공식 원본의 메시를 유지하고 도판마다 독립적인 베지어 곡선과 카메라를 둔다."""
from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import *
from extract import load,data
from checks import counts, array
from notes import TEXT, NAMES
from body import digest

dest=ROOT/"atlas-en.blend"
source=ROOT/"human_base_meshes_bundle.blend"
original=digest(source)
assert not dest.exists() and dest.parent.is_dir()
curves=json.loads(VECTORS.read_text(encoding="utf8"))
obj=load()
obj.name="Blender · Body Female - Realistic"
obj.show_wire=False
obj.show_all_edges=False
obj.display_type='SOLID'
obj["Source"]="Blender Studio & community · Human Base Meshes v1.4.1 · Body Female - Realistic · Dan Ulrich · CC0"
obj["Viewing"]="Switch scenes to inspect the camera and Bézier curves for each region. The original mesh connectivity is preserved."
obj["Modeling notes"]="The curves suggest surface directions. Muscle boundaries and edge placement vary with the character."
me=obj.data
def proof(mesh):
    return [array(mesh.vertices,"co",3,np.float32),array(mesh.edges,"vertices",2),
            array(mesh.loops,"vertex_index",1),array(mesh.polygons,"loop_start",1)]
before=proof(me)
v,n,t=data(obj)
with np.load(ROOT/"realistic.npz") as src:
    assert np.array_equal(v,src["v"]) and np.array_equal(t,src["t"])
tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)


def material(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1.0)
    m.roughness=.8
    return m


body=material("Surface · Blue gray",(.32,.45,.5))
colors=[material("01 · Vermilion",(.61,.074,.038)),material("02 · Teal",(.005,.275,.214)),
        material("03 · Ochre",(.67,.29,.03))]
me.materials.clear()
me.materials.append(body)
me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),dtype=bool))
me.update()
obj.select_set(False)
initial=bpy.context.scene
collection=obj.users_collection[0]
collection.name="Reference body"
maxdev=0
count=0
curves_by_scene={}
for i in range(2,20):
    title=TEXT[i][0]
    sj=initial if i==2 else bpy.data.scenes.new(f"{i-1:02} · {title}")
    sj.name=f"{i-1:02} · {title}"
    if i!=2:
        sj.collection.children.link(collection)
    sj.render.engine="BLENDER_WORKBENCH"
    sj.render.resolution_x=sj.render.resolution_y=1440
    sj.render.resolution_percentage=100
    sj.unit_settings.system="METRIC"
    sj.display.shading.color_type="MATERIAL"
    sj.display.shading.light='STUDIO'
    sj.display.shading.show_cavity=False
    sj.display.shading.show_object_outline=False
    sj.display.shading.show_specular_highlight=True
    sj.world=initial.world
    if sj.world:
        sj.world.color=(.72,.72,.70)
    group=bpy.data.collections.new(sj.name+" · Surface curves")
    sj.collection.children.link(group)
    at,size,rot=matrix(i)
    cam=bpy.data.cameras.new(sj.name+" · Orthographic")
    cam.type="ORTHO"
    cam.ortho_scale=size*.001
    cam.clip_start=.01
    cam.clip_end=10
    co=bpy.data.objects.new(cam.name,cam)
    sj.collection.objects.link(co)
    M=Matrix((rot.T@np.diag([1,-1,1])).tolist()).to_4x4()
    M.translation=Vector((at*.001+rot[2]*2.75).tolist())
    co.matrix_world=M
    sj.camera=co
    curves_by_scene[sj.name]=[]
    for k,entry in enumerate(curves[str(i)]):
        for j,path in enumerate(entry["paths"]):
            name=f"{i-1:02}.{k+1} · {NAMES[i][k]} · {j+1}"
            curve=bpy.data.curves.new(name,"CURVE")
            curve.dimensions="3D"
            curve.resolution_u=4
            curve.bevel_depth=float(np.clip(size*.0021,.42,1.8))*.001
            curve.bevel_resolution=3
            curve.use_fill_caps=True
            sp=curve.splines.new('BEZIER')
            points=path["world"]
            keep=list(range(0,len(points)-1,3 if i!=2 else 1))+[len(points)-1]
            sp.bezier_points.add(len(keep)-1)
            for bp,index in zip(sp.bezier_points,keep):
                p=Vector(points[index])
                hit,normal,face,dist=tree.find_nearest(p)
                assert face is not None
                maxdev=max(maxdev,dist)
                bp.co=(hit+normal*.12)*.001
                bp.handle_left_type=bp.handle_right_type='AUTO'
            curve.materials.append(colors[k])
            mark=bpy.data.objects.new(name,curve)
            mark["Landmark"]=NAMES[i][k]
            mark["Plate"]=i-1
            group.objects.link(mark)
            curves_by_scene[sj.name].append(mark.name)
            count+=1
    assert len(curves_by_scene[sj.name])>=3
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type="SOLID"
            sp.shading.color_type="MATERIAL"
            sp.shading.light="STUDIO"
            sp.shading.show_cavity=False
            sp.shading.show_object_outline=False
            sp.overlay.show_overlays=False
            sp.overlay.show_wireframes=False
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=9
            sp.region_3d.view_distance=2.4
            sp.region_3d.view_location=(0,0,.92)
            sp.camera=initial.camera
            sp.use_local_camera=False
bpy.context.preferences.filepaths.save_version=0
assert len(bpy.data.scenes)==18 and maxdev<.04
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,check_existing=False)
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=True,use_scripts=False)
restored=bpy.data.objects["Blender · Body Female - Realistic"]
assert all(np.array_equal(x,y) for x,y in zip(before,proof(restored.data)))
assert len(bpy.data.scenes)==18
for scene in bpy.data.scenes:
    assert scene.camera and scene.camera.type=="CAMERA"
    assert [o.name for o in scene.objects if o.type=="MESH"]==[restored.name]
    assert set(o.name for o in scene.objects if o.type=="CURVE")==set(curves_by_scene[scene.name])
assert digest(source)==original
for k in (4,7,11,16):
    scene=bpy.data.scenes[f"{k:02} · {TEXT[k+1][0]}"]
    scene.render.resolution_x=560
    scene.render.resolution_y=560
    scene.render.filepath=str(ROOT/f"scene-{k}.png")
    bpy.ops.render.render(write_still=True,scene=scene.name)
report=dict(scenes=18,curve_objects=count,geometry_equal=True,base=counts(restored.data),
            input_sha256=original,output_sha256=digest(dest),max_source_deviation_mm=maxdev,display_lift_mm=.12)
print("재개방 확인",report)
(ROOT/"book-check.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
