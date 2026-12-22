"""자료 검색, 실제 도판과 설계·검수의 연결을 웹 접속 없이 확인한다."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT/"body-retopology"
sys.path.insert(0,str(SKILL/"scripts"))
from design import assess, read, read_design, research_notes, review_form, summary, template, write
from refs import catalog, find
from report import research_panel
from research import brief


def cli(*parts):
    raw = subprocess.check_output([sys.executable, "-B", str(SKILL/"scripts/retopo.py"),
                                   "research", *parts, "--json"], encoding="utf-8")
    return json.loads(raw)


def invalid(call, *args):
    try:
        call(*args)
    except ValueError:
        return
    raise AssertionError("올바르지 않은 자료가 통과했습니다.")


for i,row in enumerate(catalog(),1):
    topic, = brief(row["title"])
    assert topic["plate"] == i and topic["view"] == row["angle"]
    assert topic["landmarks"] == row["labels"] and topic["target_check"] == row["pose"]
    assert Path(topic["anatomy_image"]).name == f"{i+1:02}.png"
    assert topic["anatomy_leads"] and topic["topology_leads"]
    pair = Path(topic["connectivity_image"])
    assert pair.name == f"{i:02}.png"
    with Image.open(pair) as picture:
        assert picture.size == (1500,920)
        rgb = np.asarray(picture, dtype=np.int16)
        # 확인용 범례를 제외한 본문에 세 색의 가이드와 원본 연결이 모두 보여야 한다.
        left, right = rgb[104:824,24:744], rgb[104:824,756:1476]
        for color in ([255,185,100],[116,227,206],[153,181,255]):
            assert (np.max(abs(left-color),axis=-1)<6).sum() > 30, i
        assert (np.max(abs(right-[16,37,53]),axis=-1)<8).sum()>900, i
print("18개 부위의 도판 번호, 카메라, 가이드와 원본 엣지 확인")

for queries, expected in [
    (["shoulder blade","견갑골","肩甲骨","肩胛骨"],[7]),
    (["elbow","팔꿈치","肘の外側","肘部"],[13]),
    (["posterior knee","무릎 뒤","무릎뒤","膝の裏","膝盖后侧","오금"],[17]),
    (["shoulder blade and rib cage","견갑골 흉곽","肩甲骨 胸郭","肩胛骨 胸廓"],[6,7]),
    (["upper arm","상완","上腕","上臂"],[12]),
    (["무릎 10","knees"],[16]),
    (["hands","손가락","手指","private-model-99"],[None])
]:
    for query in queries:
        assert [t["plate"] for t in brief(query)] == expected, query
invalid(find,"unknown design","design")
assert brief("finger")[0]["anatomy_leads"]
assert "stylized" in cli("견갑골","--style","stylized")["regions"][0]["topics"][0]["search"]["topology"]
print("다국어 검색, 미수록 부위와 숫자 오인 방지 확인")

guide = (SKILL/"references/research.md").read_text(encoding="utf8")
example = json.loads(re.search(r"\x60{3}json\n(.*?)\n\x60{3}",guide,re.S).group(1))
legacy = ROOT/"examples/v10/paths.json"
plan = read_design(legacy)
assert not research_notes(plan) and "references" not in plan["regions"][0]
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    draft = template(plan,["private-client-99 elbow","private-client-99"])
    write(folder/"draft.json",draft)
    leads = cli("--design",folder/"draft.json")
    assert leads["status"]=="uninspected"
    assert all("private-client" not in json.dumps(r["topics"]) for r in leads["regions"])
    assert not research_notes(draft)
    assert read(folder/"draft.json")==draft
    region = plan["regions"][0]
    region.update(example)
    path = folder/"design.json"
    write(path,plan)
    assert read_design(path)==plan
    text = summary(plan)
    for record in region["references"]:
        assert record["test"] in text and record["transfer"] in text
    for k,v in [("source","javascript:alert(1)"),("source","https://me:pwd@test.example"),
                ("observed",""),("locator",None),("decision","uninspected"),("transfer","tbd"),
                ("kind","gallery"),("test","")]:
        bad = deepcopy(plan)
        bad["regions"][0]["references"][0][k] = v
        dest = folder/(str(len(list(folder.iterdir())))+".json")
        write(dest,bad)
        invalid(read_design,dest)
    assert not research_panel({})
    study = research_notes(plan)
    name = region["name"]
    study[name]["gaps"] = "<script>alert(0)</script>"
    report = dict(kind="compare", research=study, regions={name:dict(images=["check.png"],samples=3)},
                  meshes=dict(candidate=dict(sha256="fixture",audit={})),pose_required=False)
    page = research_panel(report)
    assert "<script>" not in page and "&lt;script&gt;" in page and "https://openstax.org" in page
    result = folder/"report.json"
    write(result,report)
    notes = review_form(report,result)
    assert notes["regions"][name]["reference_check"]==""
    write(folder/"pending.json",notes)
    assert any("reference decision" in r for r in assess(result,folder/"pending.json")["pending"])
    notes["regions"][name]["reference_check"]="검수 항목 분리 시험"
    write(folder/"checked.json",notes)
    remaining = assess(result,folder/"checked.json")["pending"]
    assert remaining and not any("reference decision" in r for r in remaining)
    assert any("comparison image" in r for r in remaining)
print("기존 설계 호환, 출처 기록의 누락·오류, 보고서 이스케이프와 독립적인 이미지 검증 확인")
