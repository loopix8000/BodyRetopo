"""실제 Blender 아마추어의 변화, 같은 자세의 대조군과 정지 검수 분리를 확인한다."""
from pathlib import Path
import os, subprocess, json, sys, uuid
base=Path(__file__).resolve().parents[1]
tool=base/"body-retopology/scripts/retopo.py"
work=base/"verification"/("rig-"+uuid.uuid4().hex[:6])
work.mkdir(parents=True)
print("검증 폴더",work,flush=True)
src=work/"rig.blend"
prep=work/"source"
plan=work/"design.json"
obj="진단 원통"


def run(*args):
    subprocess.run([sys.executable,"-B",str(tool),*map(str,args)],check=True,timeout=240)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


subprocess.run([os.environ["BLENDER_BIN"],"--background","--factory-startup","--disable-autoexec",
                "--python-exit-code","1","--python",str(base/"tests/fixture.py"),"--",str(src)],check=True,timeout=60)
run("prepare",src,"--object",obj,"--output",prep,"--report",work/"input.json")
run("design","--prepared",prep,"--init",plan,"--regions","Hinge")
p=read(plan)
p.update(scope="Cylinder fixture",constraints="Preserve both ends",pose_required=True)
p["regions"][0].update(bounds=[[-120,-120,-170],[120,120,170]], anatomy="Test hinge with two sides",
                      path="Add rings on both sides of the bend", shading="Check highlight continuity",
                      rigging="Check compression on the inside of the bend",test_pose="Rest and flexion",choice="Keep poles off the hinge")
plan.write_text(json.dumps(p,ensure_ascii=False),encoding="utf8")
common=["--prepared",prep,"--design",plan,"--candidate",src,"--object",obj,"--angles","0,90","--size","360"]
run("pose",*common,"--frames","1","5","10","--output",work/"pose")
r=read(work/"pose/report.json")["regions"]["Hinge"]
assert r["observed_frames"] == [10] and r["unobserved_frames"] == [5]
assert not r["per_frame"]["5"]["local_change"] and r["per_frame"]["10"]["bones_moved"]
assert r["per_frame"]["10"]["low_p05_pct"] < 0 < r["per_frame"]["10"]["high_p95_pct"]
run("compare",*common,"--output",work/"compare")
print("아마추어의 실제 굽힘과 정지 프레임을 구별했습니다.")
