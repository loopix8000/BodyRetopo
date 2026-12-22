"""스킬이 여는 도판과 Blender 장면의 대응을 기록한다."""
import json,sys,html
from pathlib import Path
from notes import TEXT,NAMES
here=Path(__file__).resolve().parent
out=here.parent/"body-retopology/references/anatomy"
catalog=[]
for i in range(2,20):
    title,en,angle,abstract,read,design,pose=TEXT[i]
    catalog.append(dict(number=i-1,title=title,scene=f"{i-1:02} · {title}",angle=angle,
                        file=f"{i:02}.png",labels=NAMES[i],observation=read,design=design,pose=pose))
(out/"catalog.json").write_text(json.dumps(catalog,indent=2,ensure_ascii=False),encoding="utf8")
links="".join(f"""<a href="#{item['number']}" data-id="{item['number']}"><span>{item["number"]:02}</span> {item['title']}</a>""" for item in catalog)
template="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Surface Anatomy · Body Retopology</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#efece5;color:#20303b;font:15px/1.55 "Segoe UI",sans-serif;overflow-wrap:anywhere}main{display:grid;max-width:1420px;margin:auto;grid-template-columns:320px minmax(0,1fr);min-height:100vh}
aside{padding:28px 25px 20px;background:#fbf9f4;border-right:1px solid #cdcfc9}
small{font:700 11px/1.5 system-ui,sans-serif;letter-spacing:1.6px;color:#91492d}
h1{margin:10px 0 8px;font-family:Georgia,serif;letter-spacing:-1px;font-size:30px}
h2{font-size:14px;margin:14px 0;color:#7c402a}p{font-size:13px;color:#5a666d;margin:6px 0 12px}
nav{display:grid;gap:1px;grid-template-columns:1fr;margin-bottom:21px}a{color:#11665f;text-underline-offset:3px}
nav a{text-decoration:none;display:flex;gap:10px;align-items:center;padding:4px 8px;font-size:13px;line-height:1.45;color:inherit}
nav span{font-size:11px;color:#98604c}nav a:hover{background:#e4e9e6}nav [aria-current=true]{color:white;background:#174d51}nav [aria-current=true] span{color:white}
.download{display:block;padding:9px 12px;border:1px solid #afbab4;font-weight:bold;margin-bottom:8px;background:transparent;text-decoration:none}
article{min-width:0;padding:17px;position:sticky;top:0;align-self:start;display:grid;align-content:center;justify-items:center}figure{margin:0;width:100%;height:calc(100vh - 95px);overflow:auto;display:flex;align-items:center;justify-content:center}
img{display:block;width:auto;height:auto;max-height:100%;max-width:100%;object-fit:contain;box-shadow:0px 3px 16px #242c3820;cursor:zoom-in}
figure.zoom{display:block}figure.zoom img{max-width:none;max-height:none;cursor:zoom-out;margin:auto}
section{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-top:12px;width:min(700px,100%)}
button{border:1px solid #bdc3bd;background:#faf7f1;font:inherit;cursor:pointer;color:#24303b;padding:6px 17px}
:focus-visible{outline:3px solid #ba6e42;outline-offset:1px}
@media(max-width:790px){main{display:flex;flex-direction:column}article{order:-1;position:static;align-self:stretch;padding:12px}aside{padding:15px 22px}figure{height:72vh}nav{grid-template-columns:repeat(2,1fr)}nav a{padding:6px 4px}h1{font-size:23px}}
</style>
<main><aside><small>BODY RETOPOLOGY</small><h1>Surface Anatomy</h1>
<p>Compare the structures on the left with the 3D curves on the right. Follow the numbered colors from bone and muscle to the surface.</p>
<nav>__LINKS__</nav>
<a class="download" href="Body-Surface-Atlas.blend">Open in Blender</a>
<a class="download" href="Body-Retopology-Atlas.pdf">Read the PDF</a>
<p>Select a scene in Blender to switch the camera and Bézier curves. The reference model has no rig.</p>
<p><a href="https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html">BodyParts3D</a> · <a href="https://www.blender.org/download/demo-files/">Human Base Meshes</a> · <a href="Sources.md">Credits</a></p></aside>
<article><figure id="sheet"><img id="page" tabindex="0" role="button" src="02.png" alt="Body proportions"></figure>
<section><button id="prev">← Previous</button><a id="title" href="02.png">Body proportions</a><button id="next">Next →</button></section></article></main>
<script>
const plates=__DATA__,links=document.querySelectorAll('nav a'),el=id=>document.getElementById(id);
function index(){let n=Number(location.hash.slice(1));return Number.isInteger(n)&&n>=1&&n<=plates.length?n-1:0}
function show(){let i=index(),item=plates[i];links.forEach((a,j)=>a.setAttribute("aria-current",j===i));el("page").src=item.file;
el("page").alt=item.title+" · "+item.labels.join(", ");el("title").href=item.file;el("title").textContent=item.scene;
el("sheet").classList.remove("zoom");document.title=item.title+" · Surface Anatomy"}
function shift(delta){location.hash=(index()+delta+plates.length)%plates.length+1}
el("page").onclick=()=>el("sheet").classList.toggle("zoom");el("page").onkeydown=e=>{if(e.key==="Enter")el("page").click()};
el("prev").onclick=()=>shift(-1);el("next").onclick=()=>shift(1);
onkeydown=e=>{if(e.key==="ArrowLeft")shift(-1);if(e.key==="ArrowRight")shift(1);if(e.key==="Escape")el("sheet").classList.remove("zoom")};
onhashchange=show;show()
</script></html>"""
(out/"index.html").write_text(template.replace("__LINKS__",links).replace("__DATA__",json.dumps(catalog,ensure_ascii=False)),encoding="utf8")
print("도판 목차",len(catalog),"개")
