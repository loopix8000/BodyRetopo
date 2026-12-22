"""Windows에서 내장 편집기와 주 도구의 설계 전달, 검수, 내보내기, 종료를 검사한다."""
from pathlib import Path
import json
import os
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
CLI=Path(sys.argv[1]).resolve()
TEST=Path(sys.argv[2]).resolve()
JOB=ROOT/"verification"/("session-"+uuid.uuid4().hex[:7])
JOB.mkdir(parents=True,exist_ok=False)
RUN=JOB/"assist"
SRC=TEST/"source"
DESIGN=TEST/"design.json"
ENV={k:v for k,v in os.environ.items() if not k.startswith("RETOPO_LLM_")}
ENV.update(PYTHONUTF8="1",PYTHONIOENCODING="utf-8",PYTHONDONTWRITEBYTECODE="1")


def call(*args):
    p=subprocess.run([sys.executable,"-B",str(CLI),*map(str,args)],env=ENV,capture_output=True,
                     text=True,encoding="utf8",errors="replace",timeout=240)
    text=p.stdout+p.stderr
    if p.returncode or "ERROR in Blender" in text or "ERROR:" in text or "Traceback" in text:
        raise RuntimeError(text[-1800:])
    print("호출 확인",*args[:2],flush=True)
    return text


def rt(op,*args):
    return call("assist",op,"--run",RUN,*args)


if __name__=="__main__":
    print("검증 폴더",JOB,flush=True)
    assert "Embedded QuadLoom" in call("doctor")
    assert "rail_strip" in call("assist","tools")
    call("resume",TEST/"rig.blend","--object","진단 원통","--prepared",SRC,"--output",JOB/"start.obj")
    try:
        out=rt("start",SRC/"high.ply","--resume",JOB/"start.obj","--design",DESIGN,
               "--faces","192","--views","front,right","--idle-timeout","120")
        assert "session started" in out and "retopo.py" in out
        rt("plan-render","--overlay","none")
        assert "Test hinge" in (RUN/"plan/planner_prompt.md").read_text(encoding="utf-8")
        proposal=dict(object_type="시험 원통",symmetry="none",target_faces=192,
                      loops=[dict(name="중앙",region="Hinge",description="축을 가로지르는 중간 고리")],
                      poles=[],density=[],build_steps=[dict(step=1,region="Hinge",move="slide_path",n_verts=1)])
        (JOB/"proposal.json").write_text(json.dumps(proposal,ensure_ascii=False),encoding="utf8")
        brief=rt("plan-set",JOB/"proposal.json")
        assert "Test hinge" in brief and "Edge Flow Design" in brief
        rt("tool","get_stats")
        rt("tool","checkpoint",'{"tag":"원래"}')
        reply=rt("tool","slide_path",'{"points":[[110,0,0]],"to":[[110,0,4]]}')
        assert "max_displacement" in reply, reply[:300]
        rt("tool","rollback",'{"tag":"원래"}')
        rt("tool","finish",'{"summary":"시험 메시의 관절 한 점 이동과 복원을 확인했습니다. 검사용 세션으로 종료합니다."}')
        assert "Test hinge" in (RUN/"round01/critic_prompt.md").read_text(encoding="utf-8")
        assert (RUN/"round01/retopo.obj").is_file()
    finally:
        if (RUN/"session.json").exists():
            result=rt("export")
            assert "stopped Blender" in result or "Blender is not running" in result
    assert (RUN/"retopo.obj").is_file()
    call("compare","--run",RUN,"--prepared",SRC,"--design",DESIGN,"--angles","0,90","--size","320",
         "--output",JOB/"output")
    report=json.loads((JOB/"output/report.json").read_text(encoding="utf8"))
    assert not report["assistant"]["accepted"]
    assert report["meshes"]["candidate"]["counts"]["quads"]==192
    assert report["regions"]["Whole body"]["candidate"]["mean_abs_depth"]<.01
    print("검증 완료 · 설계 전달, 편집과 복구, 내보내기, 검수 분리, 브리지 종료")
