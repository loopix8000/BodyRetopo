"""Measure depth, normal, lighting and silhouette differences in the same view."""
import numpy as np
from PIL import Image
from raster import light, inside

LIGHTS = (-1.6, -.7, 0., .7, 1.6)
DARK = [21,31,46]
HOT = [255,107,81]
COOL = [67,191,242]


def neighborhood(mask):
    m = mask.copy()
    for delta in ((0,1),(1,0),(0,-1),(-1,0)):
        m &= np.roll(mask, delta, axis=(0,1))
    m[[0,-1],:] = False
    m[:,[0,-1]] = False
    return m


def laplace(a):
    return a - sum(np.roll(a, step, axis) for step in (1,-1) for axis in (0,1)) * .25


def heat(values, valid, limit, signed=False):
    base = np.array([31,51,69], dtype="f")
    palette = np.full((*valid.shape,3), DARK, dtype="f")
    v = values[valid,None]
    if signed:
        tint = np.where(v<0, COOL, HOT)
        palette[valid] = base + (tint-base) * np.minimum(1,np.abs(v)/limit)
    else:
        # 모든 각도에 공통 색 범위를 사용한다.
        ratio = np.clip(v/limit,0,1)
        mid = np.array([250,200,104])
        palette[valid] = np.where(ratio<=.5, base+(mid-base)*ratio*2,
                                  mid+(np.array(HOT)-mid)*(ratio-.5)*2)
    return Image.fromarray(palette.astype("uint8"))


class Delta:
    def __init__(self, high, low):
        self.h, self.l = high, low
        self.common = high.mask & low.mask
        self.only_h = high.mask & ~low.mask
        self.only_l = low.mask & ~high.mask
        self.offset = np.zeros_like(low.depth)
        self.offset[self.common] = low.depth[self.common] - high.depth[self.common]
        dot = np.einsum("ijk,ijk->ij", high.normal, low.normal)
        # atan2는 거의 같은 두 벡터에서도 안정적이고 뒤집힌 방향을 구별한다.
        cross = np.linalg.norm(np.cross(high.normal,low.normal), axis=-1)
        self.angle = np.rad2deg(np.arctan2(cross,dot))
        self.inner = neighborhood(self.common)
        self.light = np.zeros_like(self.angle)
        self.local = np.zeros_like(self.angle)
        for az in LIGHTS:
            diff = light(low.normal,az) - light(high.normal,az)
            self.light += diff**2
            self.local += laplace(diff)**2
        self.light = 100*np.sqrt(self.light/len(LIGHTS))
        self.local = 100*np.sqrt(self.local/len(LIGHTS))

    def masks(self, bounds):
        r = inside(self.h.xyz, bounds)
        extra = self.only_l & inside(self.l.xyz, bounds)
        return self.common & r, self.only_h & r, extra

    def stats(self, bounds):
        mask, missing, extra = self.masks(bounds)
        n = int(mask.sum())
        union = int(n+missing.sum()+extra.sum())
        interior = self.inner & mask
        return dict(samples=n, union_pixels=union, missing_px=int(missing.sum()), extra_px=int(extra.sum()),
                    silhouette_xor_pct=100*(union-n)/union if union else None,
                    mean_abs_depth=float(np.abs(self.offset[mask]).mean()) if n else None,
                    depth_p95=float(np.percentile(np.abs(self.offset[mask]),95)) if n else None,
                    normal_p95_deg=float(np.percentile(self.angle[mask],95)) if n else None,
                    normal_opposed_px=int(((self.angle>90)&mask).sum()),
                    luminance_rms_pct=float(np.sqrt(np.mean(self.light[mask]**2))) if n else None,
                    local_rms_pct=float(np.sqrt(np.mean(self.local[interior]**2))) if interior.any() else None,
                    interior_samples=int(interior.sum()), backfacing_px=int((self.l.back&mask).sum()))

    def silhouette(self):
        rgb = np.full((*self.common.shape,3), DARK, dtype=np.uint8)
        rgb[self.common] = [63,83,101]
        rgb[(~neighborhood(self.common))&self.common] = [125,144,160]
        rgb[self.only_h] = HOT
        rgb[self.only_l] = [78,254,195]
        return Image.fromarray(rgb)


def summarize(rows):
    def rms(field, by):
        total = sum(v[by] for v in rows)
        return ((sum((v[field] or 0)**2*v[by] for v in rows)/total)**.5 if total else None)
    total = sum(v["samples"] for v in rows)
    union = sum(v["union_pixels"] for v in rows)
    return dict(samples=total, views_seen=sum(bool(v["samples"]) for v in rows),
                silhouette_xor_pct=100*(union-total)/union if union else None,
                mean_abs_depth=sum((v["mean_abs_depth"] or 0)*v["samples"] for v in rows)/total if total else None,
                luminance_rms_pct=rms("luminance_rms_pct","samples"),
                local_rms_pct=rms("local_rms_pct","interior_samples"),
                max_view_normal_p95_deg=max((v["normal_p95_deg"] for v in rows if v["samples"]),default=None))


def strain(base, posed):
    if (not np.array_equal(base.edges, posed.edges) or len(base.xyz)!=len(posed.xyz)):
        raise ValueError("Vertex or edge order changed between frames. Edge correspondence is uncertain.")
    def lengths(m):
        a,b = m.xyz[m.edges].transpose(1,0,2)
        return np.linalg.norm(a-b,axis=1)
    initial = lengths(base)
    if np.any(initial<=1e-8):
        raise ValueError("The rest pose has a zero-length edge.")
    change = (lengths(posed)/initial-1)*100
    # 한 정점에서 가장 크게 변한 인접 변의 부호를 유지한다. 통계에는 원래 변 값을 쓴다.
    values = np.zeros(len(base.xyz),dtype="f")
    order = np.argsort(np.abs(change))
    values[base.edges[order].ravel()] = np.repeat(change[order],2)
    return change, values
