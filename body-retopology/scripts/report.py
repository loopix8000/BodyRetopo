"""Build a local HTML report for regional review."""
from html import escape
from pathlib import Path

from design import read

TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Edge flow review</title>
<style>
*{box-sizing:border-box}body{background:#101925;color:#eef3f7;margin:0;font:15px/1.65 "Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:1440px;margin:auto;padding:24px clamp(14px,3vw,48px) 32px}
h1{font-size:clamp(22px,3vw,32px);margin:4px 0 2px;letter-spacing:-1px}
small{font:700 12px/1.4 system-ui,sans-serif;letter-spacing:1.7px;color:#65ddcf}
p{margin:3px 0 12px;color:#b5c6d5}b{color:#f8f5e9}h2{margin:25px 0 8px;font-size:20px}
header,nav,.linkrow{display:flex;align-items:center;justify-content:space-between;gap:10px 16px;flex-wrap:wrap}
nav{border-top:1px solid #35465c;padding:15px 0 10px;margin-top:16px}
label{display:inline-flex;align-items:center;gap:8px;margin:3px 10px 3px 0;color:#bdd0e0}
select,button{background:#1f3045;border:1px solid #3b5267;border-radius:7px;font:inherit;color:#f4f6f8;padding:6px 12px;cursor:pointer}
button[aria-pressed=true]{background:#88e3d3;border-color:#88e3d3;color:#0c2b30;font-weight:700}
button{margin-right:5px}select:focus-visible,button:focus-visible,a:focus-visible{outline:3px solid #f7c16b}
figure{margin:0;background:#141e2d;border:1px solid #304055;border-radius:8px;overflow:auto;padding:6px}
img{width:100%;display:block;object-fit:contain;max-height:72vh;margin:auto;cursor:zoom-in}
img.full{width:auto;max-height:none;cursor:zoom-out}
small.note,.note{font-size:13px;color:#a9bfce;letter-spacing:0}a{color:#87e2d4;text-underline-offset:3px}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;white-space:nowrap}
th,td{padding:9px 14px;border-bottom:1px solid #354356;text-align:right}th:first-child,td:first-child{text-align:left}
thead th{background:#172638;color:#bcdbdf;font-weight:600}tbody th{font-weight:500}
td span{color:#a5b8c9}tbody tr:hover{background:#1c3043}footer{border-top:1px solid #354356;margin-top:16px;padding-top:14px}
[hidden]{display:none!important}@media(max-width:680px){main{padding:14px}nav{margin-top:6px}select,button{font-size:14px;padding:6px 9px}
body{font-size:14px}th,td{padding:8px}.scroll{margin-bottom:8px}}
</style></head>
<body><main>
<header><div><small>BODY RETOPOLOGY &nbsp; / &nbsp; EDGE FLOW DESIGN</small><h1>Edge flow review</h1></div>
<a href="report.json">Raw measurements</a></header>
<p>__SCOPE__</p>
<div>__COUNTS__</div>
<nav><div id="tabs">__TABS__</div><div>__SELECTS__</div></nav>
<figure><img id="panel" tabindex="0" role="button" aria-pressed="false" alt="Matched body views" src="__FIRST__"></figure>
<div class="linkrow"><p class="note">Select the image to see it at full resolution.</p><a id="file" href="__FIRST__">Open image</a></div>
__TABLES__
<footer class="note">__FOOT__</footer>
</main><script>
const get=id=>document.getElementById(id),panel=get("panel");
function update(){
  const mode=document.querySelector("button[aria-pressed=true]").value,angle=get("angle").value;
  const key=mode+"_"+(get("level")?get("level").value:"")+angle+".png";
  panel.classList.remove("full");panel.setAttribute("aria-pressed","false");
  panel.src=key;get("file").href=key;panel.alt=document.querySelector("button[aria-pressed=true]").textContent+" "+angle+"°";
  document.querySelectorAll("[data-view]").forEach(el=>el.hidden=el.dataset.view!==angle);
  document.querySelectorAll("[data-frame]").forEach(el=>el.hidden=el.dataset.frame!==mode)
}
document.querySelectorAll("select").forEach(el=>el.onchange=update);
document.querySelectorAll("button").forEach(el=>el.onclick=()=>{
  document.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(el===b)));update()
});
panel.onclick=()=>panel.setAttribute("aria-pressed",String(panel.classList.toggle("full")));
panel.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();panel.click()}};
update();
</script></body></html>"""


def num(v):
    return "—" if v is None else f"{v:.4f}"


def table(cols, rows, first="Region"):
    heads = "".join("<th scope='col'>"+c+"</th>" for c in cols)
    body = []
    for label, values in rows:
        data = "".join("<td>"+str(x)+"</td>" for x in values)
        body.append(f"<tr><th scope='row'>{escape(label)}</th>{data}</tr>")
    return ("<div class='scroll'><table><thead><tr><th>"+escape(first)+"</th>"+heads+"</tr></thead><tbody>"+
            "".join(body)+"</tbody></table></div>")


def compare_table(r, angle=None):
    keys = ["silhouette_xor_pct","mean_abs_depth","luminance_rms_pct","local_rms_pct"]
    rows = []
    for name,record in r["regions"].items():
        rec = record["per_view"][str(angle)] if angle is not None else record
        def field(key):
            value = num(rec["candidate"][key])
            if "baseline" in rec:
                value = "<span>"+num(rec["baseline"][key])+" → </span>"+value
            return value
        rows.append((name,[f"{rec['candidate']['samples']:,}"]+[field(k) for k in keys]))
    return table(["Shared pixels","Silhouette mismatch (%)","Mean depth error","Lighting RMS (%)","Local contrast RMS (%)"],rows)


def research_panel(report):
    if not report.get("research"):
        return ""
    out = ["<h2>Reference decisions</h2><p>These are design hypotheses. Check the images above before accepting them.</p>"]
    for name, study in report["research"].items():
        out.append(f"<details><summary><b>{escape(name)}</b></summary>")
        for e in study["references"]:
            source = escape(e["source"])
            if source.startswith("https://"):
                source = f'<a rel="noreferrer noopener" href="{source}">{source}</a>'
            out.append(f'<p><small>{escape(e["kind"])} · {escape(e["decision"])}</small><br>'
                       f'{source} · {escape(e["locator"])}<br>'
                       f'<b>Observation</b> · {escape(e["observed"])}<br>'
                       f'<b>Target decision</b> · {escape(e["transfer"])}<br>'
                       f'<b>Test</b> · {escape(e["test"])}</p>')
        if study["gaps"]:
            out.append("<p>Unverified · "+escape(study["gaps"])+"</p>")
        out.append("</details>")
    return "".join(out)


def html_report(path):
    r = read(path)
    kind = r["kind"]
    levels = ""
    foot = ""
    def counts(key):
        m = r["meshes"][key]
        c = m["counts"]
        return f"{c['quads']:,} quads · {c['triangles']:,} triangles · {c['triangulated']:,} triangle equivalents"
    if kind=="compare":
        tabs = [("flow","Edge flow"),("maps","Heatmaps"),("lights","Highlights")]
        if r.get("crop"):
            levels = '<label>Framing<select id="level"><option value="detail_">Detail</option><option value="">Full body</option></select></label>'
        has_baseline = "baseline" in r["meshes"]
        intro = (f"Baseline {counts('baseline')} &nbsp; → &nbsp; " if has_baseline else "") + f"<b>Candidate {counts('candidate')}</b>"
        tables = "<h2>Regions across all views</h2><p>" + (
            "Baseline → candidate. " if has_baseline else "") + (
            "Each value measures the difference from the reference. Totals exclude detail views.</p>")+compare_table(r)
        tables += "".join(f'<section data-view="{v:03}"><h2>Selected view · {v}°</h2>{compare_table(r,v)}</section>'
                           for v in r["angles"])
        foot = ("Depth is measured along the camera axis in work units. Lighting and local contrast use five light positions. "
                "Inspect occlusion and intended folds before diagnosing a defect. Use posed frames to check motion.")
    elif kind=="pose":
        tabs = [(f"pose_{t}", f"Frame {t}") for t in r["frames"][1:]]
        intro = f"Rest frame {r['frames'][0]} · {counts('candidate')}"
        tables = ""
        for t in r["frames"][1:]:
            rows = []
            for name,v in r["regions"].items():
                result = v["per_frame"][str(t)]
                evidence = "Motion detected" if result["bones_moved"] and result["local_change"] else "Unverified"
                rows.append((name,[result["edges"],num(result["low_p05_pct"]),num(result["high_p95_pct"]),evidence]))
            tables += f'<section data-frame="pose_{t}"><h2>Edge length change · Frame {t}</h2>' + table(
                ["Edges measured","5th percentile (%)","95th percentile (%)","Status"],rows)+"</section>"
        foot = "Changes in bone positions and edge length help locate areas to inspect. Check volume, folds and intersections in the actual pose."
    elif kind=="suggest":
        tabs=[("suggest","Proposed paths")]
        stat=r["stats"]
        intro=(f"Sample paths {stat['artist']} · Section loops {stat['ring']} · Profiles {stat['silhouette']} · "
               f"Ridges {stat['ridge']} · Valleys {stat['valley']}")
        if r["sample"]:
            info=r["sample"]["graph_after"]
            intro+=f"<br>Sample edges {info['edges']} · Junctions {info['junctions']} · Open ends {info['ends']}"
        rows=[(g["name"],[escape(g["reason"]),"Loop" if g["closed"] else "Open path",
                           len(g["points"]), "Check fit" if g["review"] else "Pending review"])
              for g in r["guides"]]
        tables="<h2>Paths for review</h2>"+table(["Source","Shape","Points","Status"],rows,"Path")
        foot='These 3D guides contain no faces. Review the surface and joint motion before selecting a path. &nbsp; <a href="guides.obj">Guides in world space (OBJ)</a>'
    else:
        g = r["guides"]
        tabs = [("preview","3D guides")]
        intro = f"Paths {len(g['lines'])} · Components {g['components']} · Open ends {len(g['ends'])}"
        tables = ""
        foot = "Paths meet at shared 3D coordinates. Check separate loops and intended endpoints against actual openings."
    if kind in ("compare", "pose"):
        foot += ' &nbsp; <a href="measurements.csv">Measurements (CSV)</a>'
    keys = dict(TABS="".join(f'<button value="{k}" aria-pressed="{str(i==0).lower()}">{escape(v)}</button>'
                             for i,(k,v) in enumerate(tabs)),
                SCOPE=escape(r["scope"]),COUNTS=intro,FOOT=foot,TABLES=tables+research_panel(r))
    options = "".join(f'<option value="{i:03}">{i}°</option>' for i in r["angles"])
    keys["SELECTS"] = levels + f'<label>Angle<select id="angle">{options}</select></label>'
    keys["FIRST"] = tabs[0][0]+"_"+("detail_" if levels else "") +f"{r['angles'][0]:03}.png"
    page = TEMPLATE
    for key,val in keys.items():
        page = page.replace("__"+key+"__",val)
    with Path(path).with_name("index.html").open("x",encoding="utf8") as out:
        out.write(page)
