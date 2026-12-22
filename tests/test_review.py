"""빈 검수표·특정 부위 실패·움직이지 않은 자세·검증한 동작·다른 원본을 구분한다."""
from pathlib import Path
from copy import deepcopy
import json
import sys
import uuid

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"body-retopology/scripts"))
from design import assess, OBSERVE, read, write, review_form, read_design
from metrics import Delta
from raster import Mesh, Camera, View

run = Path(sys.argv[1])
out = root / "verification" / ("checks-"+uuid.uuid4().hex[:6])
out.mkdir()
report = run / "compare/report.json"
pose = run / "pose/report.json"
notes = read(run/"compare/review.json")
original = read(report)
assert assess(report,run/"compare/review.json",pose)["pending"]
assert read_design(run/"design.json")["pose_required"]


def test(record, tag, motion=None):
    file = out/(tag+".json")
    write(file,record)
    return assess(report,file,motion)


# 이 항목들은 판정 로직만 확인하는 시험 데이터다. 실제 검수 결과로 기록하지 않는다.
notes.update(budget="시험",preserved="시험",untested_motion="동작 누락 검증용")
for name,r in notes["regions"].items():
    r.update(dict.fromkeys(OBSERVE,"시험"))
    r.update(decision="keep",evidence=["flow_000.png"],motion="시험",motion_decision="keep",
             motion_evidence=["pose_5_000.png"])
assert test(notes,"포즈없음")["pending"]
assert test(notes,"정지프레임",pose)["pending"]
for r in notes["regions"].values():
    r["motion_evidence"]=["pose_10_000.png"]
ok = test(notes,"동작과근거",pose)
assert not ok["pending"] and not ok["problems"],ok
assert ok["motion_unobserved_frames"]["Hinge"]==[5]
assert ok["motion_observed_frames"]["Hinge"]==[10]
flaw = deepcopy(notes)
flaw["regions"]["Hinge"]["decision"]="revise"
assert test(flaw,"부위결함",pose)["status"]=="Revision required"
flaw = deepcopy(notes)
flaw["regions"]["Hinge"]["evidence"]=["없는그림.png"]
assert test(flaw,"관찰누락",pose)["pending"]
flaw = deepcopy(notes)
flaw["report_sha256"]="0"*64
try:
    test(flaw,"다른입력",pose)
    raise AssertionError("다른 보고서의 검수표를 허용했습니다.")
except ValueError:
    pass
v10 = root/"examples/v10"
f = read(v10/"compare/report.json")
assert not f["pose_required"] and len(f["angles"])==8
assert f["meshes"]["candidate"]["flow_edges"]==1091
assert f["meshes"]["candidate"]["network"]["interior_ends"]==[]
assert f["meshes"]["candidate"]["counts"]["quads"]==6520
assert f["meshes"]["candidate"]["counts"]["triangulated"]==13056
assert f["meshes"]["baseline"]["counts"]["faces"]==6382
assert len(read(v10/"preview/report.json")["guides"]["lines"])==54
assert read(v10/"preview/report.json")["guides"]["ends"]==[]
assert all((v10/"compare"/img).stat().st_size>5000 for img in f["regions"]["Whole body"]["images"])
print("빈 입력, 국소 결함, 동작 근거, 보고서 대응, v10 경로와 비교 그림을 확인했습니다.")
