"""Find paired studies and prepare public searches for the host agent. No network calls."""
import argparse
import json
from pathlib import Path
import re

from design import read
from refs import ROOT, LIB, catalog, checked, match_regions

BOOK = "https://openstax.org/books/anatomy-and-physiology-2e/pages/"
CHAPTERS = {
    "terms": "1-6-anatomical-terminology",
    "neck": "11-3-axial-muscles-of-the-head-neck-and-back",
    "shoulder": "8-1-the-pectoral-girdle",
    "arm": "11-5-muscles-of-the-pectoral-girdle-and-upper-limbs",
    "trunk": "11-4-axial-muscles-of-the-abdominal-wall-and-thorax",
    "pelvis": "8-3-the-pelvic-girdle-and-pelvis",
    "leg": "11-6-appendicular-muscles-of-the-pelvic-girdle-and-lower-limbs",
    "joint": "9-6-anatomy-of-selected-synovial-joints",
    "bones": "8-4-bones-of-the-lower-limb",
}
ULNA = "https://openstax.org/books/anatomy-and-physiology/pages/8-2-bones-of-the-upper-limb"
PAPER = "https://cgmascot.com/assets/doc/ModelingForAnimation.pdf"
WIKI = "https://wiki.polycount.com/wiki/"
# 외부로 보낼 수 있는 검색어는 도감의 공개 명칭과 아래의 일반 용어로만 조합한다.
# 주제, 관절 동작, 해부학 자료, 토폴로지 예시 색인, 인접 도판 번호
TOPICS = {
    1: ("human body", "A pose to T pose", "terms", "BodyTopology", (4,10,16)),
    2: ("neck", "head turn", "neck", "BodyTopology", (3,)),
    3: ("clavicle", "forward reach", "shoulder", "ShoulderTopology", (4,)),
    4: ("deltoid shoulder", "arm raise", "arm", "ShoulderTopology", (3,5,7)),
    5: ("axillary folds armpit", "arm adduction", "arm", "ShoulderTopology", (4,6,7)),
    6: ("rib cage pectoralis", "arm elevation", "trunk", "BodyTopology", (5,7,9)),
    7: ("scapula", "protraction", "shoulder", "ShoulderTopology", (4,5,6)),
    8: ("abdominal wall", "trunk flexion", "trunk", "BodyTopology", (9,10)),
    9: ("waist external oblique", "side bend", "trunk", "BodyTopology", (6,8,10)),
    10: ("pelvis hip crease", "hip flexion", "pelvis", "BodyTopology", (9,11,15)),
    11: ("gluteal fold", "seated hip flexion", "leg", "BodyTopology", (10,15)),
    12: ("upper arm triceps", "arm twist", "arm", "Limb_Topology", (4,13)),
    13: ("elbow olecranon", "deep flexion", "ulna", "Limb_Topology", (12,14)),
    14: ("forearm wrist", "pronation supination", "arm", "Limb_Topology", (13,)),
    15: ("thigh adductors", "hip abduction", "leg", "Limb_Topology", (10,16)),
    16: ("knee patella", "deep flexion", "joint", "Limb_Topology", (17,15)),
    17: ("popliteal fossa", "knee flexion", "leg", "Limb_Topology", (16,18)),
    18: ("calf gastrocnemius", "knee flexion", "leg", "Limb_Topology", (17,)),
}
GROUPS = {"torso trunk 토르소 몸통 トルソー 体幹 躯干": (6,7,8,9,10,11), "arms arm 팔 腕 手臂": (4,12,13,14),
          "legs leg 다리 脚 腿": (10,15,16,17,18)}
EXTRA = {"hand hands finger fingers 손 손가락 手 手指 指": ("hand finger joints","fist flexion","ulna","Limb_Topology",()),
         "foot feet toes toe 발 발가락 足 趾": ("foot toes","toe extension","bones","Limb_Topology",())}
STYLES = {"stylized":"stylized character", "realistic":"realistic character", "low-poly":"low poly game character",
          "subdivision":"subdivision character", "general":"character"}


def topics(name):
    # 프로젝트 일련번호나 관절 각도를 도판 번호로 해석하지 않는다.
    query = name if name.strip().isdigit() else re.sub(r"\d+", " ", name)
    tokens, matches = match_regions(query)
    ids = {row["number"] for row in matches}
    for words, group in GROUPS.items():
        if set(tokens).intersection(words.split()):
            ids.update(group)
    for number in sorted(ids):
        yield number, TOPICS[number]
    extra = [spec for words,spec in EXTRA.items() if set(tokens).intersection(words.split())]
    for spec in extra:
        yield None, spec
    if not ids and not extra:
        yield None, ("[public body region]", "[motion]", None, None, ())


def brief(name, style="general"):
    atlas = {a["number"]:a for a in catalog()}
    items = []
    for n, (part, motion, chapter, index, adjacent) in topics(name):
        entry = dict(topic=part, motion=motion, plate=n, anatomy_leads=[], topology_leads=[])
        if n:
            row = atlas[n]
            entry.update(view=row["angle"], landmarks=row["labels"], target_check=row["pose"],
                         anatomy_image=checked(LIB/row["file"]),
                         connectivity_image=checked(ROOT/"connectivity"/f"{n:02}.png"),
                         adjacent=[atlas[i]["scene"] for i in adjacent])
        if chapter:
            entry["anatomy_leads"].append(ULNA if chapter=="ulna" else BOOK+CHAPTERS[chapter])
            if n in (3,6,7):
                entry["anatomy_leads"].append(BOOK+CHAPTERS["arm"])
            if n in (4,10,13,17):
                entry["anatomy_leads"].append(BOOK+CHAPTERS["joint"])
            entry["topology_leads"].append(WIKI+index)
            if n in (1,4,5,7,10,11,13,16,17) or part=="hand finger joints":
                entry["topology_leads"].append(PAPER)
        entry["search"] = dict(
            anatomy=f"{part} {motion} surface anatomy landmarks illustration",
            topology=f"{STYLES[style]} {part} retopology wireframe edge loops {motion} deformation breakdown")
        items.append(entry)
    return items


def main(args):
    parser = argparse.ArgumentParser(prog="retopo.py research",description=__doc__)
    parser.add_argument("region",nargs="*",help="One body region or a set of landmarks")
    parser.add_argument("--design",type=Path,help="Read the region names from a design or draft")
    parser.add_argument("--style",choices=STYLES,default="general")
    parser.add_argument("--json",action="store_true")
    a = parser.parse_args(args)
    if bool(a.design) == bool(a.region):
        parser.error("Specify regions or --design.")
    if a.design:
        plan = read(a.design)
        regions = plan.get("regions") if isinstance(plan,dict) else None
        if not isinstance(regions,list) or not all(isinstance(r,dict) for r in regions):
            parser.error("Expected a design with a list of regions.")
        names = [r.get("name") for r in regions]
    else:
        names = [" ".join(a.region)]
    if not names or any(not isinstance(s,str) or not s.strip() for s in names):
        parser.error("Supply nonempty region names.")
    note = ("Leads only. Open the paired images. Search the web for both questions with public terms, "
            "inspect original figures and test any transfer on the target. Keep private data local.")
    results = [dict(region=s, topics=brief(s,a.style)) for s in names]
    if a.json:
        print(json.dumps(dict(status="uninspected",instructions=note,regions=results),ensure_ascii=False,indent=2))
        return 0
    print(note)
    for region in results:
        print("\n",region["region"])
        for row in region["topics"]:
            if row["plate"]:
                print(row["view"],"·",", ".join(row["landmarks"]))
                print(row["anatomy_image"],row["connectivity_image"],sep="\n")
                print("Adjacent studies ·",", ".join(row["adjacent"]))
                print("On this body ·",row["target_check"])
            else:
                print("No matching plate. Resolve any brackets using public anatomy terms before searching.")
            for kind,query in row["search"].items():
                print(kind.title(),"·",query)
                for url in row[kind+"_leads"]:
                    print(" ",url)
    return 0
