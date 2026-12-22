"""Find plates, Blender scenes and observation notes for a body region."""
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]/"references"
LIB=ROOT/"anatomy"
KEYWORDS=[
 "전신 비율 체형 전체 proportions body 体形 全身 比例",
 "목 경부 목덜미 흉쇄유돌근 neck sternocleidomastoid 首 頸部 颈部",
 "쇄골 빗장뼈 흉골 상흉부 clavicle collarbone 鎖骨 锁骨",
 "어깨 견봉 삼각근 shoulder deltoid acromion 肩 三角筋 三角肌",
 "겨드랑이 액와 겨드랑 앞겨드랑 뒤겨드랑 axilla armpit axillary 脇の下 腋窩 腋窝",
 "가슴 흉곽 늑골 갈비 흉근 유방 chest breast ribs rib thorax ribcage 胸 胸郭 胸廓 肋骨",
 "등 견갑 날개뼈 견갑골 승모 척추 광배 scapula scapular back spine trapezius latissimus lats 肩甲骨 肩胛骨 背中 背部",
 "배 복부 배꼽 복직근 하복부 abdomen abdominal navel belly 腹部 へそ 肚脐",
 "허리 옆구리 늑골 갈비 복사근 flank waist rib 腰 脇腹 侧腰",
 "골반 서혜부 사타구니 장골 치골 고관절 pelvis pelvic groin hip 骨盤 骨盆 鼠径部 腹股沟",
 "둔부 엉덩이 엉덩 둔근 천골 둔구 glute gluteal buttocks hip 臀部",
 "위팔 상완 이두 삼두 upperarm biceps triceps brachialis 上腕 上臂",
 "팔꿈치 주관절 elbow olecranon 肘 肘部",
 "전완 아래팔 손목 회내 회외 wrist forearm 前腕 前臂 手首 手腕",
 "허벅지 대퇴 내전근 thigh femur quadriceps adductors 大腿",
 "무릎 슬개 슬관절 knee patella 膝 膝盖 膝蓋骨 髌骨",
 "오금 무릎뒤 슬와 popliteal 膝裏 膝窩 腘窝",
 "종아리 비복근 정강이 하퇴 calf shin gastrocnemius soleus ふくらはぎ 小腿"]
STAGES={
 "analyze":("분석 원형 곡률 실루엣 단면 시작 analysis",["analysis.png"]),
 "sample":("샘플 예시 작가 아티스트 대응 sample",["analysis.png"]),
 "design":("설계 가이드 앞뒤 루프 합류 design",[]),
 "build":("구현 연결 파츠 폴 와이어 topology build",["overview-front.png","overview-back.png"]),
 "shading":("셰이딩 쉐이딩 우글거림 우글 반사광 광택 법선 음영 shading highlights",
            ["case-v10.png","gloss-v10.png"]),
 "pose":("동작 리그 리깅 변형 포즈 압축 신장 스키닝 pose rig rigging",["still.png","pose.png"]),
 "case":("v10 작업사례 사례",["overview-front.png","overview-back.png","case-v10.png","gloss-v10.png"])}


def match(names,tokens):
    return any(k==t or (not k.isascii() and len(k)>=2 and k in t) for k in names.split() for t in tokens)


def catalog():
    return json.loads((LIB/"catalog.json").read_text(encoding="utf8"))


def checked(file):
    path=file.resolve()
    if not path.is_relative_to(ROOT.resolve()) or not path.is_file():
        raise ValueError("Missing image or 3D file. "+str(file))
    return str(path)


def match_regions(query):
    # 영문 복합 명칭과 짧은 한글·일본어·중국어 검색어 모두 같은 도판 번호를 사용한다.
    normalized=" ".join(query.lower().split())
    for phrase in ("back of the knee","back of knee","posterior knee","knee pit","무릎 뒤","무릎뒤",
                   "膝の裏","膝裏","膝盖后侧","膝后侧","膝关节后方"):
        normalized=normalized.replace(phrase," popliteal ")
    for phrase,term in (("upper arms","upperarm"),("shoulder blades","scapula"),("upper arm","upperarm"),
                        ("elbows","elbow"),("knees","knee"),("hips","hip"),("shoulders","shoulder"),
                        ("glutes","gluteal"),("scapulae","scapula"),("shoulder blade","scapula"),
                        ("rib cage","ribcage"),("肘の","肘 "),("膝の","膝 "),("肩の","肩 "),("膝关节","膝 ")):
        normalized=normalized.replace(phrase,term)
    tokens=re.findall(r"[가-힣a-z0-9ぁ-んァ-ヿ一-鿿]+",normalized)
    atlas=catalog()
    numbers={int(t) for t in tokens if t.isdigit()}
    parts=[r for r,words in zip(atlas,KEYWORDS) if r["number"] in numbers or match(words,tokens)]
    return tokens,parts


def find(query,stage=None):
    tokens,parts=match_regions(query)
    phases=[stage] if stage else [k for k,(words,_) in STAGES.items() if match(words,tokens)]
    if not parts and not phases and tokens:
        raise ValueError("Unknown region. See refs --list for names and plate numbers.")
    if not parts and (not phases or phases==["design"]):
        if set(tokens).difference(STAGES["design"][0].split()):
            raise ValueError("No matching plate. Use research for regions outside the atlas.")
        parts=catalog()[:1]
    result=[]
    for row in parts:
        result.append(dict(role="Blender reference · "+row["scene"],image=checked(LIB/row["file"]),
                           scene=row["scene"],blend=checked(LIB/"Body-Surface-Atlas.blend"),
                           look_for=" ".join([row["observation"],row["design"],row["pose"]])))
    seen=set()
    for k in phases:
        for file in STAGES[k][1]:
            if file in seen:
                continue
            seen.add(file)
            case=k in ("case","build","shading")
            item=dict(role="Case study · v10" if case else "Test rig" if k=="pose" else "Shape analysis",
                      image=checked(ROOT/"examples"/file),look_for="Compare with the same camera angle on the current body.")
            if case:
                item["blend"]=checked(ROOT/"body-v10.blend")
            result.append(item)
    return result


def main(args):
    ap=argparse.ArgumentParser(prog="retopo.py refs",description=__doc__)
    ap.add_argument("query",nargs="*",help="Region or concern, e.g. scapula ribs shading")
    ap.add_argument("--stage",choices=STAGES)
    ap.add_argument("--list",action="store_true")
    ap.add_argument("--json",action="store_true")
    a=ap.parse_args(args)
    if a.list:
        print(" / ".join(r["scene"] for r in catalog()))
        print("Stages", " / ".join(STAGES))
        return 0
    rows=find(" ".join(a.query),a.stage)
    if a.json:
        print(json.dumps(rows,ensure_ascii=False,indent=2))
    else:
        print("Open these images and compare them with the current body.")
        for row in rows:
            print(row["role"],row["image"],"\n  ",row["look_for"])
        for path in dict.fromkeys(r.get("blend") for r in rows if r.get("blend")):
            print("3D file",path)
    return 0
