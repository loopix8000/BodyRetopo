"""도감 카메라별로 해부학 가이드와 원본 베이스 메시의 연결을 따로 그린다."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "body-retopology/references"
ATLAS = LIB / "anatomy/Body-Surface-Atlas.blend"
sys.path.insert(0, str(ROOT / "body-retopology/scripts"))
PALETTE = ("#ffb964", "#74e3ce", "#99b5ff")


def extract(folder):
    import bpy
    from mathutils.geometry import interpolate_bezier
    from checks import array
    bpy.ops.wm.open_mainfile(filepath=str(ATLAS), load_ui=False, use_scripts=False)
    obj, = (o for o in bpy.context.scene.objects if o.type == "MESH")
    assert obj.matrix_world.is_identity
    # 3D 커브를 절단선으로 적용하거나 모디파이어를 저장하지 않는다.
    for key, mesh in (("base", obj.data), ("surface", obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)):
        mesh.calc_loop_triangles()
        np.savez(folder / key, xyz=array(mesh.vertices, "co", 3, np.float32),
                 normals=array(mesh.vertices, "normal", 3, np.float32),
                 tri=array(mesh.loop_triangles, "vertices", 3), edges=array(mesh.edges, "vertices", 2))
    data = {}
    for scene in bpy.data.scenes:
        camera = scene.camera
        paths = []
        for curve in sorted((c for c in scene.objects if c.type == "CURVE"), key=lambda c: c.name):
            pts = curve.data.splines[0].bezier_points
            path = []
            for a,b in zip(pts, pts[1:]):
                segment = interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, 9)
                path.extend([list(curve.matrix_world @ p) for p in segment[:-1]])
            path.append(list(curve.matrix_world @ pts[-1].co))
            paths.append([int(curve.name[3])-1, path])
        # 비활성 장면의 matrix_world는 평가 전 항등행렬일 수 있다.
        assert not camera.parent and not camera.constraints
        data[scene.name] = dict(camera=[list(v) for v in camera.matrix_basis],
                                size=camera.data.ortho_scale, paths=paths)
    (folder / "views.json").write_text(json.dumps(data), encoding="utf8")


def render(folder, target):
    from PIL import Image, ImageDraw
    from raster import Camera, View, font, light
    from refs import catalog
    views = json.loads((folder / "views.json").read_text(encoding="utf8"))
    def mesh(key):
        with np.load(folder / (key+".npz"), allow_pickle=False) as values:
            return SimpleNamespace(**dict(values), loops=[])
    base, surface = mesh("base"), mesh("surface")
    assert len(base.edges) == 21170 and len(surface.xyz) > len(base.xyz)
    target.mkdir(parents=True, exist_ok=True)
    for row in catalog():
        idx = row["number"]
        v = views[row["scene"]]
        # 도감의 정사영을 재사용한다. 깊이 검사에는 각 패널의 실제 표면을 사용한다.
        px = 1440
        c = Camera([[-1]*3, [1]*3], 0, px)
        transform = np.array(v["camera"], dtype="f")
        c.matrix, c.center = transform[:3,:3], transform[:3,3]
        c.w = c.h = px
        c.scale = px / v["size"]
        c.ratio = np.array([c.scale, -c.scale, 1], dtype="f")
        c.origin = np.array([(px-1)/2, (px-1)/2, 0], dtype="f")
        paper = Image.new("RGB", (1500, 920), "#161f2c")
        draw = ImageDraw.Draw(paper)
        def label(x,y,s,size,color="#fff8ea",strong=False):
            draw.text((x,y), s, font=font(size, strong), fill=color)
        label(24,12,row["scene"],32,strong=True)
        caption = row["angle"] + "    /    Blender Studio  ·  Human Base Meshes"
        label(1476-font(19).getlength(caption),22,caption,19,"#b5c6d5")
        for k,m in enumerate([surface,base]):
            x = 24+732*k
            label(x,64,["A    Surface landmarks   /   interpretation","B    Original mesh edges   /   base level"][k],
                  21,["#74e3ce","#ffb964"][k],True)
            # 클로즈업에서는 화면에 걸친 삼각형만 깊이 검사에 넘긴다.
            xy = c.project(m.xyz)[:,:2]
            pts = xy[m.tri]
            in_frame = ((pts.max(axis=1)>=0) & (pts.min(axis=1)<px)).all(1)
            view = View(c, SimpleNamespace(**{**vars(m),"tri":m.tri[in_frame]}))
            assert view.mask.any()
            val = (.28 + light(view.normal, -.5)*.80).clip(.3,1)
            rgb = val[...,None] * ([129,154,179] if not k else [105,203,191])
            rgb[~view.mask] = [34,47,64]
            image = Image.fromarray(rgb.astype("uint8"))
            if k:
                view.draw_segments(image, view.screen[m.edges], "#102535", 3 if idx!=1 else 2)
            else:
                for width in [12,7]:
                    for n,points in v["paths"]:
                        coords = c.project(np.array(points))
                        assert ((coords[:,:2]>=0) & (coords[:,:2]<px)).all(1).any(), row["scene"]
                        seg = np.stack([coords[:-1],coords[1:]],axis=1)
                        view.draw_segments(image,seg,"#14212e" if width==12 else PALETTE[n],width)
            paper.paste(image.resize((720,720), Image.Resampling.LANCZOS), (x,104))
            del view
        for i, name in enumerate(row["labels"]):
            x = 24+492*i
            draw.ellipse((x,852,x+14,866),fill=PALETTE[i])
            label(x+26,843,name,22)
        label(24,883,"Same camera    /    Guide colors belong to A only. Trace the actual connections in B. Verify motion on the target rig.",17,"#a8bacc")
        paper.save(target/f"{idx:02}.png")
        print("비교 도판 생성",idx,flush=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        extract(Path(sys.argv[sys.argv.index("--")+1]))
    else:
        from retopo import blender
        from design import sha
        meta = json.loads(Path(__file__).with_name("book-check.json").read_text(encoding="utf8"))
        assert sha(ATLAS) == meta["output_sha256"]
        out = LIB/"connectivity"
        with TemporaryDirectory() as tmp:
            subprocess.run([blender(),"--background","--factory-startup","--disable-autoexec","--python-exit-code","1",
                            "--python",str(Path(__file__).resolve()),"--",tmp],check=True)
            render(Path(tmp),out)
        assert sha(ATLAS) == meta["output_sha256"]
