"""로컬 포크에서 실행에 필요한 추적 파일만 바디 스킬로 옮긴다."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "QuadLoom"
SKILL = ROOT / "body-retopology"
VENDOR = SKILL / "vendor" / "quadloom"


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def runtime():
    prefix = Path("skills/quadloom")
    yield REPO/"LICENSE", Path("LICENSE")
    yield REPO/prefix/"SKILL.md", Path("GUIDE.md")
    for line in git("ls-files", "--", prefix.as_posix()).decode().splitlines():
        name = Path(line).relative_to(prefix)
        if ((name.parts[0] == "roles" and name.suffix == ".md")
            or (name.parts[0] == "scripts" and name.suffix == ".py")
            or name.as_posix() == "references/cli.md"):
            yield REPO/line, name


def package(check=False):
    version = git("rev-parse", "HEAD").decode().strip()
    files = {}
    for source, name in runtime():
        if source.is_symlink() or not source.is_file():
            raise ValueError("포크의 파일을 확인하세요. " + str(source))
        dest = VENDOR / name
        if not check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        if dest.read_bytes() != source.read_bytes():
            raise ValueError("동기화가 필요합니다. " + str(name))
        files[name.as_posix()] = hashlib.sha256(dest.read_bytes()).hexdigest()
    info = dict(upstream="https://github.com/AidenZhao/QuadLoom", base=version,
                branch=git("branch", "--show-current").decode().strip(),
                license="MIT", changes="Four local mesh edits, Windows bridge timeout, design and review guidance by role", files=files)
    manifest = VENDOR / "ORIGIN.json"
    if not check:
        manifest.write_text(json.dumps(info, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    if json.loads(manifest.read_text(encoding="utf8")) != info:
        raise ValueError("포크의 이력 또는 파일이 다릅니다.")
    extra = [p.relative_to(VENDOR) for p in VENDOR.rglob("*") if p.is_file() and
             p != manifest and p.relative_to(VENDOR).as_posix() not in files and p.suffix != ".pyc"]
    if extra:
        raise ValueError("묶음에서 제외할 파일이 있습니다. " + str(extra))
    print(f"내장 QuadLoom {version[:12]} 기준 {len(files)}개 파일이 일치합니다.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="변경 없이 대조만 합니다.")
    package(parser.parse_args().check)
