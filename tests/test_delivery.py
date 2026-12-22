"""설치 경로의 시각 자료, 카드뉴스 출처, 도판 수, 링크와 양쪽 실행서를 대조한다."""
from pathlib import Path
from urllib.parse import unquote
import sys,re,json,hashlib,csv
from PIL import Image
from markdown_it import MarkdownIt

root=Path(__file__).resolve().parents[1]
active=root/"body-retopology"
sys.path.insert(0,str(active/"scripts"))
from refs import find,catalog,STAGES
from design import sha
from sample import graph_stats
from suggest import rebuild_edges


def links(path):
    content=path.read_text(encoding="utf-8-sig")
    for url in re.findall(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"',content):
        target=unquote((url[0] or url[1]).split("#")[0])
        if target and not target.startswith(("https:","http:","mailto:")):
            assert (path.parent/target).exists(),(path,target)


def library(path):
    refs=path/"references"
    for name in [path/"SKILL.md",*refs.glob("*.md"),refs/"anatomy/index.html",refs/"anatomy/Sources.md"]:
        links(name)
        text=name.read_text(encoding="utf8")
        assert "지지선" not in text and "지지 루프" not in text and "20.png" not in text, name
        assert not re.search("[가-힣]",text),name
    assert sha(root/"output/pdf/Body-Retopology-Atlas.pdf")==sha(refs/"anatomy/Body-Retopology-Atlas.pdf")
    assert sha(refs/"anatomy/Body-Surface-Atlas.blend")==meta["output_sha256"]
    assert len(list((refs/"anatomy").glob("*.png")))==18
    check=json.loads((root/"localization/v10-en-check.json").read_text(encoding="utf8"))
    assert check["guides"]==54 and check["geometry_preserved"]
    assert sha(refs/"body-v10.blend")==check["example_sha256"]
    for record in catalog():
        assert "발목" not in str(record)
        page=refs/"anatomy"/record["file"]
        with Image.open(page) as im:
            assert im.size==(1440,1800)
            im.verify()
        assert sha(page)==sha(active/"references/anatomy"/record["file"])
    print("도판과 상대경로 확인",path)


meta=json.loads((root/"atlas-blender/book-check.json").read_text(encoding="utf8"))
assert meta["geometry_equal"] and meta["scenes"]==18 and meta["curve_objects"]==79
assert len(catalog())==18
for num,r in enumerate(catalog(),1):
    rows=find(str(num))
    assert len(rows)==1 and rows[0]["scene"]==r["scene"]
    assert [x["scene"] for x in find(r["title"])]==[r["scene"]]
for idx,queries in [(7,("scapula","shoulder blade","견갑골","肩甲骨","肩胛骨")),
                    (6,("rib cage","흉곽","胸郭","胸廓")),
                    (17,("back of the knee","오금","膝裏","腘窝"))]:
    for q in queries:
        assert [r["scene"] for r in find(q)]==[catalog()[idx-1]["scene"]]
for stage in STAGES:
    assert find("",stage)
try:
    find("발목")
    raise AssertionError("제외 부위가 여전히 검색됩니다.")
except ValueError:
    pass
links(root/"README.md")
library(active)
if "--source-only" not in sys.argv:
    for skill in (Path.home()/".codex/skills/body-retopology",Path.home()/".claude/skills/body-retopology"):
        library(skill)
    claude=(Path.home()/".claude/skills/body-retopology/references/run.md").read_text(encoding="utf8")
    assert 'CLAUDE_CONFIG_DIR' in claude and 'CODEX_HOME' not in claude
for mode in ("compare","preview","from-shape","from-sample"):
    links(root/"examples/v10"/mode/"index.html")
art=root.parent/"body/QuadLoom_v10/work/redesign/cards/art"
for pic in (root/"docs/cards").glob("*.png"):
    assert sha(pic)==sha(art/pic.name)
def measurements(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.reader(f))
raw=measurements(root.parent/"body/QuadLoom_v10/04_토르소 비교 카드뉴스/비용과 품질 실측.csv")
assert len(raw)==33
assert len(list((root/"docs/cards").glob("*.png")))==8
print("카드뉴스 원본 그림 8개 대조 완료")
for kind in ("from-shape","from-sample"):
    r=json.loads((root/f"examples/v10/{kind}/report.json").read_text(encoding="utf8"))
    assert len(r["images"])==8 and len([g for g in r["guides"] if g["kind"]!="artist"])==28
    if kind=="from-sample":
        e=rebuild_edges([g for g in r["guides"] if g["kind"]=="artist"])
        assert graph_stats(e)==r["sample"]["graph"]==dict(vertices=843,edges=864,junctions=38,components=15,ends=0)
        assert r["sample"]["fit_check"]["collapsed_edges"]==0
    else:
        assert not r["sample"]
print("두 입력 경로와 공유 정점 검증 완료")
plates=root/"docs/workflow"
profiles=measurements(plates/"silhouette.csv")
assert profiles[1:]==measurements(art.parent/"profiles_full.csv")[1:]
samples=[[float(x) for x in row] for row in profiles[1:]]
assert len(samples)==3368 and {(r[0],r[1]) for r in samples}=={(535+i/2,j*45) for i in range(421) for j in range(8)}
def means(rows):
    return [sum(r[i] for r in rows)/len(rows) for i in (5,6)]
assert [round(v,4) for v in means(samples)]==[.1345,.0781]
bins={h:means([r for r in samples if h<=r[0] and (r[0]<h+5 or h==740)]) for h in range(535,745,5)}
assert max(bins,key=lambda h:bins[h][0]-bins[h][1])==580
assert [round(v,3) for v in bins[580]]==[.420,.185]
assert sha(plates/"elbow.png")=="c6f3998152ad1b57c1c28dbeda7daec28e90f7a174859c9225c1df61fddb65eb"
print("실루엣 표본 3,368개, 최대 개선 구간과 팔꿈치 원본 도판 대조 완료")
editions={"en":("","English"),"ko":(".ko","한국어"),"ja":(".ja","日本語"),"zh-CN":(".zh-CN","简体中文")}
media=[]
elbow_hashes={sha(plates/"elbow.png")}
for code,(suffix,language) in editions.items():
    rd=root/f"README{suffix}.md"
    links(rd)
    md=rd.read_text(encoding="utf-8-sig")
    menu=" · ".join(f"**{label}**" if lang==code else f"[{label}](README{ext}.md)"
                    for lang,(ext,label) in editions.items())
    assert md.splitlines()[2]==menu
    sheet=f"docs/cards/measurements{suffix}.csv"
    assert sheet in md
    data=measurements(root/sheet)
    assert len(data)==33 and [x[3:] for x in data[1:]]==[x[3:] for x in raw[1:]]
    if code=="ko":
        assert data==raw and "엣지 플로우" in md and "우글거림" in md
        assert "지지선" not in md
    else:
        assert not re.search("[가-힣]",md.replace(menu,"")+str(data))
    page=MarkdownIt("commonmark",{"html":True}).render(md)
    imgs=re.findall(r'(?:src|href)="(docs/cards/[^"]+\.png)"', page)
    assert len(set(imgs))==8 and page.count('<img ')==9 and page.count('<details>')==3 and page.count('<table>')==3
    workflow=re.findall(r'src="docs/workflow/([^"]+\.png)"',page)
    assert workflow==[f"{kind}-{code}.png" for kind in ("shade","budget","elbow")]
    elbow_hashes.add(sha(plates/workflow[-1]))
    assert "docs/workflow/elbow.png" not in md
    assert all(f"{tris:,}" in md for tris in (6520*2+16+2*14*2,6584*2+16))
    assert 'href="docs/workflow/silhouette.csv"' in page
    for name in workflow:
        with Image.open(plates/name) as im:
            assert im.size==(2160,2260 if name.startswith('budget') else 2700)
            assert (plates/name).stat().st_size>500000
            im.verify()
    if not media:
        media=imgs
    assert imgs==media
    style="body{max-width:900px;margin:10px auto;font:16px/1.65 'Segoe UI','Yu Gothic','Microsoft YaHei',sans-serif;color:#253041}body:lang(ko){font-family:'Segoe UI','Malgun Gothic',sans-serif;word-break:keep-all}table{width:100%;border-collapse:collapse}td,th{padding:6px;border:1px solid #dae2e5}img{height:auto}small,sub{color:#566571}a{color:#157b8f}"
    style+="img{max-width:100%}summary{cursor:pointer}details{margin:12px 0}h2{margin-top:32px;border-bottom:1px solid #dae2e5}h3{margin:25px 0 0}"
    html=f'<!doctype html><html lang="{code}"><meta charset="utf-8"><base href="{root.as_uri()}/"><style>{style}</style><body>'+page+'</body></html>'
    (root/f"verification/README-{code}.html").write_text(html,encoding="utf8")
    print("언어별 링크·카드뉴스 이미지·측정값 32개 대조 완료",code)
assert len(elbow_hashes)==1+len(editions)
print("팔꿈치 도판의 네 언어판과 원본을 구분해 확인했습니다.")
