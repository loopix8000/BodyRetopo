"""Find cross-section loops, profile paths, ridges and valleys from surface normals."""
from collections import defaultdict
from itertools import product
import numpy as np
from raster import inside, unit


def length(x):
    return np.linalg.norm(x,axis=-1)


def blur(p, closed, passes=2):
    data = np.array(p,dtype=float)
    for _ in range(passes):
        v = .25*(np.roll(data,-1,0)+2*data+np.roll(data,1,0))
        if not closed:
            v[0],v[-1] = data[0],data[-1]
        data = v
    return data


def resample(p, closed, spacing):
    raw = np.vstack((p,p[0])) if closed else p
    s = np.r_[0.,length(np.diff(raw[:,:3],axis=0)).cumsum()]
    n = max(6 if closed else 2,int(round(s[-1]/spacing))+(not closed))
    t = np.linspace(0,s[-1],n,endpoint=not closed)
    return np.column_stack([np.interp(t,s,col) for col in raw.T])


def chains(tri, xyz, norms, dot, h):
    # 메시가 공유하는 실제 변 번호로 교차점을 연결한다.
    count = len(xyz)
    sign = dot[tri]>h
    t, k = np.nonzero(sign!=np.roll(sign, -1, axis=1))
    a,b = tri[t,k].astype("int64"),tri[t,(k+1)%3].astype("int64")
    ids = np.minimum(a,b)*count+np.maximum(a,b)
    distinct,indices,keys = np.unique(ids,return_index=True,return_inverse=True)
    a,b = a[indices],b[indices]
    ratio = ((h-dot[a])/(dot[b]-dot[a]))[:,None]
    points = xyz[a]+ratio*(xyz[b]-xyz[a])
    normals = unit(norms[a]+ratio*(norms[b]-norms[a]))
    verts = np.column_stack([points,normals])
    adj = [[] for _ in distinct]
    for p,q in keys.reshape((-1,2)).tolist():
        adj[p].append(q)
        adj[q].append(p)
    used = set()
    order = [i for i,n in enumerate(adj) if len(n)==1]
    order.extend(range(len(adj)))
    for i in order:
        if i in used:
            continue
        path = []
        prev,nxt = None,i
        while nxt is not None and nxt not in used:
            used.add(nxt)
            path.append(nxt)
            nei = adj[nxt]
            target = next((j for j in nei if j!=prev),None)
            prev,nxt = nxt,target
        if len(path)>=2 and all(len(adj[j])<=2 for j in path):
            yield verts[path], nxt==i


def slices(mesh, axis, bounds, step):
    # 삼각형마다 통과한 단면 번호만 모아 고밀도 원형도 한 번씩 순회한다.
    ext = np.array(list(product(*zip(*bounds)))) @ axis
    dot = mesh.xyz.astype(float) @ axis
    start,stop = max(dot.min(),ext.min()),min(dot.max(),ext.max())
    if stop<=start:
        return
    levels = np.arange(start+.499827*step,stop,step)
    if not len(levels):
        return
    projected = dot[mesh.tri]
    first = np.searchsorted(levels,np.min(projected,axis=1),side="right")
    last = np.searchsorted(levels,np.max(projected,axis=1),side="right")
    del projected
    times = last-first
    if int(times.sum())>28000000:
        raise ValueError("Too many section crossings. Increase spacing or reduce the working area.")
    t = np.repeat(np.arange(len(mesh.tri),dtype=np.int32),times)
    which = np.arange(len(t)) + np.repeat(first - (np.cumsum(times)-times),times)
    t = t[np.argsort(which,kind="stable")]
    end = np.cumsum(np.bincount(which,minlength=len(levels)))
    for k,h in enumerate(levels):
        ids = t[end[k-1] if k else 0:end[k]]
        yield h, chains(mesh.tri[ids],mesh.xyz,mesh.normals,dot,h)


def peaks(curve, closed, spacing):
    # 표면 위로 진행한 거리와 법선 변화에서 단면 방향의 부호 있는 법곡률을 근사한다.
    p = curve[:,:3]
    n = unit(blur(curve[:,3:],closed,3))
    tangent = np.roll(p,-2,axis=0) - np.roll(p,2,axis=0)
    dn = np.roll(n,-2,axis=0) - np.roll(n,2,axis=0)
    k = np.sum(dn*tangent,axis=1)/np.maximum(length(tangent)**2,1e-10)*spacing
    k = blur(k,closed)
    magnitude = np.abs(k)
    cand = (magnitude>=np.roll(magnitude,1)) & (magnitude>np.roll(magnitude,-1))
    shoulder = np.sign(k) * (np.roll(k,5)+np.roll(k,-5))*.5
    prominence = magnitude-shoulder
    # 작은 수치 잡음과 균일한 원기둥의 일정한 굴곡은 후보 순위에서 제외한다.
    cand &= (magnitude>.032) & (prominence>.018) & (prominence>magnitude*.09)
    if not closed:
        cand[:7]=False
        cand[-7:]=False
    ids = np.flatnonzero(cand)
    strength = np.sqrt(np.maximum(0,prominence)*magnitude)
    selected = []
    for i in ids[np.argsort(-strength[ids],kind="stable")]:
        if any(min(abs(i-j),len(p)-abs(i-j) if closed else len(p))<5 for j in selected):
            continue
        selected.append(i)
        yield ("ridge" if k[i]>0 else "valley"),p[i],n[i],float(strength[i])


class Tracks:
    def __init__(self, spacing):
        self.active = {}
        self.paths = []
        self.spacing = spacing

    def add(self, key, hits):
        # 3D 거리, 접선 예측과 법선 연속성을 이용한다. 갈라진 두 표면을 임의로 건너뛰지 않는다.
        tracks = self.active.get(key,[])
        choices = []
        if hits:
            positions = np.array([row[0] for row in hits])
            normals = np.array([row[1] for row in hits])
            for i,track in enumerate(tracks):
                pt,normal,_ = track[-1]
                velocity = track[-1][0]-track[-2][0] if len(track)>1 else np.zeros(3)
                delta = positions-pt
                dist = length(delta)
                change = length(delta-velocity)
                cos = normals@normal
                keep = (dist < self.spacing*1.65) & (cos>.48) & (change<self.spacing*1.45)
                for j in np.flatnonzero(keep):
                    choices.append((.65*change[j]+.35*dist[j]+(1-cos[j])*self.spacing,i,j))
        taken,assigned,new = set(),set(),[]
        for _,i,j in sorted(choices):
            if i not in taken and j not in assigned:
                tracks[i].append(hits[j])
                new.append(tracks[i])
                taken.add(i)
                assigned.add(j)
        for i,track in enumerate(tracks):
            if i not in taken:
                self.paths.append((key,track))
        new.extend([hit] for j,hit in enumerate(hits) if j not in assigned)
        self.active[key] = new

    def finish(self):
        for k in list(self.active):
            self.add(k,[])
        return self.paths


def axes(normal):
    w = unit(np.array(normal,dtype=float))
    temp = np.eye(3)[np.abs(w).argmin()]
    u = unit(temp - w*np.dot(temp,w))
    return w,u,np.cross(w,u)


def ring_candidates(series,spacing):
    # 동체 또는 팔다리의 연속 단면에서 둘레 극값과 폭 변화가 지속되는 지점을 우선한다.
    output=[]
    for key,track in series:
        if key!="ring" or len(track)<9:
            continue
        perimeter = np.array([item[2][0] for item in track])
        smooth = blur(perimeter,False,5)
        sides = blur(np.array([item[2][1] for item in track]),False,4)
        for i in range(3,len(track)-3):
            d1,d2 = smooth[i]-smooth[i-3],smooth[i+3]-smooth[i]
            change = abs(d1-d2)/(smooth[i]+1e-9)
            turn = float(np.mean(np.abs(2*sides[i]-sides[i-3]-sides[i+3])))/spacing
            inset = d1<0 and d2>0
            extreme = d1*d2<0
            score = (change*8+turn)*(1.6 if extreme else 1.)*(1.45 if inset else 1.)
            if score<.05:
                continue
            reason = "Perimeter minimum" if inset else "Perimeter maximum" if extreme else "Width change across directions"
            output.append(("ring",score,track[i][2][2],True,reason))
    return output


def sweep(mesh,axis,u,v,bounds,spacing,primary):
    t = Tracks(spacing)
    angles = np.arange(8)*np.pi/4
    dirs = np.cos(angles[:,None])*u + np.sin(angles[:,None])*v
    for h,rows in slices(mesh,axis,bounds,spacing*.48):
        batch = defaultdict(list)
        for raw,closed in rows:
            p=raw[:,:3]
            if len(p)<3 or not inside(p,bounds).any():
                continue
            arc = float(length(np.diff(p,axis=0)).sum()+(length(p[-1]-p[0]) if closed else 0))
            if arc < 4*spacing:
                continue
            c=resample(raw,closed,.22*spacing)
            pts=c[:,:3]
            for key,pos,n,k in peaks(c,closed,spacing):
                if inside(pos,bounds):
                    batch[key].append((pos,n,k))
            if primary and closed:
                dots = pts @ dirs.T
                maxima = np.argmax(dots,axis=0)
                for j,i in enumerate(maxima):
                    if inside(pts[i],bounds):
                        batch[f"sil_{j}"].append((pts[i],c[i,3:],j))
                center=pts.mean(axis=0)
                if inside(pts,bounds).all():
                    batch["ring"].append((center,axis,(arc,dots.max(0),pts)))
        for key in sorted(set(t.active)|set(batch)):
            t.add(key,batch[key])
    tracks=t.finish()
    pool=ring_candidates(tracks,spacing) if primary else []
    for key,track in tracks:
        if key=="ring" or len(track)<8:
            continue
        path=np.array([item[0] for item in track])
        smooth=blur(path,False,5)
        arclen=float(length(np.diff(smooth,axis=0)).sum())
        if arclen<spacing*4:
            continue
        direct=length(path[-1]-path[0])/arclen
        if key.startswith("sil_"):
            score = arclen/spacing * direct
            reason = f"Section extremum at {int(key[4:])*45}°"
            key="silhouette"
        else:
            amplitude=float(np.median([row[2] for row in track]))
            score = np.sqrt(arclen/spacing)*min(1.,amplitude)*direct
            reason = "Across sections · " + ("convex ridge" if key=="ridge" else "concave valley")
        pool.append((key,float(score),smooth,False,reason))
    return pool


def select(pool, spacing, limit):
    # 한 범주가 전체 후보를 독점하지 않도록 종류별로 하나씩 순회한다.
    groups = defaultdict(list)
    for kind,score,path,closed,reason in sorted(pool,key=lambda p:-p[1]):
        groups[kind].append((score,path,closed,reason))
    kept, paths = [],[]
    while len(kept)<limit and any(groups.values()):
        for key in ("ring","silhouette","ridge","valley"):
            if len(kept)>=limit:
                break
            while groups[key]:
                score,path,closed,reason = groups[key].pop(0)
                p = resample(path,closed,spacing*.72)
                delta = np.diff(p,axis=0)
                norm = unit(delta)
                if (length(delta)<.1*spacing).any() or np.any((norm[1:]*norm[:-1]).sum(1)<0):
                    continue
                if any((np.min(length(p[:,None]-q[None,:]),axis=1)<spacing*(2.7 if closed else .8)).mean()>.65
                       for q,c in paths if c==closed):
                    continue
                paths.append((p,closed))
                tag = dict(ring="R",silhouette="S",ridge="C",valley="V")[key]
                kept.append(dict(name=f"{tag}{len(kept)+1:02}",kind=key,reason=reason,
                                 closed=bool(closed),points=p.round(6).tolist()))
                break
    return kept


def suggest(mesh,bounds,axis,spacing,limit):
    w,u,v=axes(axis)
    pool=[]
    for i,(normal,horiz,vert) in enumerate(((w,u,v),(u,v,w),(v,w,u))):
        group=sweep(mesh,normal,horiz,vert,bounds,spacing,i==0)
        pool.extend(group)
        print("Section sweep",i+1,"/ 3 · initial paths",len(group),"found",flush=True)
    return select(pool,spacing,limit)
