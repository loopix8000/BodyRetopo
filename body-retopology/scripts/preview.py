"""Preview 3D guide junctions and turns before building faces."""
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

from raster import Camera, View, font, inside, sheet, unit


COLORS = ("#f3a967","#61dcd0","#ff88a3","#9db1ff","#ebe091","#91dc86","#e69de0","#7cc1ff")


def connections(plan):
    adj = defaultdict(set)
    lines = []
    for r in plan["regions"]:
        for g in r.get("guides",[]):
            path = [tuple(p) for p in g["points"]]
            closed = g.get("closed",False)
            if closed:
                path.append(path[0])
            for p,q in zip(path,path[1:]):
                adj[p].add(q)
                adj[q].add(p)
            d = unit(np.diff(path,axis=0).astype(float))
            if closed:
                d = np.concatenate((d,d[:1]))
            cosines = np.sum(d[1:]*d[:-1],axis=1)
            turn = np.rad2deg(np.arccos(np.clip(cosines,-1,1)))
            lines.append(dict(name=g["name"],region=r["name"],segments=len(path)-1,closed=closed,
                              largest_turn_deg=float(turn.max()) if len(turn) else None,
                              inspect_at=path[int(turn.argmax())+1] if len(turn) else None))
    remaining = set(adj)
    components = 0
    while remaining:
        stack = [remaining.pop()]
        components += 1
        while stack:
            adjacent = adj[stack.pop()] & remaining
            remaining -= adjacent
            stack.extend(adjacent)
    return dict(lines=lines,components=components,vertices=len(adj),edges=sum(map(len,adj.values()))//2,
                ends=[list(p) for p in adj if len(adj[p])==1])


def preview(a,frame,plan,mesh,output):
    graph = connections(plan)
    output.update(meshes={"reference":mesh.meta},guides=graph,images=[])
    bounds = plan.get("crop",frame["work_bounds"])
    for angle in a.angles:
        view = View(Camera(bounds,angle,a.size),mesh)
        overlay = view.shade()
        tinted = np.asarray(overlay).copy()
        for i,r in enumerate(plan["regions"]):
            color = COLORS[i%len(COLORS)]
            rgb = np.array(list(bytes.fromhex(color[1:])))
            region = view.mask & inside(view.xyz,r["bounds"])
            tinted[region] = tinted[region]*.4 + rgb*.6
            for guide in r.get("guides",[]):
                pts = guide["points"]
                pts = pts + pts[:1] if guide.get("closed") else pts
                screen = view.cam.project(np.asarray(pts))
                view.draw_segments(overlay,np.stack([screen[:-1],screen[1:]],axis=1),color,3)
        graph_img = Image.fromarray(tinted)
        # 각 구역을 같은 색으로 식별한다. 겹친 영역의 측정은 따로 수행한다.
        path = a.output/f"preview_{angle:03}.png"
        sheet([[view.shade(),graph_img,overlay,view.shade(.7)]],
              ["Left light","Regions","3D guides" if graph["lines"] else "No guides","Right light"],
              f"Edge flow review   /   {angle:03}°",
              "Junctions require matching 3D positions. Check hidden paths from another angle.",
              path)
        with Image.open(path) as image:
            legend = Image.new("RGB",(image.width,image.height+28*len(plan["regions"])),"#141e2d")
            legend.paste(image,(0,0))
            draw = ImageDraw.Draw(legend)
            for i,r in enumerate(plan["regions"]):
                y = image.height + i*28 - 12
                draw.rectangle((15,y,27,y+12), fill=COLORS[i%len(COLORS)])
                draw.text((38,y-4), r["name"], font=font(15), fill="#e1e8ed")
        legend.save(path)
        output["images"].append(path.name)
    print("3D guides",len(graph["lines"]),"· Components",graph["components"],"· Open ends",len(graph["ends"]),"")
