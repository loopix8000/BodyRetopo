"""Design body edge flow, edit with the embedded assistant and review each region."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AUX = HERE.parent / "vendor" / "quadloom"


from design import sha as digest


def verify_aux():
    manifest = json.loads((AUX / "ORIGIN.json").read_text(encoding="utf8"))
    for name, expected in manifest["files"].items():
        path = (AUX / name).resolve()
        if not path.is_relative_to(AUX.resolve()) or not path.is_file() or digest(path) != expected:
            raise ValueError("Embedded tool file mismatch. " + name)
    return manifest


def blender():
    binary = os.environ.get("BLENDER_BIN") or shutil.which("blender")
    if not binary and os.name == "nt":
        binary = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Steam/steamapps/common/Blender/blender.exe"
    if not binary or not Path(binary).is_file():
        raise ValueError("Set BLENDER_BIN to the absolute path of the Blender executable.")
    return str(Path(binary).resolve())


def background(script, *args):
    cmd = [blender(), "--background", "--factory-startup", "--disable-autoexec",
           "--python-exit-code", "1", "--python", str(HERE/script), "--"]
    return subprocess.run(cmd + [str(a) for a in args]).returncode


def assistant(args):
    verify_aux()
    sys.path.insert(0, str(AUX/"scripts"))
    from quadloom.session import main as run
    from quadloom import session
    if not Path(session.__file__).resolve().is_relative_to(AUX.resolve()):
        raise ValueError("Check the embedded QuadLoom path.")
    if args and args[0] in ("start", "revive") and not any(x in args for x in ("-h", "--help")):
        os.environ["BLENDER_BIN"] = blender()
    def load_plan(path, mesh):
        from design import read_design, summary
        plan = read_design(path)
        if digest(mesh) != plan["ply_sha256"]:
            raise ValueError("The design and high-poly reference differ.")
        context = summary(plan) + "\nDesign and 3D guides · " + str(path.resolve())
        return dict(path=str(path.resolve()), sha256=digest(path), summary=context)
    if args and args[0] in ("verdict", "export", "critique-llm"):
        print("QuadLoom scores cover the editing round only. Use compare and review for the body assessment.",
              file=sys.stderr)
    cmd = [sys.executable, str(Path(__file__).resolve()), "assist"]
    run(args, prog=subprocess.list2cmdline(cmd) if os.name == "nt" else shlex.join(cmd), design_loader=load_plan)


def main(args):
    if not args or args[0] in ("-h", "--help"):
        print("""Body Retopology · retopo.py COMMAND [OPTIONS]
  inspect / prepare / resume   Inspect inputs and set up a shared coordinate frame
  sections                     Measure cross-sections of the reference
  refs                         Find anatomy plates, surface curves and case studies
  research                     Plan anatomy and topology searches and locate matched views
  suggest                      Propose paths from a sculpt or an artist sample
  adopt                        Add reviewed paths to a new design
  design                       Draft and validate a regional edge flow plan
  preview                      Check regions and 3D paths before building faces
  assist                       Edit one element at a time with embedded QuadLoom
  compare                      Compare silhouettes, heatmaps and highlights
  pose                         Check deformation at frames of an existing rig
  review                       Validate evidence and decisions for each region
  deliver / audit / parts      Save a copy, check topology and inspect regions
  doctor                       Verify the embedded tools and dependencies
Use COMMAND --help for detailed options.""")
        return 0
    action, *tail = args
    if action == "doctor":
        import PIL
        import numpy
        v = verify_aux()
        print(f"Embedded QuadLoom {v['base'][:12]} · {len(v['files'])} files verified\n{AUX}\n"
              f"Blender {blender()}\nNumPy {numpy.__version__} · Pillow {PIL.__version__}")
        return 0
    if action == "assist":
        return assistant(tail)
    if action in ("inspect", "prepare", "resume", "audit", "deliver"):
        return background("body.py", action, *tail)
    if action == "parts":
        return background("parts.py", *tail)
    if action == "sections":
        return subprocess.run([sys.executable, str(HERE/"sections.py"), *tail]).returncode
    if action=="research":
        import research
        return research.main(tail)
    if action=="refs":
        import refs
        return refs.main(tail)
    if action in ("suggest", "adopt"):
        import suggest
        return suggest.main(tail, background) if action=="suggest" else suggest.adopt(tail)
    if action in ("design", "review"):
        import design
        return design.main(action, tail)
    if action in ("preview", "compare", "pose"):
        import visual
        return visual.main(action, tail, background)
    raise ValueError("Unknown command. See retopo.py --help.")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, KeyError, ImportError, RuntimeError) as error:
        sys.exit("Stopped · " + str(error))
