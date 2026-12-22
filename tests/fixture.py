"""변형 검사 전용으로 단순한 두 뼈와 원통을 새 파일에 만든다."""
from pathlib import Path
from math import cos, sin, tau
import bpy
import sys

out = Path(sys.argv[-1]).resolve()
assert bpy.app.background and not bpy.data.filepath and not out.exists() and out.parent.is_dir()
verts, faces = [], []
for k in range(13):
    for i in range(16):
        verts.append((.33*cos(i*tau/16),.33*sin(i*tau/16),k/4-1.5))
        if k<12:
            idx, j = k*16+i, k*16+(i+1)%16
            faces.append((idx,j,j+16,idx+16))
data=bpy.data.meshes.new("동작 검사")
data.from_pydata(verts,[],faces)
data.update()
for p in data.polygons:
    p.use_smooth=True
obj=bpy.data.objects.new("진단 원통",data)
bpy.context.collection.objects.link(obj)
arm=bpy.data.armatures.new("관절")
rig=bpy.data.objects.new("관절",arm)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
lower=arm.edit_bones.new("아래")
lower.head=(0,0,-1.5)
lower.tail=(0,0,0)
upper=arm.edit_bones.new("위")
upper.head=(0,0,0)
upper.tail=(0,0,1.5)
upper.parent=lower
upper.use_connect=True
bpy.ops.object.mode_set(mode="OBJECT")
a=obj.vertex_groups.new(name="아래")
b=obj.vertex_groups.new(name="위")
for i,v in enumerate(verts):
    w=min(1.,max(0.,v[2]+.5))
    a.add([i],1-w,"REPLACE")
    b.add([i],w,"REPLACE")
obj.modifiers.new("검사용 리그","ARMATURE").object=rig
bone=rig.pose.bones["위"]
bone.rotation_mode="XYZ"
for t,val in [(1,0),(5,0),(10,.9)]:
    bone.rotation_euler.z=val
    bone.keyframe_insert("rotation_euler",frame=t)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out),check_existing=False)
