"""Validate regional edge flow intent and review evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

INTENT = ("anatomy", "path", "shading", "rigging", "test_pose", "choice")
OBSERVE = ("anatomy", "silhouette", "shading", "flow", "reason")
STRUCTURE = ("multi_face_edges", "loose_edges", "loose_vertices", "nonmanifold_vertices",
             "winding_conflicts", "zero_edges", "degenerate_faces", "intersections_excluding_shared_vertices")
GLOBAL = "Whole body"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, obj):
    with Path(path).open("x", encoding="utf8") as fp:
        json.dump(obj, fp, indent=2, ensure_ascii=False, allow_nan=False)
        fp.write("\n")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def filled(text):
    return isinstance(text, str) and text.strip().lower() not in ("", "-", "...", "tbd", "todo", "미정")


def vector(p):
    return isinstance(p, list) and len(p) == 3 and all(type(x) in (float, int) and math.isfinite(x) for x in p)


def box(bounds, label):
    if not (isinstance(bounds, list) and len(bounds) == 2 and all(vector(b) for b in bounds)
            and all(a < b for a, b in zip(*bounds))):
        raise ValueError(label + " needs [minimum XYZ, maximum XYZ] in work coordinates.")


def check_references(region):
    # 후보 URL이나 검색 결과를 관찰 기록으로 승격하지 않는다. 이전 설계 파일도 계속 읽는다.
    entries = region.get("references", [])
    name = region["name"]
    if not isinstance(entries, list) or not isinstance(region.get("reference_gaps", ""), str):
        raise ValueError(name + " needs a list of references and a text note for gaps.")
    for e in entries:
        if not isinstance(e, dict) or e.get("kind") not in ("anatomy", "topology"):
            raise ValueError(name + " needs an anatomy or topology reference.")
        if e.get("decision") not in ("adapt", "reject"):
            raise ValueError(name + " needs an adapt or reject decision for each inspected reference.")
        for key in ("source", "locator", "observed", "transfer", "test"):
            if not filled(e.get(key)):
                raise ValueError(name + " needs a reference field · " + key)
        source = e["source"]
        url = urlsplit(source)
        local = source.startswith("local:") and filled(source[6:])
        web = (source.startswith("https://") and url.hostname and url.username is None
               and not any(c.isspace() for c in source))
        if not (local or web) or any(ord(c)<32 for c in source):
            raise ValueError(name + " needs a direct HTTPS source or a local: study label.")


def research_notes(plan):
    return {r["name"]: dict(references=r.get("references", []), gaps=r.get("reference_gaps", ""))
            for r in plan["regions"] if r.get("references") or r.get("reference_gaps")}


def read_design(path, frame=None):
    plan = read(path)
    if not isinstance(plan, dict) or plan.get("schema") != 1 or not filled(plan.get("scope")):
        raise ValueError("Set the schema and scope of the design.")
    if not filled(plan.get("constraints")) or type(plan.get("pose_required")) is not bool:
        raise ValueError("Specify constraints and set pose_required to true or false.")
    if not isinstance(plan.get("ply_sha256"), str) or len(plan["ply_sha256"]) != 64:
        raise ValueError("The reference hash from prepare is required.")
    if frame and plan["ply_sha256"] != frame["ply_sha256"]:
        raise ValueError("The design hash does not match the reference. Check the coordinate frame.")
    if "crop" in plan:
        box(plan["crop"], "Detail crop")
    regions = plan.get("regions")
    if not isinstance(regions, list) or not regions:
        raise ValueError("Name at least one region to inspect.")
    seen = {GLOBAL, "전체"}
    for r in regions:
        name = r.get("name") if isinstance(r, dict) else None
        if not filled(name) or name.strip() in seen or name.strip() != name:
            raise ValueError("Use unique, trimmed region names. Whole body is reserved.")
        seen.add(name)
        check_references(r)
        box(r.get("bounds"), name)
        if frame and any(b <= c or a >= d for a,b,c,d in zip(*r["bounds"], *frame["work_bounds"])):
            raise ValueError(name + " lies outside the reference bounds.")
        missing = [k for k in INTENT if not filled(r.get(k))]
        if missing:
            raise ValueError(name + " needs a design rationale for " + ", ".join(missing))
        for g in r.get("guides", []):
            pts = g.get("points", [])
            if (not filled(g.get("name")) or len(pts) < (3 if g.get("closed") else 2)
                    or not all(vector(p) for p in pts) or len(set(map(tuple,pts))) != len(pts)):
                raise ValueError(name + " needs named 3D paths with distinct points.")
    return plan


def summary(plan):
    lines = [f"Edge flow design · {plan['scope']} · {plan['constraints']}"]
    for r in plan["regions"]:
        lines.append(f"{r['name']} · {r['anatomy']} / {r['path']} / {r['shading']} / "
                     f"{r['rigging']} / {r['test_pose']} / {r['choice']}")
        for e in r.get("references", []):
            lines.append(f"  {e['kind']} · {e['decision']} · {e['observed']} / {e['transfer']} / Test · {e['test']}")
        if r.get("reference_gaps"):
            lines.append("  Unverified · " + r["reference_gaps"])
    return "\n".join(lines)


def template(frame, names):
    return dict(schema=1, scope="", constraints="", pose_required=False, ply_sha256=frame["ply_sha256"],
                regions=[dict(name=name, bounds=None, guides=[], references=[], reference_gaps="",
                              **dict.fromkeys(INTENT, "")) for name in names])


def review_form(report, report_path):
    notes = dict(report_sha256=sha(report_path), budget="", preserved="", untested_motion="",
                regions={name: dict.fromkeys(OBSERVE, "") | dict(decision="pending", evidence=[], motion="",
                                                               motion_decision="pending", motion_evidence=[])
                         for name in report["regions"]})
    for name, study in report.get("research", {}).items():
        if study["references"]:
            notes["regions"][name]["reference_check"] = ""
    return notes


def assess(report_path, notes_path, pose_path=None):
    report, notes = read(report_path), read(notes_path)
    if report.get("kind") != "compare" or sha(report_path) != notes.get("report_sha256"):
        raise ValueError("Check that the notes belong to this comparison report.")
    if not isinstance(notes.get("regions"), dict) or set(report["regions"]) != set(notes["regions"]):
        raise ValueError("Review the whole body and every region in the design.")
    problems, pending, motion_pending, frames_seen, frames_unseen = [], [], [], {}, {}
    candidate = report["meshes"]["candidate"]
    for label in ("budget", "preserved"):
        if not filled(notes.get(label)):
            pending.append("Review the face budget and protected boundaries · " + label)
    for key in STRUCTURE:
        count = candidate.get("audit", {}).get(key)
        if count is None:
            pending.append("Structural check required · " + key)
        elif count:
            problems.append(f"Structural issue · {key} {count}")
    pose = read(pose_path) if pose_path else None
    if pose and (pose.get("kind") != "pose" or pose.get("design_sha256") != report["design_sha256"]
                 or any(pose["meshes"]["candidate"][key] != candidate[key] for key in ("sha256", "name"))):
        raise ValueError("The pose report uses a different file, object or design.")
    if pose:
        for frame, audit in pose["audits"].items():
            if not audit:
                pending.append(f"Frame {frame} needs a structural check.")
            for key in STRUCTURE:
                if audit.get(key):
                    problems.append(f"Frame {frame} · structural issue · {key} {audit[key]}")
    for name, r in notes["regions"].items():
        if r.get("decision") == "revise":
            problems.append(name + " needs revision")
        elif r.get("decision") != "keep":
            pending.append(name + " awaits a decision")
        for key in OBSERVE:
            if not filled(r.get(key)):
                pending.append(name + " needs an observation for " + key)
        if report.get("research", {}).get(name, {}).get("references") and not filled(r.get("reference_check")):
            pending.append(name + " needs a comparison of the reference decision with the target result.")
        # 통계가 있어도 실제로 본 각도와 그림을 명시해야 한다.
        observed = r.get("evidence")
        allowed = report["regions"][name]["images"]
        if not isinstance(observed, list) or not observed or any(
                img not in allowed or not (report_path.parent/img).is_file() for img in observed):
            pending.append(name + " has no verified comparison image.")
        if not report["regions"][name]["samples"]:
            pending.append(name + " has no view with common surface samples.")
        if r.get("motion_decision") == "revise":
            problems.append(name + " needs pose revision")
        if not pose:
            motion_pending.append(name)
            continue
        motion = pose["regions"][name]
        frames = [key for key, data in motion["per_frame"].items()
                  if data["bones_moved"] and data["local_change"]]
        frames_seen[name] = list(map(int,frames))
        frames_unseen[name] = [int(k) for k in motion["per_frame"] if k not in frames]
        if not frames or not filled(r.get("motion")):
            motion_pending.append(name)
            continue
        seen = r.get("motion_evidence", [])
        if (r.get("motion_decision") != "keep" or not isinstance(seen, list) or
                not all(any(img in motion["images"] and img.startswith(f"pose_{frame}_")
                            and (pose_path.parent/img).is_file() for img in seen) for frame in frames)):
            motion_pending.append(name)
    if motion_pending and not filled(notes.get("untested_motion")):
        pending.append("Record the untested movements and remaining risks.")
    if report["pose_required"] and motion_pending:
        pending.append("Required pose review is incomplete.")
    status = ("Revision required" if problems else "Review pending" if pending else
              "Static review complete" if motion_pending else "Static and recorded pose review complete")
    return dict(status=status, problems=problems, pending=pending, motion_unverified=motion_pending,
                motion_observed_frames=frames_seen, motion_unobserved_frames=frames_unseen,
                report_sha256=sha(report_path), notes_sha256=sha(notes_path),
                pose_sha256=sha(pose_path) if pose_path else None, candidate_sha256=candidate["sha256"])


def main(action, args):
    ap = argparse.ArgumentParser(prog="retopo.py " + action, description=__doc__)
    if action == "design":
        ap.add_argument("--prepared", type=Path, required=True, help="Output directory from prepare")
        group = ap.add_mutually_exclusive_group(required=True)
        group.add_argument("--init", type=Path, help="New design JSON")
        group.add_argument("--check", type=Path, help="Existing design JSON to check")
        ap.add_argument("--regions", nargs="+", default=["Working region"], help="Region names for the new design")
        a = ap.parse_args(args)
        f = read(a.prepared / "frame.json")
        if sha(a.prepared / "high.ply") != f["ply_sha256"]:
            raise ValueError("The reference PLY has changed.")
        if a.init:
            write(a.init, template(f, a.regions))
            print("Design draft", a.init, "· Work bounds", f["work_bounds"])
            print("Before placing guides, use research --design", a.init, "and inspect the sources.")
        else:
            print(summary(read_design(a.check, f)))
        return 0
    ap.add_argument("--report", type=Path, required=True, help="report.json from compare")
    ap.add_argument("--notes", type=Path, required=True, help="Completed review notes")
    ap.add_argument("--pose-report", type=Path, help="Pose report for this candidate")
    ap.add_argument("--output", type=Path, help="New file for the review decision")
    a = ap.parse_args(args)
    result = assess(a.report, a.notes, a.pose_report)
    if a.output:
        write(a.output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["problems"] or result["pending"] else 0
