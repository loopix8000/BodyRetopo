"""설치되는 파일과 문서·그림 출처만 묶고 압축 파일에서 각 항목을 다시 검사한다."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
import subprocess
import re
import hashlib
from install_local import files
from bundle import ROOT, REPO, SKILL, package, git


def put(data, path, value):
    key=Path(path).as_posix()
    if key.startswith("/") or ".." in Path(key).parts or ".git" in Path(key).parts or ".env" in key:
        raise ValueError("제외할 경로입니다. "+key)
    data[key]=value


def main():
    package(check=True)
    dest=ROOT/"output/Body-Retopology-local.zip"
    dest.parent.mkdir(exist_ok=True,parents=True)
    data={}
    for name,content in files("codex"):
        put(data,Path("body-retopology")/name,content)
    for file in (ROOT/"docs/cards").iterdir():
        if file.suffix in (".csv",".png"):
            put(data,file.relative_to(ROOT),file.read_bytes())
    for language in ("en","ko","ja","zh-CN"):
        for plate in ("shade","budget","elbow"):
            relative=f"docs/workflow/{plate}-{language}.png"
            put(data,relative,(ROOT/relative).read_bytes())
    for name in ("elbow.png","silhouette.csv"):
        relative="docs/workflow/"+name
        put(data,relative,(ROOT/relative).read_bytes())
    for name in ("README.md","README.ko.md","README.ja.md","README.zh-CN.md"):
        put(data,name,(ROOT/name).read_bytes())
    put(data,"QuadLoom/LICENSE",(REPO/"LICENSE").read_bytes())
    put(data,"QuadLoom/local.patch",git("diff","--binary","--no-ext-diff","HEAD","--","skills/quadloom"))
    version=git("rev-parse","HEAD").decode().strip()
    note=(f"Local fork of AidenZhao/QuadLoom at {version}.\n"
          "local.patch records the changes relative to that commit. The runtime is bundled in body-retopology/vendor/quadloom.\n"
          "Use the complete body-retopology folder. No separate installation or patch step is needed.\n")
    put(data,"QuadLoom/ORIGIN.txt",note.encode("utf8"))
    # 두 실행 환경의 설명서 중 루트 경로를 정하는 줄만 다르다.
    claude=dict(files("claude"))
    put(data,"Claude-Code/run.md",claude[Path("references/run.md")])
    readme=("Body Retopology | Local edition\n\n"
            "English     README.md\n한국어      README.ko.md\n日本語      README.ja.md\n简体中文    README.zh-CN.md\n\n"
            "Open body-retopology/references/anatomy/index.html to browse the atlas without installing the skill.\n"
            "In Body-Surface-Atlas.blend, switch scenes to inspect the camera and the editable Bézier curves for each plate.\n\n"
            "Codex. Copy the body-retopology folder into the active Codex skills folder.\n"
            "Claude Code. Copy body-retopology into the active Claude Code skills folder, then use Claude-Code/run.md "
            "as references/run.md inside the Claude Code copy.\n"
            "Use Blender, Python 3.10 or later, NumPy and Pillow. Run python scripts/retopo.py doctor from the installed skill folder.\n"
            "See the source credits in references/anatomy/Sources.md inside the skill and the QuadLoom license.\n")
    put(data,"START-HERE.txt",readme.encode("utf-8-sig"))
    for name,blob in data.items():
        if name.endswith(".md") and not name.startswith(("Claude-Code","body-retopology/vendor/")):
            for pair in re.findall(r'\]\(([^)]+)\)|src="([^"]+)"',blob.decode("utf8")):
                path=(pair[0] or pair[1]).split("#")[0]
                if path.startswith("https://") or not path:
                    continue
                norm=(ROOT/name).parent.joinpath(path).resolve().relative_to(ROOT).as_posix()
                if norm=="QuadLoom":
                    continue
                assert norm in data,(name,norm)
    hashes={name:hashlib.sha256(blob).hexdigest() for name,blob in data.items()}
    put(data,"checksums.json",(json.dumps(hashes,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    with ZipFile(dest,"w",compression=ZIP_DEFLATED,compresslevel=5) as z:
        for name,blob in data.items():
            z.writestr(name,blob)
    with ZipFile(dest) as z:
        assert z.testzip() is None
        assert set(z.namelist())==set(data)
        assert all(hashlib.sha256(z.read(name)).hexdigest()==digest for name,digest in hashes.items())
    print("압축 파일 대조 완료",dest,len(data),"항목",dest.stat().st_size,"바이트")


if __name__=="__main__":
    main()
