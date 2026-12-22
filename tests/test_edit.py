"""별도 Blender에서 편집 명령의 좌표, 연결과 예외 시 복구를 검사한다."""
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(sys.argv[sys.argv.index("--")+1]) / "scripts/quadloom/blender"))
import retopo_ops as ops

HIGH, LOW = "참조평면", "편집평면"
assert bpy.app.background and not bpy.data.filepath and "--factory-startup" in sys.argv


def mesh(name, verts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def state(obj):
    return ([tuple(v.co) for v in obj.data.vertices],
            [tuple(f.vertices) for f in obj.data.polygons])


def rejected(obj, operation, **kw):
    initial = state(obj)
    try:
        operation(obj.name, HIGH, **kw)
    except ValueError as e:
        print("예상한 거절", str(e))
    else:
        raise AssertionError("잘못된 작업을 수락했습니다.")
    assert state(obj) == initial


for i, scale in enumerate((0.05, 100.0)):
    HIGH, LOW = f"평면 원형 {i}", f"편집 대상 {i}"
    def row(j):
        return [[x * scale, j * scale, 0] for x in range(5)]
    mesh(HIGH, [[x * scale, y * scale, 0] for x,y in [(-1,-1),(6,-1),(6,6),(-1,6)]], [(0,1,2,3)])
    obj = mesh(LOW, [], [])
    for j in range(4):
        result = ops.rail_strip(LOW, HIGH, row(j), row(j+1))
        assert result["added_faces"] == 4
    assert len(obj.data.polygons) == 16 and len(obj.data.vertices) == 25
    rejected(obj, ops.rail_strip, points=row(1), to=row(2))
    rejected(obj, ops.slide_path, points=[row(1)[0],row(2)[2]], to=row(0)[:2])
    rejected(obj, ops.slide_path, points=row(1), to=row(3))
    rejected(obj, ops.slide_path, points=row(1), to=row(1)[:4]+[[0,0,scale]])
    shifted = [[x,y+scale*0.2,z] for x,y,z in row(4)]
    ops.slide_path(LOW, HIGH, row(4), shifted)
    assert max(v.co.y for v in obj.data.vertices) > 4.1 * scale
    rim = row(1)[1:4] + [row(2)[3]] + row(3)[1:4][::-1] + [row(2)[1]]
    center = row(2)[2]
    rejected(obj, ops.open_panel, points=rim, seed=center, count=3)
    rejected(obj, ops.open_panel, points=rim, seed=rim[2], count=4)
    assert ops.open_panel(LOW, HIGH, rim, center, 4)["remaining_faces"] == 12
    assert len(obj.data.vertices) == 24
    rejected(obj, ops.diagonal, points=row(0)[:2])
    assert ops.diagonal(LOW, HIGH, [row(0)[0], row(1)[1]])["faces"] == 13
    assert sum(len(f.vertices) == 3 for f in obj.data.polygons) == 2
print("크기가 다른 두 메시에서 네 편집 명령과 잘못된 입력 거절을 확인했습니다.")
