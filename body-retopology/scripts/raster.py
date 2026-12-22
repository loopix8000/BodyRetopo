"""공통 직교 카메라, 삼각형 깊이 버퍼, 법선과 반사광을 사용하는 화면 공간 검사."""
from itertools import product
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


class Mesh:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as data:
            for name in ("xyz", "tri", "normals", "loops", "edges", "flags"):
                setattr(self, name, data[name])
            self.meta, self.bones = json.loads(str(data["meta"])), json.loads(str(data["bones"]))


def inside(points, box):
    if box is None:
        return np.ones(points.shape[:-1], bool)
    return np.all((points >= box[0]) & (points <= box[1]), axis=-1)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-15)


def light(n, azimuth):
    # 같은 정사영에서 광원 하나만 이동한다. 자체 그림자와 재질은 사용하지 않는다.
    direction = np.array([azimuth, .42, .85], dtype="f")
    key = unit(direction)
    half = unit(key + np.array([0,0,1], dtype="f"))
    diffuse = np.clip(n @ key, 0, 1)
    shine = np.clip(n @ half, 0, 1) ** 60
    return (.18 + .47 * diffuse + .35 * shine).astype("f")


class Camera:
    def __init__(self, bounds, angle, size):
        a = math.radians(angle)
        s, c = math.sin(a), math.cos(a)
        self.matrix = np.array([[c,0,s],[s,0,-c],[0,1,0]], dtype="f")
        self.center = np.mean(bounds, axis=0).astype("f")
        corners = np.asarray(list(product(*zip(*bounds)))) - self.center
        width, height, _ = np.ptp(corners @ self.matrix, axis=0)
        self.scale = size * .93 / max(width, height)
        self.w, self.h = (max(96, int(round(d * self.scale / .93))) for d in (width, height))
        self.origin = np.array([(self.w-1)*.5, (self.h-1)*.5, 0], dtype="f")
        self.ratio = np.array([self.scale, -self.scale, 1], dtype="f")

    def project(self, xyz):
        return (xyz - self.center) @ self.matrix * self.ratio + self.origin

    def xyz(self, depth):
        y, x = np.indices(depth.shape, dtype="f")
        p = np.stack([x, y, np.where(np.isfinite(depth), depth, 0)], axis=-1)
        return ((p - self.origin) / self.ratio) @ self.matrix.T + self.center


def blocks(weights, limit=350000):
    # 큰 삼각형과 작은 삼각형의 혼합에서도 임시 배열이 지나치게 커지지 않게 나눈다.
    end = np.cumsum(weights, dtype=np.int64)
    first = 0
    while first < len(end):
        stop = max(first + 1, int(end.searchsorted((end[first-1] if first else 0) + limit, side="right")))
        yield slice(first, stop)
        first = stop


class View:
    def __init__(self, cam, mesh, values=None):
        self.cam, self.mesh = cam, mesh
        self.screen = cam.project(mesh.xyz)
        h, w = cam.h, cam.w
        self.depth = np.full((h,w), -np.inf, dtype="f")
        self.normal = np.zeros((h,w,3), dtype="f")
        self.values = np.zeros((h,w), dtype="f") if values is not None else None
        self.back = np.zeros((h,w), bool)
        for start in range(0, len(mesh.tri), 150000):
            self._paint(start, values)
        self.mask = np.isfinite(self.depth)
        self.normal = unit(self.normal @ cam.matrix)
        self.xyz = cam.xyz(self.depth)

    def _paint(self, start, values):
        t = self.mesh.tri[start:start+150000]
        pts = self.screen[t]
        a, b, c = pts.transpose(1,0,2)
        lo = np.ceil(np.minimum(np.minimum(a,b),c)[:,:2] - 1e-5).clip(0, None)
        hi = np.floor(np.maximum(np.maximum(a,b),c)[:,:2] + 1e-5).clip(None, [self.cam.w-1,self.cam.h-1])
        b = b-a
        c = c-a
        det = b[:,0]*c[:,1] - b[:,1]*c[:,0]
        ids = np.flatnonzero((np.abs(det) > 1e-10) & (hi>=lo).all(1))
        ix, iy = lo[ids].astype(np.int64).T
        nx, ny = (hi[ids]-lo[ids]+1).astype(np.int64).T
        counts = nx*ny
        for part in blocks(counts):
            n = counts[part]
            p = np.repeat(np.arange(part.start,part.stop), n)
            j = ids[p]
            idx = np.arange(len(j)) - np.repeat(n.cumsum()-n, n)
            x, y = idx % nx[p]+ix[p], idx // nx[p]+iy[p]
            dx, dy = x-a[j,0], y-a[j,1]
            u = (dx*c[j,1]-dy*c[j,0])/det[j]
            v = (b[j,0]*dy-b[j,1]*dx)/det[j]
            m = (u>=-1e-6) & (v>=-1e-6) & (u+v<=1.000001)
            x,y,j,u,v = x[m],y[m],j[m],u[m],v[m]
            z = (a[j,2] + u*b[j,2] + v*c[j,2]).astype("f")
            np.maximum.at(self.depth, (y,x), z)
            keep = z == self.depth[y,x]
            x,y,j,u,v = x[keep],y[keep],j[keep],u[keep],v[keep]
            tri = self.mesh.loops[j+start] if len(self.mesh.loops) else t[j]
            weights = np.column_stack([1-u-v,u,v]).astype("f")
            self.normal[y,x] = np.einsum("ij,ijk->ik", weights, self.mesh.normals[tri])
            self.back[y,x] = det[j] > 0
            if values is not None:
                self.values[y,x] = np.einsum("ij,ij->i", weights, values[t[j]])

    def shade(self, azimuth=-.7):
        n = self.normal
        brightness = light(n, azimuth)
        color = brightness[...,None] * np.array([105, 212, 213]) + np.maximum(0, brightness[...,None]-.64)*[380,120,110]
        color[~self.mask] = [21, 31, 46]
        return Image.fromarray(color.clip(0,255).astype(np.uint8))

    def draw_segments(self, image, segments, color, width):
        # 가려지는 구간은 깊이 버퍼로 끊는다.
        if not len(segments):
            return
        canvas = ImageDraw.Draw(image)
        a, b = segments.transpose(1,0,2)
        delta = b-a
        span = np.maximum(1, np.ceil(np.linalg.norm(delta[:,:2],axis=1)*1.5)).astype(int)
        w,h = image.size
        useful = ((np.maximum(a,b)[:,:2] >= 0) & (np.minimum(a,b)[:,:2] < [w,h])).all(1)
        for k in np.flatnonzero(useful):
            t = np.linspace(0,1,min(span[k]+1, max(w,h)*4))
            s = a[k] + delta[k] * t[:,None]
            x, y = np.rint(s[:,:2]).astype(int).T
            z = self.depth[y.clip(0,h-1),x.clip(0,w-1)]
            vis = (x>=0)&(x<w)&(y>=0)&(y<h)&np.isfinite(z)&(s[:,2] >= z-1.05/self.cam.scale)
            for i,j in np.flatnonzero(np.diff(np.r_[False,vis,False])).reshape(-1,2):
                if j-i >= 2:
                    canvas.line([tuple(s[i,:2]),tuple(s[j-1,:2])], fill=color, width=width)

    def wire(self, guides=()):
        image = self.shade()
        self.draw_segments(image, self.screen[self.mesh.edges], "#123946", 1)
        self.draw_segments(image, self.screen[self.mesh.edges[self.mesh.flags]], "#ffcc69", 2)
        for g in guides:
            pts = g["points"] + (g["points"][:1] if g.get("closed") else [])
            pts = self.cam.project(np.asarray(pts))
            self.draw_segments(image, np.stack([pts[:-1], pts[1:]], axis=1), "#fb8db1", 2)
        return image


def font(size, bold=False):
    options = ["C:/Windows/Fonts/malgun" + ("bd" if bold else "") + ".ttf",
               "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
               "/System/Library/Fonts/AppleSDGothicNeo.ttc", "DejaVuSans.ttf"]
    for name in options:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def sheet(rows, labels, title, note, out, row_labels=None):
    sw, sh = rows[0][0].size
    gutter = 9
    col = max(178, sw)
    header = 96
    height = sh + 39
    width = (col+gutter)*len(labels)+gutter
    image = Image.new("RGB", (width, header+height*len(rows)+10), "#141e2d")
    draw = ImageDraw.Draw(image)
    def line(x, y, label, size, color, space, bold=False):
        face = font(size, bold)
        while face.getlength(label)>space and size>11:
            size -= 1
            face = font(size,bold)
        draw.text((x,y), label, font=face, fill=color)
    line(17, 9, title, 23, "#f7f3e7", width-30, True)
    line(17, 44, note, 15, "#b4cedb", width-30)
    for j, name in enumerate(labels):
        line(13+j*(col+gutter), 71, name, 15, "#79dcce", col-10, True)
    for i, row in enumerate(rows):
        y = header + i*height
        for j, tile in enumerate(row):
            x = gutter+j*(col+gutter)
            image.paste(tile, (x+(col-sw)//2,y))
        if row_labels:
            line(16, y+sh+5, row_labels[i], 16, "#e4ecf2", width-32)
    image.save(Path(out))
