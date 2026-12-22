"""두 로컬 바디 스킬의 변경 파일만 백업하고 설치한다. 별도 QuadLoom과 사용자 자산은 그대로 둔다."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys

from bundle import ROOT, SKILL, VENDOR, package

TARGETS = {name: Path.home()/("."+name)/"skills"/"body-retopology" for name in ("codex", "claude")}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def files(name):
    docs = ["SKILL.md","references/atlas.md","references/finishing.md","references/run.md","references/edge-flow.md"]
    if name=="codex":
        docs.append("agents/openai.yaml")
    docs.extend("scripts/"+s+".py" for s in ("body","checks","sections","parts","retopo","capture",
                                           "raster","metrics","visual","preview","design","report",
                                           "features","project","sample","suggest","refs","research"))
    docs.extend(f"references/connectivity/{page:02}.png" for page in range(1,19))
    docs.extend(["references/research.md","references/visual-library.md","references/proposals.md","references/body-v10.blend"])
    docs.extend("references/anatomy/"+file for file in ("Body-Surface-Atlas.blend",
                "Body-Retopology-Atlas.pdf","catalog.json","index.html","Sources.md"))
    docs.extend(f"references/anatomy/{page:02}.png" for page in range(2,20))
    docs.extend("references/examples/"+name+".png" for name in ("analysis","overview-front",
                "overview-back","case-v10","gloss-v10","pose","still"))
    files = json.loads((VENDOR/"ORIGIN.json").read_text(encoding="utf8"))["files"]
    docs.extend("vendor/quadloom/"+s for s in [*files,"ORIGIN.json"])
    for file in sorted(docs):
        src = SKILL / file
        if not src.resolve().is_relative_to(SKILL.resolve()) or src.is_symlink():
            raise ValueError("원본 경로를 확인하세요. " + str(src))
        content = src.read_bytes()
        if name=="claude" and file=="references/run.md":
            content = content.replace(b"CODEX_HOME",b"CLAUDE_CONFIG_DIR").replace(b".codex\\skills", b".claude\\skills")
        yield Path(file), content


def valid(root, name):
    # 루트 또는 그 아래의 연결 지점을 거쳐 다른 위치를 바꾸지 않는다.
    path=root/name
    if root.resolve()!=root.absolute() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(str(path))
    for item in [path,*path.parents]:
        if item.exists() and getattr(item.lstat(),"st_file_attributes",0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("연결 경로를 확인하세요. " + str(item))
        if item==root:
            break
    return path


def snapshot():
    changes={}
    for name,root in TARGETS.items():
        if not (root/"SKILL.md").is_file():
            raise ValueError("기존 바디 스킬을 찾지 못했습니다. " + str(root))
        record=[]
        for rel, data in files(name):
            dst = valid(root,rel)
            before=sha(dst.read_bytes()) if dst.is_file() else None
            if before!=sha(data):
                record.append(dict(file=rel.as_posix(),before=before,after=sha(data)))
        changes[name]=record
        print(name, "변경",sum(bool(x["before"]) for x in record),"개 · 추가",
              sum(not x["before"] for x in record),"개")
    return changes


def apply(changes):
    backup = ROOT/"backups"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True)
    (backup/"changes.json").write_text(json.dumps(changes,ensure_ascii=False,indent=2), encoding="utf8")
    print("변경 전 자료",backup)
    for name, entries in changes.items():
        for row in entries:
            target = valid(TARGETS[name],row["file"])
            if row["before"]:
                dest = backup/name/row["file"]
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(target,dest)
                if sha(dest.read_bytes())!=row["before"]:
                    raise RuntimeError("백업 검사 실패. " + str(dest))
    for name,entries in changes.items():
        assets=dict(files(name))
        for row in entries:
            target=valid(TARGETS[name],row["file"])
            data=assets[Path(row["file"])]
            if sha(data)!=row["after"] or (sha(target.read_bytes()) if target.exists() else None)!=row["before"]:
                raise RuntimeError("검사 후 변경된 파일이 있습니다. " + str(target))
            target.parent.mkdir(parents=True,exist_ok=True)
            # 같은 폴더 안에서 교체하여 편집 중인 스킬의 부분 파일 노출을 막는다.
            stage=target.with_name(target.name+"."+backup.name+".new")
            with stage.open("xb") as fp:
                fp.write(data)
            stage.replace(target)
            if sha(target.read_bytes())!=row["after"]:
                raise RuntimeError("설치 후 확인 실패. " + str(target))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan",action="store_true")
    g.add_argument("--apply",action="store_true")
    g.add_argument("--check",action="store_true")
    a=p.parse_args()
    package(check=True)
    items=snapshot()
    if a.plan:
        for target,rows in items.items():
            print(target,"교체할 기존 파일",[r["file"] for r in rows if r["before"]])
        return
    if a.apply and any(items.values()):
        apply(items)
        items=snapshot()
    if any(items.values()):
        raise RuntimeError("설치본과 원본이 다릅니다.")
    validate=Path.home()/".codex/skills/.system/skill-creator/scripts/quick_validate.py"
    for root in TARGETS.values():
        print("설치 검증",root,flush=True)
        for cmd in ([validate,root],[root/"scripts/retopo.py","doctor"]):
            subprocess.run([sys.executable,"-B",*map(str,cmd)],check=True)
        listing=subprocess.check_output([sys.executable,"-B",str(root/"scripts/retopo.py"),"assist","tools"],text=True)
        if not all(op+"(" in listing for op in ("slide_path","rail_strip","open_panel","diagonal")):
            raise RuntimeError("내장 명령 누락")
        if not all((root/"references"/file).is_file() for file in ("body-v10.blend",
                "anatomy/Body-Surface-Atlas.blend","anatomy/Body-Retopology-Atlas.pdf")):
            raise RuntimeError("3D 참고 자료를 확인하세요.")
    print("두 로컬 스킬과 네 편집 명령 검증 완료")


if __name__=="__main__":
    main()
